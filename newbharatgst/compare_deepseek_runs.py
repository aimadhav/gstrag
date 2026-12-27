"""Compare captured live runs without issuing provider calls."""
import json
from pathlib import Path
import statistics
import re


def read(prefix, slots):
    p=Path(f'tmp/{prefix}_{slots}.json')
    if not p.exists():return None,None
    run=json.loads(p.read_text(encoding='utf-8'));events=[]
    for line in Path(f'tmp/{prefix}_{slots}.jsonl').read_text(encoding='utf-8').splitlines():
        try:e=json.loads(line)
        except ValueError:continue
        if isinstance(e,dict):events.append(e)
    return run,events


def duration(events,trace,op):
    values=[e['duration_ms']/1000 for e in events if e.get('trace_id')==trace and e.get('event')==op+'.end']
    return sum(values) if values else None


def fmt(n):return 'not called' if n is None else f'{n:.3f}'


def subtree(events,trace,root):
    selected={e['span_id'] for e in events if e.get('trace_id')==trace and e.get('event')==root+'.start'}
    while True:
        extended=selected | {e['span_id'] for e in events if e.get('trace_id')==trace and e.get('parent_span_id') in selected and 'span_id' in e}
        if extended==selected:break
        selected=extended
    return [e for e in events if e.get('trace_id')==trace and e.get('span_id') in selected]


