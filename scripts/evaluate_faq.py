"""Cache masked NVIDIA evaluations of frozen Pro evidence and Gemini outputs."""
import asyncio, os, time, sys, json, hashlib, math, re
from pathlib import Path
from importlib.metadata import version
os.environ['RAGAS_DO_NOT_TRACK']='true'
import requests
from dotenv import dotenv_values
from gst_rag.privacy import redact_sensitive
from ragas.metrics.collections import Faithfulness, ContextRecall, AnswerAccuracy
from ragas.llms.base import InstructorBaseRagasLLM

from gst_rag.judge import RAGAS_PROMPT, POINT_PROMPT, point_input, validate_checks, evidence
import argparse
parser=argparse.ArgumentParser(description="Score saved Pro answers. --run sends masked data to NVIDIA.")
parser.add_argument("--run",action="store_true")
parser.add_argument("--id",choices=list(json.loads(Path("output/FAQ20_points.json").read_bytes()))+["GST-155"])
parser.add_argument("--mode",choices=["points","accuracy","faith","recall","all"],default="points")
args_cli=parser.parse_args()
source_dir=Path("data/app/faq_blind_v4/outputs")
root=source_dir.parent/"judge_v2"
root.mkdir(exist_ok=True)
cache=root/"judgments"
cache.mkdir(exist_ok=True)
model="nvidia/nemotron-3.5-lightning-30b-a3b"
system=RAGAS_PROMPT
key=os.getenv("NVIDIA_API_KEY") or dotenv_values(".env").get("NVIDIA_API_KEY")
gate=asyncio.Lock()
next_start=0.
def call(prompt, instruction=system):
    if not args_cli.run or not key:raise SystemExit("Live run requires --run and NVIDIA_API_KEY")
    body=dict(model=model,messages=[dict(role="system",content=instruction),dict(role="user",content=prompt)],
              temperature=0,max_tokens=3000,stream=False,chat_template_kwargs={"enable_thinking":False})
    resp=requests.post("https://integrate.api.nvidia.com/v1/chat/completions",json=body,
        headers={"Authorization":"Bearer "+key},timeout=(10,90),allow_redirects=False)
    if resp.status_code!=200:return resp.status_code,None,resp.headers.get("Retry-After","")
    text=resp.json()["choices"][0]["message"]["content"]
    return 200,json.loads(text[text.index("{"):text.rindex("}")+1]),""

class Judge(InstructorBaseRagasLLM):
    def __init__(self,qid):
        self.id=qid
        self.logs=[]
    def generate(self,*a,**kw):raise NotImplementedError
    async def agenerate(self,prompt,response_model):
        global next_start
        prompt=redact_sensitive(prompt)
        digest=hashlib.sha256((model+system+prompt).encode()).hexdigest()
        f=cache/f"{self.id}_{response_model.__name__}_{digest[:16]}.json"
        for attempt in range(5):
            if f.exists():
                result=response_model.model_validate(json.loads(f.read_bytes()))
                self.logs.append(result.model_dump())
                return result
            if not args_cli.run:raise ValueError("not cached")
            async with gate:
                while next_start>time.monotonic():
                    await asyncio.sleep(max(0,next_start-time.monotonic()))
                next_start=time.monotonic()+2.2
            try:
                status,obj,retry=await asyncio.to_thread(call,prompt)
                if status==429:
                    raise SystemExit("NVIDIA HTTP 429. Stopped without retry.")
                if status in (401,402,403):raise SystemExit("No NVIDIA access")
                if status!=200:raise ValueError(status)
                result=response_model.model_validate(obj)
                if hasattr(result,'rating') and result.rating not in (0,2,4):raise ValueError()
                if hasattr(result,'classifications') and (not result.classifications or any(x.attributed not in (0,1) for x in result.classifications)):raise ValueError()
                if hasattr(result,'statements'):
                    if not result.statements:raise ValueError()
                    if response_model.__name__=='NLIStatementOutput':
                        if any(x.verdict not in (0,1) for x in result.statements) or len(result.statements)!=len(self.logs[0]['statements']):raise ValueError()
                f.write_text(result.model_dump_json(),encoding="utf8")
                self.logs.append(result.model_dump())
                return result
            except (ValueError,TypeError,KeyError,IndexError,requests.RequestException) as exc:
                print(self.id,response_model.__name__,type(exc).__name__,attempt,flush=True)
                await asyncio.sleep(3+attempt*2)
        raise RuntimeError('judge failure')

