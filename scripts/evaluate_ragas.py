"""Export masked released cases, then optionally run bounded offline RAGAS evaluation."""
import argparse
import asyncio
from importlib.metadata import version
import json
from pathlib import Path

from gst_rag.auth import Settings
from gst_rag.evaluation import cases_from_store, create_metrics, evaluate_cases
from gst_rag.privacy import sanitize_payload
from gst_rag.store import Store


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, help='Optional JSON list of user_input, response, retrieved_contexts records')
    parser.add_argument('--limit', type=int, default=3, choices=range(1, 21))
    parser.add_argument('--strictness', type=int, default=3, choices=[1, 2, 3])
    parser.add_argument('--run', action='store_true', help='Explicitly invoke Gemini/Jina metrics; otherwise export only')
    parser.add_argument('--output', type=Path, default=Path('output/ragas/latest.json'))
    args = parser.parse_args()
    settings = Settings.local()
    cases = sanitize_payload(json.loads(args.dataset.read_text(encoding='utf-8')))[:args.limit] if args.dataset else cases_from_store(Store(settings.db_path), args.limit)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if not args.run:
        args.output.write_text(json.dumps(cases, indent=2), encoding='utf-8')
        print(json.dumps({'mode': 'masked_export_only', 'cases': len(cases), 'output': str(args.output)}))
        return
    if not cases:
        raise ValueError('No eligible released answers to evaluate')
    metrics, judge = create_metrics(settings, args.strictness)
    report = asyncio.run(evaluate_cases(cases, metrics))
    report.update(ragas_version=version('ragas'), judge_model=settings.gemini_model,
        judge_calls=judge.calls, judge_usage=judge.usage, strictness=args.strictness)
    args.output.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))
    if report['complete_count'] != report['sample_count']:
        raise SystemExit(1)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print(json.dumps({'error': type(error).__name__, 'message': 'Evaluation failed; no raw prompts or provider errors printed.'}))
        raise SystemExit(1) from None
