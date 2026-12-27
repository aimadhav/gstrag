"""Read-only socket-attempt diagnostic for repeated ~5-second connect stalls."""
import json
from pathlib import Path
import socket
import time
import httpx
import numpy as np
from gst_rag.auth import Settings
from gst_rag.vector_store import Snapshot,PineconeStore,API_VERSION,Jina


def main():
    settings=Settings.local();snapshot=Snapshot(json.loads((settings.root/'data/app/corpus.json').read_text(encoding='utf-8')))
    store=PineconeStore(snapshot,settings.pinecone_index);store.connect()
    vector=np.load('tmp/vector_benchmark_queries.npz')['vectors'][0].tolist()
    original=socket.socket.connect;original_dns=socket.getaddrinfo;attempts=[];dns=[]
    def connect(sock,address):
        started=time.perf_counter();row={'family':int(sock.family),'address':str(address)}
        try:return original(sock,address)
        except OSError as exc:row.update(error=type(exc).__name__,errno=exc.errno);raise
        finally:row['ms']=round((time.perf_counter()-started)*1000,3);attempts.append(row)
    def resolve(*args,**kwargs):
        start=time.perf_counter();result=original_dns(*args,**kwargs)
        dns.append({'ms':round((time.perf_counter()-start)*1000,3),'addresses':[str(x[4]) for x in result]})
        return result
    socket.socket.connect=connect;socket.getaddrinfo=resolve;rows=[]
    try:
        for i in range(6):
            attempts.clear();dns.clear();start=time.perf_counter();row={'case':i}
            try:
                with httpx.Client(timeout=httpx.Timeout(8,connect=5),http2=False) as client:
                    start=time.perf_counter()
                    r=client.post(store.host+'/query',headers={'Api-Key':store.key,'X-Pinecone-Api-Version':API_VERSION},json={
                        'namespace':'notifications','vector':vector,'topK':40,'includeMetadata':False,'includeValues':False,
                        'filter':{'corpus_id':{'$eq':snapshot.corpus_id},'embedding_model':{'$eq':Jina.model}}})
                    row.update(status=r.status_code,http_ms=round((time.perf_counter()-start)*1000,3),
                               provider_ms=r.headers.get('x-pinecone-request-latency-ms'))
            except httpx.HTTPError as exc:row.update(error=type(exc).__name__,http_ms=round((time.perf_counter()-start)*1000,3))
            row['connect_attempts']=list(attempts);row['dns']=list(dns);rows.append(row)
            print(json.dumps(row),flush=True)
            if row.get('status')==429:break
    finally:
        socket.socket.connect=original;socket.getaddrinfo=original_dns;store.session.close()
    Path('tmp/pinecone_address_probe.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')


if __name__=='__main__':main()
