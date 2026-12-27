"""Rebuild a production draft request locally without calling GLM or Gemini."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
from unittest.mock import patch
from gst_rag.auth import Settings
from gst_rag.service import RetrievalService
from gst_rag.generation import IndieRouterClient


class CaptureSession:
    def __init__(self, path): self.path = path
    def post(self, url, **kwargs):
        # Credentials are deliberately excluded from the exported artifact.
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(kwargs['json'], ensure_ascii=False, indent=2), encoding='utf-8')
        class Response:
            status_code=200
            content=b'{}'
            def json(self):
                return {'choices':[{'finish_reason':'stop','message':{'content':'{}'}}]}
        return Response()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',default='tmp/glm-request.json')
    parser.add_argument('--plan',choices=('plus','pro'),default='pro')
    parser.add_argument('--question',default='I am a freelancer receiving an advance for services before completing the project or issuing the final invoice. When does GST become payable on the advance, and what document should I issue?')
    args=parser.parse_args()
    settings=replace(Settings.local(), retriever='hybrid_local', reranker='off')
    # Local-only replay. Historical remote rerank output was not retained.
    # A missing query embedding must stop instead of making an API call.
    with patch('gst_rag.vector_store._AppJina._embed', side_effect=RuntimeError('Offline replay requires a cached query embedding')):
        packet=RetrievalService(settings).retrieve(args.question, [], None, args.plan)
    evidence=packet['citations']
    if any(c['source_type']=='firm_book' for c in evidence) and not settings.indierouter_allow_firm_content:
        raise RuntimeError('Firm-content export is disabled')
    data={'question':args.question,'as_of':None,'topic_ids':[], 'current_law_verified':False,
          'evidence':[{'citation_id':c['citation_id'],'source_type':c['source_type'],
                       'excerpt':c['excerpt'],'truncated_for_budget':c.get('truncated_for_budget',False)} for c in evidence]}
    # Invoke the real adapter body builder with a capture-only transport.
    IndieRouterClient(settings,CaptureSession(Path(args.output))).generate(data)
    print('Exported newly rebuilt request to '+args.output)
    print('Model '+settings.indierouter_model+'; max_tokens '+str(settings.indierouter_max_output_tokens))
    print('Evidence passages '+str(len(evidence))+'. No GLM or Gemini request was sent.')
    print('Offline replay uses cached embeddings and omits remote reranking; it is not the historical request body.')


if __name__=='__main__':main()