gold=[]
for file in ('FAQ20_references.jsonl',):
    gold.extend(map(json.loads,Path("output",file).read_bytes().splitlines()))
sem=asyncio.Semaphore(4)
async def score(g,mode):
    async with sem:
        qid=g['id']
        source=source_dir/(qid+'.json')

        if not source.exists() or (g['scope']=='partial' and mode!='faith'):return
        trace=json.loads(source.read_bytes())
        if trace['question']!=g['question']:raise ValueError('Question mismatch')
        if mode=='points':
            if not trace.get('draft_text'):return
            data=point_input(g | {'points':points[qid]},trace)
            prompt=json.dumps(data,ensure_ascii=False) + (
                f"\nEvaluate exactly {len(data['points'])} reference point(s). "
                f"Only these check IDs are allowed: {[p['id'] for p in data['points']]}. "
                "Never create checks for answer lines, documents or citations.")
            digest=hashlib.sha256((model+POINT_PROMPT+prompt).encode()).hexdigest()
            dest=root/(qid+'_points.json')
            if dest.exists():
                old=json.loads(dest.read_bytes())
                if old.get('digest')==digest:
                    validate_checks(data,old)
                    print(qid,'cached')
                    return
            if not args_cli.run:
                print(qid,'ready, not scored')
                return
            status,obj,_=call(prompt,POINT_PROMPT)
            if status!=200:raise SystemExit(f'NVIDIA HTTP {status}. Stopped.')
            try:
                checks=validate_checks(data,obj)
            except (ValueError,TypeError,KeyError):
                print(qid,'INVALID judge output, excluded pending review',[(x.get('id'),x.get('status'),x.get('answer_ids'),x.get('notification_id')) for x in obj.get('checks',[]) if isinstance(x,dict)])
                return
            dest.write_text(json.dumps(dict(model=model,digest=digest,checks=checks,delivery=trace['status'])),encoding='utf8')
            print(qid,[c['status'] for c in checks],flush=True)
            await asyncio.sleep(3)
            return
        contexts=[json.dumps(c,ensure_ascii=False) for c in evidence(trace['packet'])]
        if not contexts:return
        args=dict(user_input=g['question'],retrieved_contexts=contexts,reference=g['reference_answer'])
        if mode!='recall':
            if trace['packet']['generation']!='validated_private_draft':return
            a=trace['packet']['generated_answer']
            args['response']=' '.join([c['text'] for k in ('book_explanation','latest_notification','practical_effect') for c in a[k]]+a['limitations'])
            if mode=='faith':args.pop('reference')
            if mode=='accuracy':args.pop('retrieved_contexts')
        j=Judge(qid)
        dest=root/(qid+'_'+mode+'.json')
        cls=dict(recall=ContextRecall,faith=Faithfulness,accuracy=AnswerAccuracy)[mode]
        try:
            result=await cls(llm=j).ascore(**args)
            if not math.isfinite(result.value) or len(j.logs)!=(1 if mode=='recall' else 2):raise ValueError("incomplete")
            dest.write_text(json.dumps(dict(value=result.value,details=j.logs,model=model,ragas=version('ragas'))),encoding='utf8')
            print(qid,mode,round(result.value,3),flush=True)
        except Exception as e:print(qid,mode,'FAILED',type(e).__name__,flush=True)
points=json.loads(Path("output/FAQ20_points.json").read_bytes())
async def main():
    modes=['points','accuracy','faith','recall'] if args_cli.mode=='all' else [args_cli.mode]
    for mode in modes:
        for g in gold:
            if not args_cli.id or g['id']==args_cli.id:
                await score(g,mode)
if __name__=='__main__':asyncio.run(main())
