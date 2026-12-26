"""Build a local HTML and CSV review from completed Pro RAGAS verdicts."""
import csv
import json
import re
import statistics
import unicodedata
from collections import Counter
from html import escape as esc
from pathlib import Path

OUT = Path('output')
BASE = OUT / 'Pro104_semantic'
DATA = Path('data/app/pro104_focused')


def normalize(text):
    return re.sub('[^a-z0-9]', '', unicodedata.normalize('NFKC', text).casefold())


def average_precision(values):
    return sum(sum(values[:k]) / k for k, verdict in enumerate(values, 1) if verdict) / max(1, sum(values))


def summarize(groups, cutoff=None):
    verdicts = [[row['useful'] for row in group[:cutoff]] for group in groups]
    n = sum(map(len, verdicts))
    good = sum(map(sum, verdicts))
    return dict(questions=len(groups), chunks=n, useful=good, precision=good/n,
                macro=statistics.mean(map(statistics.mean, verdicts)),
                ap=statistics.mean(map(average_precision, verdicts)),
                any_useful=sum(map(any, verdicts)), all_useful=sum(map(all, verdicts)))


def load_groups():
    result = json.loads(BASE.with_suffix('.json').read_bytes())
    gold = list(map(json.loads, (OUT/'Bharat_GST_Pro_Ground_Truth.jsonl').read_bytes().splitlines()))
    groups = []
    for g, (ap, decisions) in zip(gold, result['results'], strict=True):
        trace = json.loads((DATA/(g['id']+'.json')).read_bytes())
        assert g['question'] == trace['question']
        group = []
        for k, (c,d) in enumerate(zip(trace['packet']['citations'], decisions, strict=True), 1):
            assert d['verdict'] in (0, 1) and d['reason'] and d['model'] == result['model']
            exact = any(e['document_id'] == c['document_id'] and e['page'] in c['pages']
                        and normalize(e['quote']) in normalize(c['excerpt']) for e in g['evidence'])
            group.append(dict(id=g['id'], category='Notification' if g['target_document_id'].startswith('notification') else 'Book',
                              question=g['question'], reference=g['reference_answer'], rank=k,
                              citation=c['citation_id'], source_type=c['source_type'], source=c['source_name'],
                              pages=', '.join(map(str,c['pages'])), useful=d['verdict'], exact_quote=int(exact),
                              reason=d['reason'], excerpt=c['excerpt'], ragas_ap=ap, prompt_sha256=d['digest']))
        assert abs(average_precision([x['useful'] for x in group]) - ap) < 1e-8
        groups.append(group)
    assert len(groups) == 104 and sum(map(len, groups)) == 368
    return groups, result


