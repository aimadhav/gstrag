"""Live concurrent HTTP benchmark using isolated accounts and retained metrics only."""
import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import functools
from contextlib import contextmanager
import json
import logging
from pathlib import Path
import socket
import tempfile
import threading
import time

import requests
import uvicorn
from gst_rag.auth import Settings, PASSWORDS
from gst_rag.api import create_app
from gst_rag.store import Store
from gst_rag.request_timing import timed, log

QUESTIONS = [
 ('composition', 'My sweets and namkeen shop has annual turnover around Rs 35 lakh and is registered under composition. I pay GST on materials without input credit and mostly sell to walk-in customers. Can I cancel registration, or should I stay registered?', 'https://www.reddit.com/r/IndiaTax/comments/1naw3oi/'),
 ('advance', 'I am a freelancer receiving an advance for services before completing the project or issuing the final invoice. When does GST become payable on the advance, and what document should I issue?', 'https://www.reddit.com/r/IndiaTax/comments/1aguzmb/'),
 ('reverse_charge', 'I paid GST to a supplier, but the purchase invoice wrongly marks the supply as liable to reverse charge and the liability appears in my return. Do I also need to pay reverse-charge GST, and how should I correct this?', 'https://www.reddit.com/r/IndiaTax/comments/17wk53i/'),
 ('inverted_refund', 'I run an online garment business with 5% output GST and pay 18% GST on Meta and Google advertising. Input credit from advertising keeps accumulating. Can the unused input-service credit be refunded under the inverted duty structure?', 'https://www.reddit.com/r/IndiaTax/comments/1hn631l/'),
 ('capital_refund', 'I export services to foreign clients, have no Indian customers, and bought a laptop and office chair for work. Can I get a cash refund of the GST input credit on those purchases?', 'https://www.reddit.com/r/IndiaTax/comments/1t2gov8/'),
]


def instrument():
    """Add benchmark-only nested spans without recording arguments or bodies."""
    def wrap(obj, name, operation):
        original = getattr(obj, name)
        @functools.wraps(original)
        def measured(*args, **kwargs):
            with timed(operation):
                return original(*args, **kwargs)
        setattr(obj, name, measured)
    import gst_rag.service as service
    import gst_rag.generation as generation
    import gst_rag.quality as quality
    from gst_rag.guardrails import NemoGuard
    from gst_rag.vector_store import _AppJina
    from gst_rag.local_vectors import LocalVectorStore
    from gst_rag.benchmark import BM25
    from gst_rag.model_resilience import ProviderConcurrency
    for name in ('enqueue','conversation_context','job_current','finish','user'):
        wrap(Store,name,'db.'+name)
    for name in ('_load','_lightning_verdict','_nvidia_request'):
        wrap(NemoGuard,name,'guard.internal.'+name)
    wrap(_AppJina,'encode','embedding.cache_and_encode')
    wrap(_AppJina,'_embed','embedding.remote_and_decode')
    wrap(LocalVectorStore,'search','vector.normalize_score_sort_hydrate')
    wrap(BM25,'scores','bm25.tokenize_score')
    original_slot = ProviderConcurrency.slot
    @contextmanager
    def slot(self, **kwargs):
        context = original_slot(self, **kwargs)
        with timed('provider.capacity_wait'):
            context.__enter__()
        try:
            yield
        finally:
            context.__exit__(None,None,None)
    ProviderConcurrency.slot = slot
    # JSON decoding is separated from aggregate HTTP transfer time.
    wrap(requests.Response,'json','response.json_decode')
    for name in ('validate_answer','render_answer','checked_verdict','claims_for_check','risk_reasons'):
        wrap(generation,name,'answer.'+name)
    for name in ('route_question','check_updates','notification_context','focused_books','update_context'):
        wrap(service,name,'retrieval.internal.'+name)
    for cls in (generation.IndieRouterClient,generation.GeminiClient):
        wrap(cls,'_complete','model.'+cls.__name__+'.construct_send_parse')