def main():
    report=['# DeepSeek versus GLM — same concurrent Reddit questions','',
      'Five users submitted the same five paraphrased Reddit questions together. Three accounts were Plus and two were Pro. Each worker-count run used a newly started Uvicorn/FastAPI server and temporary accounts/database. Startup readiness preceded submissions. Actual Jina, NVIDIA and answer-model requests were used. Gemini stayed configured as backup. No production conversations or vector indexes were changed.','',
      'These are small observational runs at different times. Query embeddings are cached in the DeepSeek runs, transport/provider load varies, extra guardrail instrumentation adds overhead, and model outcomes can change which stages execute. Differences are not a controlled causal estimate of model quality or speed. Baseline GLM attempts all timed out, so GLM-labelled generation durations include timeout plus Gemini fallback. The client polls results every 100 ms; this measures API-to-terminal-result rather than browser paint/SSE delivery.','',
      'The [historical GLM report](LIVE_CONCURRENT_REDDIT.md) retains its original complete nested trace tables. The [guardrail explanation](INPUT_GUARDRAIL_EXPLAINED.md) describes the new input subspans, cold/warm split and safe log samples.','']
    guard=['# What input guardrails do and where their time goes','',
      'The input guardrail checks whether a request may proceed before retrieval or answer generation. It does not answer the tax question, retrieve law, validate legal correctness or decide answer grounding. The selected answer model changed from GLM to DeepSeek; the input classifier remains NVIDIA Lightning, so that model switch should not directly remove input-guard latency.','',
      '## Function flow','',
      '1. FastAPI `submit` calls `NemoGuard.mask_input`. `privacy.redact_sensitive` recognizes supported PAN, GSTIN, Aadhaar, email and phone formats and replaces matches before the question is stored. For example a recognized PAN becomes `[PAN_REDACTED]`. There is no reversible identifier mapping.','2. `Worker._run_job` opens `guard.input` and calls `NemoGuard.check("input", question)`.','3. `check` times the RailStatus import and waits for its slot-owned guard lock. A worker owns its own guard, runtime and event loop.','4. `_load` returns quickly for a warm runtime. On cold startup it imports NeMo, reads `rails/config.yml`, constructs `LLMRails`, registers the mask/input/output actions and creates the event loop as needed. Configuration has `models: []`; the application supplies its own actions.','5. `run_until_complete` drives `rails.check_async`. The Colang input flow calls the masking action and then the input policy action.','6. With Lightning configured as primary, `_lightning_allowed` builds the GST access/safety classification request and calls the NVIDIA endpoint. It requests ALLOW/BLOCK with `max_tokens=64`, temperature zero, streaming off and thinking disabled. This is a separate external request before retrieval.','7. The app parses the provider response and requires a complete exact ALLOW or BLOCK classification. Invalid JSON, timeout, rate limit or malformed classification returns unavailable and follows the existing private review route. A valid BLOCK produces the safe refusal route.','8. NeMo returns its rail result. The app interprets it, releases the lock and allows retrieval only after a passed decision.','',
      '## New log spans','',
      '`nemo.status_import`, `nemo.lock_wait`, `nemo.event_loop_create`, `nemo.imports`, `nemo.config_load`, `nemo.runtime_construct`, `nemo.action_registration`, `nemo.event_loop_run.input`, `nemo.check_async.input`, `nemo.pii_mask`, `nemo.input_policy_action`, `nemo.nvidia_response_decode` and `nemo.interpret_result` now separate previously grouped operations. Existing `nemo.lightning_input` and `http.nvidia.guard` measure classification and aggregate transport. Logs contain timings, IDs, status/error classes and parent relationships, not questions, identifiers, prompts or generated reasoning.','',
      'The event-loop, check_async, policy-action and HTTP rows are nested. Their times overlap and must not be added together. Exclusive duration removes directly timed child spans and still includes uninstrumented framework work.','']
    for slots in (2,4):
        old,oe=read('reddit_live',slots)
        prefix='deepseek_reddit_retry' if slots==4 and Path('tmp/deepseek_reddit_retry_4.json').exists() else 'deepseek_reddit'
        new,ne=read(prefix,slots)
        if old is None or new is None:continue
        ratio=(old['burst_seconds']-new['burst_seconds'])/old['burst_seconds']*100
        failed_guard=all(q.get('generation')=='guardrails_unavailable' for q in new['questions'])
        comparison='All requests stopped at unavailable guardrails. This is not a valid full-pipeline performance comparison.' if failed_guard else f'Observed burst elapsed difference {ratio:.1f}% lower; outcome/cache/provider differences prevent a pure model-speed inference.'
        report += [f'## Five users with {slots} workers','',f"Burst elapsed changed from {old['burst_seconds']:.3f} s to {new['burst_seconds']:.3f} s. {comparison} Startup was {old['startup_seconds']:.3f} s versus {new['startup_seconds']:.3f} s and is excluded from the burst.",'',
                   '| Case | GLM path total s | DeepSeek total s | GLM outcome | DeepSeek outcome |',
                   '|---|---:|---:|---|---|']
        olds={q['case']:q for q in old['questions']}
        for q in new['questions']:
            o=olds[q['case']];report.append(f"| {q['case']} ({q['plan']}) | {o['seconds']:.3f} | {q['seconds']:.3f} | {o['status']} | {q['status']} |")
        for q in new['questions']:
            o=olds[q['case']];ot=o['timings'];nt=q['timings']
            report += ['',f"### {q['case']}",'',f"[Original Reddit post]({q['url']})",'',q['question'],'',
                       '| Stage | GLM path s | DeepSeek path s |','|---|---:|---:|']
            stages=[('API submission',o['submit_ms']/1000,q['submit_ms']/1000),('Queue wait',ot.get('queue_seconds'),nt.get('queue_seconds')),('Input guardrail',duration(oe,o['query_id'],'guard.input'),duration(ne,q['query_id'],'guard.input'))]
            for name,key in [('BM25','keyword_search_seconds'),('Query embedding/cache','embedding_seconds'),('Exact local vector search','vector_search_seconds'),('RRF','fusion_seconds'),('Jina rerank','rerank_seconds'),('Retrieval inclusive','retrieval_seconds'),('Draft inclusive of capacity/fallback','generation_seconds'),('Semantic verification','quality_seconds')]:stages.append((name,ot.get(key),nt.get(key)))
            for name,op in [('Model capacity wait','provider.capacity_wait'),('NVIDIA guard HTTP','http.nvidia.guard'),('Evidence packing','retrieval.pack_evidence'),('Output guardrail','guard.output'),('Result persistence','store.finish')]:stages.append((name,duration(oe,o['query_id'],op),duration(ne,q['query_id'],op)))
            stages += [('Worker inclusive',ot.get('worker_seconds'),nt.get('worker_seconds')),('Submit to terminal result',o['seconds'],q['seconds'])]
            for name,a,b in stages:report.append(f'| {name} | {fmt(a)} | {fmt(b)} |')
            report += ['', 'DeepSeek review reasons '+(', '.join('`'+r+'`' for r in q['review_reasons']) or 'none')+'.','',
                       '| DeepSeek nested operation | Parent | Inclusive ms | Exclusive ms | HTTP/error |','|---|---|---:|---:|---|']
            starts={e['span_id']:e for e in ne if e.get('trace_id')==q['query_id'] and e.get('event','').endswith('.start')}
            ends=[e for e in ne if e.get('trace_id')==q['query_id'] and e.get('event','').endswith('.end')]
            for e in sorted(ends,key=lambda e:starts.get(e['span_id'],{}).get('start_timestamp',0)):
                parent=starts.get(e.get('parent_span_id'),{}).get('event','root').removesuffix('.start')
                report.append(f"| {e['event'][:-4]} | {parent} | {e['duration_ms']:.2f} | {e.get('exclusive_duration_ms',0):.2f} | {e.get('http_status',e.get('error_type',''))} |")
        guard += [f'## Warm input checks with {slots} workers','', '| Question | Old input ms | New input ms | New NVIDIA HTTP ms | New non-HTTP NeMo ms | New lock wait ms |','|---|---:|---:|---:|---:|---:|']
        for q in new['questions']:
            o=olds[q['case']];input_events=subtree(ne,q['query_id'],'guard.input');nemo=duration(input_events,q['query_id'],'nemo.input');http=duration(input_events,q['query_id'],'http.nvidia.guard');lock=duration(input_events,q['query_id'],'nemo.lock_wait')
            guard.append(f"| {q['case']} | {1000*(duration(oe,o['query_id'],'guard.input') or 0):.2f} | {1000*(duration(ne,q['query_id'],'guard.input') or 0):.2f} | {1000*(http or 0):.2f} | {1000*((nemo or 0)-(http or 0)):.2f} | {1000*(lock or 0):.2f} |")
        guard += ['', '### Startup-only and warmup spans', '',
                  'These have no query trace ID because they run while worker slots initialize before accepting traffic. Different slots overlap. Summed durations across slots do not equal process startup wall time. The status import can trigger the first expensive Python package import before `_load` reaches its own import span.','',
                  '| Cold operation | Calls | Mean ms | Min ms | Max ms |','|---|---:|---:|---:|---:|']
        cold={}
        for e in ne:
            if e.get('trace_id') is None and e.get('event','').endswith('.end') and e['event'].startswith('nemo.'):
                cold.setdefault(e['event'][:-4],[]).append(e['duration_ms'])
        for name,values in sorted(cold.items()):guard.append(f'| {name} | {len(values)} | {statistics.mean(values):.2f} | {min(values):.2f} | {max(values):.2f} |')
    report += ['', '## Observed outcomes and transport', '', 'The successful DeepSeek two-worker burst took 21.228 seconds versus 38.722 seconds for the GLM path, a 45.2% lower elapsed burst. It produced one approved answer, two clarification requests and two reviews, compared with two approvals and three reviews previously. All six DeepSeek HTTP calls returned 200; Gemini was not called.', '', 'The successful DeepSeek four-worker retry took 15.646 seconds versus 29.193 seconds, a 46.4% lower elapsed burst. It produced one approved answer, three clarification requests and one review. Five DeepSeek HTTP calls returned 200; one DeepSeek connection timeout led to two successful Gemini calls. One Jina rerank HTTP 429 was retried successfully. These outcome and transport differences limit a pure model-speed claim. The same approved Pro advances case had worker duration 23.204 to 7.563 seconds with two slots and 28.969 to 12.562 seconds with four; its total waiting time also depends on nondeterministic admission order.', '', 'No successful full answer in these runs reached the five-second target. Faster clarification is a different outcome. Cache state and model-choice differences remain confounders.', '', '## Preserved failed four-worker attempt', '', 'The first DeepSeek four-worker attempt is retained in `tmp/deepseek_reddit_4.json` and its JSONL log. It drained in 0.798 seconds because every NVIDIA input guard call failed with ConnectionError and all queries went to review before retrieval or generation. This is an availability failure, not a speed improvement. If a retry artifact exists, the four-worker comparison above uses it and retains the failed attempt separately.']
    guard += ['', '## Observed warm-cost explanation', '', 'Across the two-worker burst, input guard elapsed averaged 674.89 ms and NVIDIA HTTP averaged 575.12 ms. Across the successful four-worker retry, input guard elapsed averaged 1151.20 ms and NVIDIA HTTP averaged 1101.44 ms. That is about 85% and 96% respectively in aggregate HTTP elapsed, which includes transport and provider waiting. The remainder includes framework work, scheduling and instrumentation. It is not attributed wholesale to any one function.', '', 'In these warm calls, PII masking took less than one millisecond and lock waiting remained below one millisecond. The large cold cost occurred before the submitted questions, during readiness. Each process first imports the NeMo package and each slot constructs a runtime. Under concurrent initialization some import spans overlap or wait for Python import locks, so their totals cannot be summed as startup wall time.','', '## Failed-call timing caveat', '', 'The initial four-worker attempt had five NVIDIA ConnectionError outcomes. Its very short HTTP timings measure failed connections rather than classification. Those cannot establish the latency of a successful safety check. A retry is identified separately in the comparison report.', '', '## How to interpret the delay','',
      'Cold multi-second import/runtime costs are paid during readiness, and are distinct from the user-request guard time in these warmed runs. Warm guard time includes the external NVIDIA request plus local NeMo orchestration. The difference between NeMo input elapsed and NVIDIA HTTP is aggregate non-HTTP work, not pure CPU or a specific proven framework function. Lock-wait spans establish whether contention matters. PII masking and response interpretation have separate local spans.','',
      'The NVIDIA HTTP span includes serialization, connection setup, transport, waiting for server work and response download. It cannot identify provider inference time, per-request DNS/TCP/TLS or connection reuse. The implementation uses `requests.post` for each guard request and does not explicitly reuse a persistent Session. A connection-reuse benchmark could investigate this, but these runs do not prove that connection setup caused the observed wait.','',
      'A faster answer model cannot eliminate this independent safety request. Possible future experiments are persistent connections, validated alternative classifier deployment, or framework overhead profiling. Removing classification, bypassing a failed guard or skipping checks would change safety behavior and is not a demonstrated equivalent optimization.']
    report += ['', '## Measurement limitations','', 'No answer correctness score is inferred from latency or a released status. Clarification/refusal/review outcomes are not verified full answers. CPU, peak RAM, browser paint, hosted SSE buffering, token-level timing and provider-private compute are not measured. Payload/answer text remains in temporary local artifacts and is omitted from this report. Historical GLM data has fewer guardrail subspans, so missing old substage measurements are unavailable rather than zero.']
    profile=Path('tmp/nemo-import-profile.log')
    if profile.exists():
        rows=[]
        for line in profile.read_text(encoding='utf-8').splitlines():
            m=re.match(r'import time:\s+(\d+)\s+\|\s+(\d+)\s+\|\s+(.+)',line)
            if m:rows.append((int(m[1]),int(m[2]),m[3].strip()))
        guard += ['', '## Separate offline Python import profile', '', 'A separate process ran `python -X importtime -c "from nemoguardrails.rails.llm.options import RailStatus"` with Hugging Face offline mode. It made no model calls. This diagnostic has import-profiler overhead and a different process state, so it explains dependency costs rather than replacing the live startup measurements. Inclusive and self times differ.','', '| Module | Self ms | Cumulative ms |', '|---|---:|---:|']
        for own,total,name in sorted(rows,reverse=True)[:12]:guard.append(f'| {name} | {own/1000:.2f} | {total/1000:.2f} |')
        root=[r for r in rows if r[2]=='nemoguardrails']
        if root:guard += ['',f'The separate profile recorded {len(rows)} imports and {root[0][1]/1000:.2f} ms cumulative for the NeMo package. Dependency imports are part of that cumulative total.']
    sample_run,sample_events=read('deepseek_reddit',2)
    if sample_run:
        trace=sample_run['questions'][1]['query_id']
        wanted={'nemo.status_import.end','nemo.lock_wait.end','nemo.pii_mask.end','http.nvidia.guard.end','nemo.nvidia_response_decode.end','nemo.interpret_result.end','guard.input.end'}
        sample=[e for e in subtree(sample_events,trace,'guard.input') if e.get('event') in wanted]
        guard += ['', '## Actual safe timing event sample', '', 'These end events belong to the Pro advance question in the successful two-worker DeepSeek run. They contain no question or source passage. Parent/span IDs join them to the full nested trace.', '', '```json', *[json.dumps(e) for e in sample], '```']
    Path('newbharatgst/DEEPSEEK_VS_GLM_CONCURRENT.md').write_text('\n'.join(report)+'\n',encoding='utf-8')
    Path('newbharatgst/INPUT_GUARDRAIL_EXPLAINED.md').write_text('\n'.join(guard)+'\n',encoding='utf-8')
    print('Wrote comparison and guardrail explanation reports.')


if __name__=='__main__':main()