def write_csv(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow({k: "'" + v if isinstance(v, str) and v.lstrip().startswith(('=', '+', '-', '@')) else v
                             for k, v in row.items()})


def report(groups, result):
    all_rows = [x for group in groups for x in group]
    write_csv(BASE.with_suffix('.csv'), all_rows)
    write_csv(OUT/'Pro104_semantic_questions.csv',
              [dict(id=g[0]['id'], question=g[0]['question'], category=g[0]['category'],
                    verdicts=' '.join(str(r['useful']) for r in g), **summarize([g])) for g in groups])
    cross = Counter((x['exact_quote'], x['useful']) for x in all_rows)
    print('Exact match vs useful', cross)
    overall = summarize(groups)
    sections = [('Full payload', groups, None), ('First 5', groups, 5), ('First 3', groups, 3),
                ('First 1', groups, 1)] + [(kind, [g for g in groups if g[0]['category']==kind], None)
                                             for kind in ('Book','Notification')]
    matrix = []
    for name, selection, k in sections:
        s = summarize(selection, k)
        print(name, s)
        matrix.append(f"""<tr><td>{name}</td><td>{s['questions']}</td><td>{s['useful']} / {s['chunks']}</td>
        <td>{s['precision']:.2%}</td><td>{s['macro']:.2%}</td><td>{s['ap']:.2%}</td>
        <td>{s['any_useful']}</td></tr>""")
    for label in ('icai_book','firm_book','notification'):
        counts = [r['useful'] for r in all_rows if r['source_type']==label]
        print(label,sum(counts),len(counts))
    print('No useful evidence', [g[0]['id'] for g in groups if not any(r['useful'] for r in g)])
    print('By rank', [(k, sum(r['useful'] for r in all_rows if r['rank']==k),
                      sum(r['rank']==k for r in all_rows)) for k in range(1,10)])
    header = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Bharat GST | Passage relevance</title>
<style>
*{{box-sizing:border-box}}body{{font:16px/1.55 system-ui,sans-serif;color:#112d44;background:#f3f6fa;margin:0}}
main{{max-width:1080px;margin:auto;padding:24px 16px 60px}}header{{background:#102f49;color:white;padding:26px;border-radius:16px}}
h1{{font:clamp(32px,5vw,50px) Georgia;margin:14px 0}}h2{{font:28px Georgia}}
section,details,nav{{background:white;border:1px solid #d7e2eb;padding:18px;border-radius:12px;margin-top:14px}}
section{{overflow:auto}}table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}}
th,td{{text-align:right;padding:9px;border-bottom:1px solid #d7e2eb;white-space:nowrap}}td:first-child,th:first-child{{text-align:left}}
summary{{cursor:pointer;font-weight:600}}small{{display:block;font-size:14px;color:#526979;margin:6px 0}}
nav{{display:flex;flex-wrap:wrap;gap:8px;position:sticky;top:0;background:#f3f6fa}}
input,select{{padding:10px;border-radius:8px;border:1px solid #bbcddc;font:inherit;max-width:100%}}input{{flex:1}}
article{{padding:12px 16px;margin:12px 0;border-left:4px solid #158069;background:#f3faf8}}
article.bad{{background:#fff6f1;border-color:#b14418}}article details{{white-space:pre-wrap;overflow-wrap:anywhere;font-size:14px}}
article summary{{white-space:normal}}span{{align-self:center}}.ref{{padding:12px;background:#eef4fb}}b{{font-weight:650}}
</style><main><header>BHARAT GST &nbsp; / &nbsp; PRO &nbsp; / &nbsp; EVIDENCE REVIEW
<h1>{overall['useful']} of 368 passages judged useful</h1>
<b>{overall['precision']:.2%} pooled precision</b> &nbsp; · &nbsp; {overall['macro']:.2%} mean per question
&nbsp; · &nbsp; {overall['ap']:.2%} RAGAS context precision
<p>104 questions · {esc(result['model'])} · RAGAS {esc(result['ragas'])}</p></header>
<section><h2>How much context helped?</h2>
<table><tr><th>Selection</th><th>Questions</th><th>Useful / evaluated</th><th>Pooled</th><th>Mean</th><th>RAGAS AP</th><th>Any useful</th></tr>
{''.join(matrix)}</table>
<p>The full payload is the saved input to the Gemini request builder. First k uses up to k passages in final prompt order. Pooled precision gives each passage equal weight. Mean precision gives each question equal weight. Average precision (AP) rewards useful passages early in the list. Trailing irrelevant passages do not reduce AP.</p>
<p>A useful passage directly supports at least part of the reference answer. Paraphrases and applicable examples count. Shared keywords alone do not. The NVIDIA judge evaluated each passage independently. Gemini was off.</p>
<p>{cross[0,1]} useful passages lacked a full matching quote on its labelled page. {cross[1,0]} passages contained a matching quote yet were rated unhelpful. Inspect disagreements below.</p>
<h2>Two decisions worth checking</h2>
<p><b>GST-007 · S1 · ICAI p. 76</b> The judge rejected the passage because it did not settle the specific chassis scenario. It does support the general principal-supply rule given in the reference answer. This may be a false negative.</p>
<p><b>GST-020 · S8 · Chapter 12 p. 9</b> The judge accepted a passage about Central Excise. Its analogy to transaction value may be useful background, but it does not establish the conditions in the GST reference answer. This may be a false positive.</p>
<p>Both original verdicts are retained. These are model judgments on the same development questions used to tune retrieval. They do not establish completeness, tax accuracy, or performance on unseen questions. Private report containing Pro excerpts.</p></section>
<nav><input id="q" placeholder="Find a question, ID or source"><select id="pick"><option value="">All passages</option>
<option value="bad">Not useful</option><option value="good">Useful</option><option value="diff">Quote disagreements</option>
<option value="none">No useful passage</option></select><span id="count"></span></nav>"""
    output = [header]
    for group in sorted(groups, key=lambda g: statistics.mean(r['useful'] for r in g)):
        row = group[0]
        n = sum(x['useful'] for x in group)
        output.append(f"""<details class="case {'none' if not n else ''}"><summary>{esc(row['id'])} · {esc(row['question'])}
        <small>{n}/{len(group)} useful · {n/len(group):.1%} precision · {row['ragas_ap']:.1%} RAGAS AP</small></summary>
        <p class="ref"><b>Reference answer</b><br>{esc(row['reference'])}</p>""")
        for r in group:
            output.append(f"""<article class="{'good' if r['useful'] else 'bad'} {'diff' if r['useful']!=r['exact_quote'] else ''}">
            <b>#{r['rank']} · {'Useful' if r['useful'] else 'Not useful'}</b>
            <small>{esc(r['source'])} · PDF pp. {esc(r['pages'])} · {'Exact quote' if r['exact_quote'] else 'No exact quote'}</small>
            {esc(r['reason'])}<details><summary>Read the passage</summary>{esc(r['excerpt'])}</details></article>""")
        output.append('</details>')
    output.append("""<script>
const search=document.querySelector('#q'),pick=document.querySelector('#pick');
function filter(){let n=0,m=0;for(const d of document.querySelectorAll('.case')){
let found=0;for(const a of d.querySelectorAll('article')){
a.hidden=!!pick.value && !(pick.value==='none'?d:a).classList.contains(pick.value);
if(!a.hidden)found++}
d.hidden=!found||!d.textContent.toLowerCase().includes(search.value.toLowerCase());
if(!d.hidden){n++;m+=found}}
document.querySelector('#count').textContent=n+' questions · '+m+' passages'}
search.oninput=pick.onchange=filter;filter()</script></main></html>""")
    BASE.with_suffix('.html').write_text('\n'.join(output), encoding='utf8')


if __name__=='__main__':
    report(*load_groups())