def run_batch(slots, output):
    result = {'slots':slots,'questions':[]}
    with tempfile.TemporaryDirectory() as directory:
        settings=replace(Settings.local(),db_path=Path(directory)/'load.sqlite',worker_enabled=True,
                         worker_concurrency=slots,retrieval_preload=True,retriever='hybrid_local',
                         upload_worker_enabled=False,notification_sync_enabled=False,
                         langfuse_enabled=False)
        result['configuration'] = {'primary_model':settings.indierouter_model,
            'generation':settings.generation,'fallback_model':settings.gemini_model,
            'max_output_tokens':settings.indierouter_max_output_tokens,
            'retriever':settings.retriever,'reranker':settings.reranker,
            'nemo_enabled':settings.nemo_enabled,'lightning_primary':settings.nemo_lightning_primary,
            'firm_export_primary':settings.indierouter_allow_firm_content,
            'firm_export_backup':settings.gemini_allow_firm_content}
        store=Store(settings.db_path)
        for i in range(5):store.create_user('load'+str(i),PASSWORDS.hash('temporary-benchmark-password'), 'plus' if i%2==0 else 'pro')
        sock=socket.socket();sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1];sock.close()
        app=create_app(settings,store)
        server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=port,log_level='warning',access_log=False))
        thread=threading.Thread(target=server.run,daemon=True)
        start=time.perf_counter();thread.start();base=f'http://127.0.0.1:{port}'
        try:
            while not server.started:
                if not thread.is_alive() or time.perf_counter()-start>120:raise RuntimeError('Benchmark startup failed')
                time.sleep(.1)
            result['startup_seconds']=round(time.perf_counter()-start,3)
            sessions=[]
            for i in range(5):
                session=requests.Session();r=session.post(base+'/auth/token',json={'username':'load'+str(i),'password':'temporary-benchmark-password'},timeout=10);r.raise_for_status();session.headers['Authorization']='Bearer '+r.json()['access_token'];sessions.append(session)
            barrier=threading.Barrier(5)
            def query(i):
                name,question,url=QUESTIONS[i];s=sessions[i];barrier.wait();started=time.perf_counter()
                r=s.post(base+'/queries',json={'question':question},timeout=20);r.raise_for_status();queued=r.json();accepted=time.perf_counter()
                first=None;polls=0
                while time.perf_counter()-started<180:
                    r=s.get(base+'/queries/'+queued['id'],timeout=10);r.raise_for_status();row=r.json();polls+=1
                    if first is None:first=row['status']
                    if row['status'] not in {'queued','processing'}:break
                    time.sleep(.1)
                else:raise TimeoutError('Query did not reach terminal state')
                ended=time.perf_counter();private=json.loads(store.query(row['id'])['private_packet'] or '{}')
                return {'case':name,'question':question,'url':url,'plan':'plus' if i%2==0 else 'pro','query_id':row['id'],
                        'status':row['status'],'generation':private.get('generation'),'seconds':round(ended-started,3),
                        'submit_ms':round((accepted-started)*1000,2),'poll_count':polls,'first_status':first,
                        'timings':private.get('timings',{}),'review_reasons':private.get('review_reasons',[]),
                        'source_types':sorted({c['source_type'] for c in private.get('citations',[])}),
                        'public_answer':row.get('answer'),'public_message':row.get('message'),
                        'quality_status':private.get('quality_check',{}).get('status')}
            start=time.perf_counter()
            with ThreadPoolExecutor(max_workers=5) as executor:result['questions']=list(executor.map(query,range(5)))
            result['burst_seconds']=round(time.perf_counter()-start,3)
            for s in sessions:s.close()
        finally:
            server.should_exit=True;thread.join(timeout=150)
            if thread.is_alive():raise RuntimeError('Benchmark server did not stop')
    Path(output).write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({'slots':slots,'startup_seconds':result['startup_seconds'],'burst_seconds':result['burst_seconds'],
                      'results':[{k:q[k] for k in ('case','plan','seconds','status','generation')} for q in result['questions']]}),flush=True)
    return result


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--slots',type=int,required=True,choices=(1,2,4));parser.add_argument('--label',default='reddit_live');args=parser.parse_args()
    if not args.label.replace('_','').isalnum():raise ValueError('Label must contain only letters, numbers and underscores')
    instrument();run_batch(args.slots,f'tmp/{args.label}_{args.slots}.json')


if __name__=='__main__':main()
