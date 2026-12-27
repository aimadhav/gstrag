"""Read-only randomized transport probe. No embeddings, model calls or index writes."""
from collections import defaultdict
import hashlib
import itertools
import json
import os
from pathlib import Path
import random
import socket
import time

import httpx
import numpy as np
from gst_rag.auth import Settings
from gst_rag.vector_store import API_VERSION, Jina, PineconeStore, Snapshot


def main():
    settings=Settings.local()
    snapshot=Snapshot(json.loads((settings.root/'data/app/corpus.json').read_text(encoding='utf-8')))
    store=PineconeStore(snapshot,settings.pinecone_index)
    info=store.connect()
    queries=np.load('tmp/vector_benchmark_queries.npz')['vectors'][:2]
    cases=list(itertools.product(('fresh','persistent'),('icai_books','firm_books','notifications'),range(len(queries)),(True,False)))
    random.Random(2026).shuffle(cases)
    headers={'Api-Key':store.key,'X-Pinecone-Api-Version':API_VERSION,'Content-Type':'application/json'}
    persistent=httpx.Client(timeout=httpx.Timeout(8,connect=5),limits=httpx.Limits(max_connections=1,max_keepalive_connections=1,keepalive_expiry=60),http2=False)
    original_dns=socket.getaddrinfo
    active_dns=[]
    def getaddrinfo(*args,**kwargs):
        started=time.perf_counter()
        try:return original_dns(*args,**kwargs)
        finally:active_dns.append((time.perf_counter()-started)*1000)
    rows=[]
    failures=0
    socket.getaddrinfo=getaddrinfo
    try:
        for mode,namespace,qi,metadata in cases:
            active_dns.clear();phases=[];pending=defaultdict(list)
            def trace(name,details):
                now=time.perf_counter()
                if name.endswith('.started'):pending[name[:-8]].append(now)
                elif name.endswith(('.complete','.failed')):
                    prefix=name.rsplit('.',1)[0]
                    if pending[prefix]:phases.append({'phase':prefix,'ms':round((now-pending[prefix].pop())*1000,3),'failed':name.endswith('.failed')})
            body={'namespace':namespace,'vector':queries[qi].tolist(),'topK':40,'includeMetadata':metadata,'includeValues':False,
                  'filter':{'corpus_id':{'$eq':snapshot.corpus_id},'embedding_model':{'$eq':Jina.model}}}
            started=time.perf_counter();raw=json.dumps(body,separators=(',',':')).encode();serialize=(time.perf_counter()-started)*1000
            client=persistent if mode=='persistent' else httpx.Client(timeout=httpx.Timeout(8,connect=5),http2=False)
            row={'mode':mode,'namespace':namespace,'query':qi,'metadata':metadata,'vector_sha256':hashlib.sha256(queries[qi].tobytes()).hexdigest(),
                 'request_bytes':len(raw),'serialize_ms':round(serialize,3),'attempts':1,'backoff_ms':0}
            started=time.perf_counter()
            try:
                response=client.post(store.host+'/query',headers=headers,content=raw,extensions={'trace':trace})
                row.update(total_http_ms=round((time.perf_counter()-started)*1000,3),status=response.status_code,response_bytes=len(response.content),http_version=response.http_version,
                           timing_headers={k:v for k,v in response.headers.items() if k.lower() in {'x-pinecone-request-latency-ms','x-envoy-upstream-service-time','server-timing','x-pinecone-request-id'}})
                start=time.perf_counter();payload=response.json();row['json_decode_ms']=round((time.perf_counter()-start)*1000,3)
                matches=payload.get('matches',[])
                row['match_count']=len(matches)
                row['ids_sha256']=hashlib.sha256(json.dumps([m.get('id') for m in matches]).encode()).hexdigest()
                row['usage']=payload.get('usage',{})
                failures=0 if response.status_code==200 else failures+1
            except (httpx.HTTPError,ValueError) as exc:
                row.update(total_http_ms=round((time.perf_counter()-started)*1000,3),error_type=type(exc).__name__)
                failures+=1
            finally:
                row['phases']=phases;row['dns_ms']=round(sum(active_dns),3)
                row['new_connections']=sum(p['phase']=='connection.connect_tcp' for p in phases)
                if mode=='fresh':client.close()
            rows.append(row)
            print(json.dumps({k:row.get(k) for k in ('mode','namespace','query','metadata','status','total_http_ms','error_type','new_connections','timing_headers')}),flush=True)
            if row.get('status')==429 or failures>=3:break
    finally:
        socket.getaddrinfo=original_dns;persistent.close();store.session.close()
    result={'region':info.get('spec'),'dimension':info.get('dimension'),'metric':info.get('metric'),
            'proxy_environment_present':any(os.environ.get(k) for k in ('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','http_proxy','https_proxy','all_proxy')),
            'seed':2026,'query_count':len(queries),'cases_requested':len(cases),'rows':rows,
            'notes':'HTTP/1.1, sequential randomized cases, two saved query vectors, topK40, active corpus/model filters, no retries. TCP phase includes DNS; DNS is also recorded as a nested observation. Header wait includes network and server work.'}
    Path('tmp/pinecone_transport_diagnostic.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print('Saved tmp/pinecone_transport_diagnostic.json')


if __name__=='__main__':main()
