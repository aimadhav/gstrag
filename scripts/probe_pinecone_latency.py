"""Read-only per-request latency probe using saved, non-sensitive benchmark vectors."""
import argparse
import json
from pathlib import Path
import socket
import ssl
import time

import numpy as np
import requests
from dotenv import load_dotenv
from gst_rag.vector_store import API_VERSION, Jina, PineconeStore, Snapshot


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', default='outputs/pinecone_latency_probe.json')
    args = parser.parse_args()
    load_dotenv('.env')
    snapshot = Snapshot(json.loads(Path('data/app/corpus.json').read_text(encoding='utf-8')))
    store = PineconeStore(snapshot)
    info = store.connect()
    host = requests.utils.urlparse(store.host).hostname
    vectors = np.load('tmp/vector_benchmark_queries.npz')['vectors']
    probe = {}
    try:
        start = time.perf_counter()
        address = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)[0][4]
        probe['dns_ms'] = (time.perf_counter()-start)*1000
        start = time.perf_counter()
        with socket.create_connection(address[:2], timeout=10) as sock:
            probe['tcp_ms'] = (time.perf_counter()-start)*1000
            start = time.perf_counter()
            with ssl.create_default_context().wrap_socket(sock, server_hostname=host):
                probe['tls_ms'] = (time.perf_counter()-start)*1000
    except OSError as exc:
        probe['error'] = type(exc).__name__
    rows = []
    for mode in ('fresh', 'persistent'):
        with requests.Session() as persistent:
            for qi in range(min(6, len(vectors))):
                for ns in ('icai_books', 'firm_books', 'notifications'):
                    attempts = []
                    for attempt in range(3):
                        start = time.perf_counter()
                        retry = False
                        session = persistent if mode == 'persistent' else requests.Session()
                        try:
                            response = session.post(store.host + '/query', headers={'Api-Key': store.key,
                                'X-Pinecone-Api-Version': API_VERSION}, json={'namespace': ns,
                                'vector': vectors[qi].tolist(), 'topK': 40, 'includeMetadata': True,
                                'includeValues': False, 'filter': {'corpus_id': {'$eq': snapshot.corpus_id},
                                'embedding_model': {'$eq': Jina.model}}}, timeout=(5, 30), allow_redirects=False)
                            row = {'status': response.status_code, 'headers_ms': response.elapsed.total_seconds()*1000,
                                   'bytes': len(response.content), 'server_timing': response.headers.get('Server-Timing')}
                            retry = response.status_code in {408, 500, 502, 503, 504}
                        except (requests.Timeout, requests.ConnectionError) as exc:
                            row = {'error': type(exc).__name__}
                            retry = True
                        finally:
                            if mode == 'fresh':
                                session.close()
                        row['elapsed_ms'] = (time.perf_counter()-start)*1000
                        row['backoff_ms'] = 500 * 2**attempt if retry and attempt < 2 else 0
                        attempts.append(row)
                        if not row['backoff_ms']:
                            break
                        time.sleep(row['backoff_ms']/1000)
                    rows.append({'mode': mode, 'query': qi, 'namespace': ns, 'attempts': attempts})
    result = {'region': info['spec']['serverless']['region'], 'standalone_network_probe': probe, 'requests': rows,
              'note': 'HTTP header time includes transport and provider work. Separate network probes cannot isolate provider compute.'}
    Path(args.output).write_text(json.dumps(result, indent=2), encoding='utf-8')
    for mode in ('fresh', 'persistent'):
        for ns in ('icai_books', 'firm_books', 'notifications'):
            times = [sum(a['elapsed_ms']+a['backoff_ms'] for a in r['attempts']) for r in rows
                     if r['mode'] == mode and r['namespace'] == ns]
            print(mode, ns, 'p50/p95 ms', round(float(np.percentile(times, 50))), round(float(np.percentile(times, 95))))


if __name__ == '__main__':
    main()
