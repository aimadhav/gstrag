"""Build a readable timing report from the live benchmark artifacts."""
import json
from pathlib import Path
import statistics
import numpy as np


def main():
    lines=['# Live concurrent Reddit-question benchmark','',
           '## Main findings','',
           '- Two worker slots completed the five-user burst in 38.722 seconds. Four slots completed it in 29.193 seconds. Startup was measured separately at 21.604 and 42.308 seconds.',
           '- Both runs produced two approved answers and three review cases. The Pro advances question produced an approved answer, demonstrating that the explicitly authorized firm export configuration now permits full generation.',
           '- All six GLM HTTP attempts across the two batches timed out before an HTTP response. Two-worker mode had two read timeouts. Four-worker mode had two read and two connection timeouts. Gemini handled the subsequent draft/verification calls. There is no evidence of an authentication rejection from GLM because no HTTP status was returned.',
           '- Four-worker mode reached approximately 11.95 seconds of provider-capacity waiting for one query. Four workers share two GLM and two Gemini transport slots. More workers cannot remove that bounded provider-capacity wait.',
           '- Local vector search was about 15–141 ms per query in the instrumented batches. It was much smaller than model transport/fallback waits. Jina reranking varied from about 0.89 to 6.61 seconds.',
           '- Four-worker mode received one Jina rerank HTTP 429, then succeeded via its configured retry. No Gemini 429 was recorded. No further live batches were launched after this observation.',
           '- Composition went to review for missing facts/documentary support and uncertain relevance. The wrongly marked RCM invoice returned insufficient evidence. The advertising refund answer flagged a source conflict and skipped automatic release. These review outcomes do not count as verified answer successes.',
           '- The fixed run order warms query embeddings for the second batch. Provider transport was variable. The 24.6% lower burst time cannot be attributed solely to changing worker count. No under-five-second verified response was demonstrated.',
           '- The load client made 1,216 result-poll GET requests in the two-worker batch and 885 in the four-worker batch. Its 100 ms polling is deliberately more frequent than the normal UI fallback and does not exercise the SSE client. That extra local request load and instrumentation can affect timings. CPU utilization, peak RAM, browser paint and hosted proxy buffering were not captured.','',
           'Five independently signed-in users submit at a barrier through real HTTP to Uvicorn/FastAPI. The normal background pool, real retrieval and configured external providers process the questions. Accounts and query state are temporary. No production user data or Pinecone vectors are changed. Questions are paraphrases of real Reddit posts. Reddit answers are not ground truth.','',
           'Measurements include instrumentation overhead. Startup is recorded separately, and requests begin after application readiness. Result detection uses a 100 ms HTTP poll in this load client. This is an API-to-result benchmark, not browser rendering or SSE delivery timing. The first batch can populate query embedding and reranker caches used by the later batch. Five samples per worker configuration are descriptive, insufficient for stable production percentiles.','']
    for slots in (2,4):
        path=Path(f'tmp/reddit_live_{slots}.json')
        if not path.exists():continue
        result=json.loads(path.read_text(encoding='utf-8'))
        events=[]
        for raw in Path(f'tmp/reddit_live_{slots}.jsonl').read_text(encoding='utf-8').splitlines():
            try:e=json.loads(raw)
            except ValueError:continue
            if isinstance(e,dict):events.append(e)
        lines += [f'## Five users, {slots} worker slots','',
                  f"Startup took {result['startup_seconds']:.3f} seconds. The simultaneous burst drained in {result['burst_seconds']:.3f} seconds.",'',
                  '| Question | Plan | HTTP submit ms | Queue seconds | Worker seconds | Submit to result seconds | Outcome |',
                  '|---|---|---:|---:|---:|---:|---|']
        for q in result['questions']:
            t=q['timings'];lines.append(f"| {q['case']} | {q['plan']} | {q['submit_ms']:.2f} | {t.get('queue_seconds','unavailable')} | {t.get('worker_seconds','unavailable')} | {q['seconds']:.3f} | {q['status']} |")
        lines += ['', '### Major stage comparison in seconds', '',
                  '| Question | Input guard | Retrieval | Draft including fallback | Verification | Output guard | Persistence |',
                  '|---|---:|---:|---:|---:|---:|---:|']
        for q in result['questions']:
            qe=[e for e in events if e.get('trace_id')==q['query_id'] and e.get('event','').endswith('.end')]
            def duration(name):
                vals=[e['duration_ms']/1000 for e in qe if e['event']==name+'.end']
                return f'{sum(vals):.3f}' if vals else 'not called'
            t=q['timings']
            lines.append('| '+q['case']+' | '+' | '.join((duration('guard.input'),str(t.get('retrieval_seconds','not called')),str(t.get('generation_seconds','not called')),str(t.get('quality_seconds','not called')),duration('guard.output'),duration('store.finish')))+' |')
        groups={}
        for e in events:
            if e.get('trace_id') in {q['query_id'] for q in result['questions']} and e.get('event','').endswith('.end'):
                groups.setdefault(e['event'][:-4],[]).append(e['duration_ms'])
        lines += ['', '### Timed operations across the burst', '',
                  'Statistics count actual invocations. For example, a namespace operation or provider call can execute several times per question. Skipped verification is absent, rather than counted as a zero-duration success. Percentiles are small-sample estimates.', '',
                  '| Operation | Calls | Mean ms | p50 ms | p95 ms | Min ms | Max ms |',
                  '|---|---:|---:|---:|---:|---:|---:|']
        for op, values in sorted(groups.items()):
            lines.append(f'| {op} | {len(values)} | {statistics.mean(values):.2f} | {statistics.median(values):.2f} | {float(np.percentile(values,95)):.2f} | {min(values):.2f} | {max(values):.2f} |')
        for q in result['questions']:
            trace=q['query_id'];es=[e for e in events if e.get('trace_id')==trace]
            starts={e['span_id']:e for e in es if e.get('event','').endswith('.start')}
            ends=[e for e in es if e.get('event','').endswith('.end')]
            names={sid:e['event'][:-6] for sid,e in starts.items()}
            lines += ['',f"### {q['case']} — {q['plan']}",'',f"[Original post]({q['url']})",'',q['question'],'',
                      f"Outcome `{q['status']}`, generation `{q['generation']}`, semantic check `{q.get('quality_status')}`. Source categories {', '.join(q['source_types']) or 'none'}. Query ID `{trace}`.",'',
                      'Review reasons '+(', '.join('`'+r+'`' for r in q['review_reasons']) or 'none')+'.','',
                      '| Operation | Parent | Inclusive ms | Exclusive ms | HTTP / error |',
                      '|---|---|---:|---:|---|']
            for e in sorted(ends,key=lambda e:starts.get(e['span_id'],{}).get('start_timestamp',e.get('end_timestamp',0))):
                lines.append(f"| {e['event'][:-4]} | {names.get(e.get('parent_span_id'),'root')} | {e['duration_ms']:.2f} | {e.get('exclusive_duration_ms',0):.2f} | {e.get('http_status',e.get('error_type',''))} |")
            if q.get('public_answer'):
                lines += ['', 'A released answer was received. Its text is retained only in the local temporary metric artifact; this report records latency and outcome without publishing source-derived answer text.']
            else:lines += ['','Public message '+str(q.get('public_message'))]
            lines += ['', 'The rows are nested. Do not add parent and child durations together. Exclusive time is parent elapsed minus direct timed children; it still includes uninstrumented local work. UTC epoch timestamps and span/parent IDs are retained in the local JSONL artifact. No individual DNS, TCP, TLS, server inference or token-stream latency is inferred from aggregate HTTP elapsed time.','']
    lines += ['## Coverage limits','',
              'The harness adds nested spans for SQL access, conversation routing, notification selection, BM25 scoring, embedding cache/remote decode, local namespace scoring/sorting/hydration, model capacity wait, HTTP request/response JSON decoding, answer schema/quote validation, risk checking and persistence. Framework internal methods, SQLite lock/commit internals, tokenizer internals, per-request DNS/TCP/TLS and provider-private processing remain unattributed. No fabricated values are supplied for those operations. A failed, refused, clarifying or reviewed result is a terminal outcome, not a successful verified answer.']
    Path('newbharatgst/LIVE_CONCURRENT_REDDIT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('Wrote newbharatgst/LIVE_CONCURRENT_REDDIT.md')


if __name__=='__main__':main()
