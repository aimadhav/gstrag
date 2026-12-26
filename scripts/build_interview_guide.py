"""Build the curated interview handbook PDF from its editable Markdown source.

Use the bundled document Python runtime (reportlab + pypdf). No network calls.
"""
from __future__ import annotations

import html
import json
import math
from pathlib import Path
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, Flowable, Frame, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'docs/INTERVIEW_GUIDE.md'
OUT = ROOT / 'output/pdf/Bharat_GST_Interview_Guide.pdf'
TMP = ROOT / 'tmp/pdfs/interview_guide'
W, H = A4
M = 43
BODY_W = W - 2*M
BODY_H = H - 132
NAVY = colors.HexColor('#142B44')
TEAL = colors.HexColor('#176B70')
INK = colors.HexColor('#25384B')
MUTED = colors.HexColor('#586B7B')
PALE = colors.HexColor('#F0F5F7')
RULE = colors.HexColor('#D7E1E7')


def fonts():
    base = Path('C:/Windows/Fonts')
    for name, filename in [('Body','segoeui.ttf'),('BodyB','segoeuib.ttf'),('BodyI','segoeuii.ttf'),
                           ('Display','georgiab.ttf'),('Code','consola.ttf')]:
        pdfmetrics.registerFont(TTFont(name, str(base/filename)))
    pdfmetrics.registerFontFamily('Body', normal='Body', bold='BodyB', italic='BodyI', boldItalic='BodyB')


def plain(text):
    for dash in ['\u2011','\u2010','\u2013','\u2014','\u2212']:
        text = text.replace(dash, '-')
    return text.replace('\u2018', "'").replace('\u2019', "'").replace('\u201c','"').replace('\u201d','"')


def rich(text):
    text = html.escape(plain(text), quote=False)
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
    text = re.sub(r'`([^`]+)`', r'<font name="Code">\1</font>', text)
    text = re.sub(r'(https?://[^\s<>]+)', lambda m: '<link color="#176B70" href="'+m.group(1)+'">'+m.group(1)+'</link>', text)
    return text


def styles():
    common = dict(fontName='Body', textColor=INK, alignment=TA_LEFT, splitLongWords=1)
    return {
        'body': ParagraphStyle('body', fontSize=10.1, leading=14.3, spaceAfter=8, **common),
        'small': ParagraphStyle('small', fontSize=8.35, leading=11.4, spaceAfter=7, textColor=MUTED, fontName='Body', splitLongWords=1),
        'h1': ParagraphStyle('h1', fontName='Display', fontSize=24, leading=29, textColor=NAVY, spaceAfter=8),
        'deck': ParagraphStyle('deck', fontSize=10.3, leading=14.1, spaceAfter=17, textColor=MUTED, fontName='Body'),
        'eyebrow': ParagraphStyle('eyebrow', fontName='BodyB', fontSize=8.3, leading=11, textColor=TEAL, spaceAfter=8),
        'h2': ParagraphStyle('h2', fontName='BodyB', fontSize=11.7, leading=15.1, textColor=NAVY, spaceBefore=8, spaceAfter=7),
        'question': ParagraphStyle('question', fontName='BodyB', fontSize=11.1, leading=14.7, textColor=NAVY, spaceBefore=9, spaceAfter=6),
        'probe': ParagraphStyle('probe', fontName='BodyI', fontSize=9.2, leading=12.5, textColor=TEAL, spaceAfter=6),
        'quote': ParagraphStyle('quote', fontSize=9.6, leading=13.5, leftIndent=10, rightIndent=9, borderPadding=9, borderWidth=.7, borderColor=RULE, backColor=PALE, spaceBefore=4, spaceAfter=12, **common),
        'bullet': ParagraphStyle('bullet', fontSize=9.8, leading=13.7, leftIndent=11, firstLineIndent=-9, spaceAfter=6, **common),
        'th': ParagraphStyle('th', fontName='BodyB', fontSize=8.5, leading=11.1, textColor=colors.white, splitLongWords=1),
        'td': ParagraphStyle('td', fontSize=8.6, leading=11.6, spaceAfter=0, **common),
        'code': ParagraphStyle('code', fontName='Code', fontSize=7.7, leading=10.5, textColor=INK, splitLongWords=1),
    }


class Index(Flowable):
    def __init__(self, pages):
        super().__init__()
        groups = [('status','Status and measured evidence'),('pitch','Opening pitch and role tracks'),
            ('architecture','System map and code walkthrough'),('results','Results you can defend'),
            ('decisions-rag','Retrieval and application tradeoffs'),('qa-product','Q001-012  Scope, RAG and parsing'),
            ('qa-chunks','Q013-020  Chunks, parents and budgets'),('qa-embeddings','Q021-032  Embeddings, index and reranking'),
            ('qa-generation','Q033-040  Generation and citations'),('qa-notifications','Q041-044  Notifications and freshness'),
            ('qa-privacy','Q045-056  Privacy, NeMo and access'),('qa-worker','Q057-064  Workers and database'),
            ('qa-history','Q065-072  History and frontend'),('qa-publication','Q073-076  Uploads and imports'),
            ('qa-metrics','Q077-084  Metrics and RAGAS'),('qa-observability','Q085-092  Tracing and tests'),
            ('qa-scale','Q093-104  Scaling, future and ownership'),('failures-one','Observed failures and failure matrix'),
            ('roadmap','Roadmap and experiment designs'),('demo','Demo and resume rehearsal'),
            ('quick-sheet','Last minute revision sheet'),('local-evidence','Evidence, commands and references')]
        numbers={p['slug']:i+1 for i,p in enumerate(pages)}
        self.entries=[(slug,title,numbers[slug],'') for slug,title in groups]
        self.width = BODY_W
        self.rows = math.ceil(len(self.entries)/2)
        self.height = self.rows*15+8

    def draw(self):
        c = self.canv
        col_w = (self.width-23)/2
        for i,(slug,title,number,group) in enumerate(self.entries):
            col, row = divmod(i,self.rows)
            x,y = col*(col_w+23),self.height-12-row*15
            text = plain(title)
            if group.startswith('QUESTIONS'):
                text = group.replace('QUESTIONS ','Q').replace(' TO ','-')+'  '+text
            c.setFillColor(TEAL); c.setFont('Body',8.05)
            while pdfmetrics.stringWidth(text,'Body',8.05)>col_w-25:
                text=text[:-4]+'...'
            c.drawString(x,y,text)
            c.setFont('BodyB',8.05);c.drawRightString(x+col_w,y,str(number))
            c.linkRect('',slug,(x,y-3,x+col_w,y+11),relative=1,thickness=0)


class SystemMap(Flowable):
    def __init__(self):
        super().__init__();self.width=BODY_W;self.height=188

    def draw(self):
        c=self.canv
        labels=[('INGESTION', [('Admin PDF','Hash and reserve'),('Docling','Structure and chunks'),('Review','Private staged source'),('Activate','Vectors and snapshot')]),
                ('QUESTION', [('Mask and guard','Current account plan'),('Retrieve','Rerank and pack'),('Gemini','Draft and verify'),('Commit','Answer or safe route')])]
        gap=11; box_w=(self.width-3*gap)/4
        for r,(label,boxes) in enumerate(labels):
            y=self.height-33-r*74
            c.setFillColor(TEAL);c.setFont('BodyB',8);c.drawString(0,y+20,label)
            for i,(title,subtitle) in enumerate(boxes):
                x=i*(box_w+gap)
                c.setFillColor(PALE);c.setStrokeColor(RULE);c.roundRect(x,y-26,box_w,39,5,fill=1,stroke=1)
                c.setFillColor(NAVY);c.setFont('BodyB',9.4);c.drawCentredString(x+box_w/2,y-2,title)
                c.setFillColor(MUTED);c.setFont('Body',7.6);c.drawCentredString(x+box_w/2,y-15,subtitle)
                if i<3:
                    ax=x+box_w+2;ay=y-7;c.setStrokeColor(TEAL);c.line(ax,ay,ax+gap-4,ay)
                    c.line(ax+gap-7,ay+2.4,ax+gap-4,ay);c.line(ax+gap-7,ay-2.4,ax+gap-4,ay)
        c.setFillColor(NAVY);c.roundRect(0,0,self.width,30,5,fill=1,stroke=0)
        c.setFillColor(colors.white);c.setFont('Body',8.2)
        c.drawCentredString(self.width/2,18,'Backend authority  /  Source provenance  /  Private review states')
        c.setFont('Body',7.4);c.drawCentredString(self.width/2,7,'RAGAS runs separately. Langfuse receives stage metadata only.')


class Cover(Flowable):
    def __init__(self, count, topics):
        super().__init__();self.width=BODY_W;self.height=BODY_H-6;self.count=count;self.topics=topics

    def draw(self):
        c=self.canv
        y=self.height
        c.setFillColor(TEAL);c.rect(0,y-10,34,5,fill=1,stroke=0)
        c.setFont('BodyB',10);c.drawString(0,y-37,'ENGINEERING FIELD GUIDE')
        c.setFillColor(NAVY);c.setFont('Display',38)
        for offset,line in [(112,'Bharat GST'),(161,'Interview Guide')]:
            c.drawString(0,y-offset,line)
        c.setFillColor(MUTED);c.setFont('Body',14)
        c.drawString(0,y-203,'Architecture decisions, tradeoffs and failure analysis')
        c.setStrokeColor(RULE);c.line(0,y-226,self.width,y-226)
        c.setFillColor(INK);c.setFont('Body',11)
        lines=['Prepared for GenAI, AI and ML, backend and full stack interviews.',
               'A practical guide to explaining the code and defending its limits.']
        for i,line in enumerate(lines):c.drawString(0,y-260-i*18,line)
        labels=[(str(self.count),'CORE QUESTIONS'),(str(self.topics),'QUESTION CHAPTERS'),('3','INTERVIEW ROLE TRACKS')]
        bw=(self.width-24)/3
        for i,(value,label) in enumerate(labels):
            x=i*(bw+12)
            c.setFillColor(PALE);c.roundRect(x,y-399,bw,80,6,fill=1,stroke=0)
            c.setFillColor(TEAL);c.setFont('BodyB',27);c.drawString(x+14,y-356,value)
            c.setFillColor(MUTED);c.setFont('BodyB',7.3);c.drawString(x+14,y-379,label)
        c.setFillColor(INK);c.setFont('Body',10)
        c.drawString(0,y-440,'Includes probing follow ups, code anchors, real incidents,')
        c.drawString(0,y-457,'evaluation evidence and proposed next experiments.')
        c.setFillColor(NAVY);c.roundRect(0,20,self.width,106,6,fill=1,stroke=0)
        c.setFillColor(colors.white);c.setFont('BodyB',10);c.drawString(17,101,'LOCAL IMPLEMENTATION  |  HONEST EVIDENCE')
        c.setFont('Body',9.2)
        for i,line in enumerate(['Prepared 1 November 2026. Latest saved assurance evidence: 28 October.',
                                 'No claim of comprehensive GST accuracy, universal PII detection,',
                                 'production-scale operations or a passed production capstone.']):
            c.drawString(17,80-i*15,line)
        c.setFillColor(MUTED);c.setFont('Body',8.3);c.drawString(0,1,'Study the decisions. Rehearse the failure. Know what you have not proved.')


def parse_pages(text):
    pattern = re.compile(r'<!-- page: (.*?) \| (.*?) \| (.*?) \| (.*?) -->')
    hits=list(pattern.finditer(text));pages=[]
    for i,hit in enumerate(hits):
        slug,group,title,deck=hit.groups()
        body=text[hit.end():hits[i+1].start() if i+1<len(hits) else len(text)].strip()
        pages.append(dict(slug=slug,group=group,title=title,deck=deck,body=body))
    return pages


def table_flow(lines,st):
    rows=[]
    for line in lines:
        cells=[x.strip() for x in line.strip().strip('|').split('|')]
        if all(re.fullmatch(r':?-+:?',x) for x in cells):continue
        rows.append(cells)
    n=len(rows[0])
    if any(len(row)!=n for row in rows):raise ValueError('Unequal table row lengths')
    ratios={2:[.31,.69],3:[.23,.37,.40],4:[.19,.27,.29,.25]}.get(n,[1/n]*n)
    data=[[Paragraph(rich(t),st['th'] if i==0 else st['td']) for t in row] for i,row in enumerate(rows)]
    table=Table(data,colWidths=[BODY_W*r for r in ratios],hAlign='LEFT')
    table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('VALIGN',(0,0),(-1,-1),'TOP'),
        ('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),
        ('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),
        ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,PALE]),
        ('LINEBELOW',(0,-1),(-1,-1),.5,RULE)]))
    return [table,Spacer(1,11)]


def body_flow(body,st,pages):
    lines=body.splitlines();flow=[];i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line:i+=1;continue
        if line=='<!-- index -->':flow.append(Index(pages));i+=1;continue
        if line=='<!-- architecture -->':flow.extend([SystemMap(),Spacer(1,12)]);i+=1;continue
        if line.startswith('|'):
            table=[]
            while i<len(lines) and lines[i].strip().startswith('|'):table.append(lines[i]);i+=1
            flow.extend(table_flow(table,st));continue
        if line.startswith('```'):
            i+=1;code=[]
            while i<len(lines) and not lines[i].startswith('```'):code.append(lines[i]);i+=1
            cells=[[Paragraph(html.escape(plain(l)) or ' ',st['code'])] for l in code]
            t=Table(cells,colWidths=[BODY_W],hAlign='LEFT')
            t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),PALE),('BOX',(0,0),(-1,-1),.5,RULE),
                ('LEFTPADDING',(0,0),(-1,-1),9),('RIGHTPADDING',(0,0),(-1,-1),9),
                ('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]))
            flow.extend([t,Spacer(1,10)]);i+=1;continue
        if line.startswith('### '):flow.append(Paragraph(rich(line[4:]),st['question']));i+=1;continue
        if line.startswith('## '):flow.append(Paragraph(rich(line[3:]),st['h2']));i+=1;continue
        if line.startswith('> '):flow.append(Paragraph(rich(line[2:]),st['quote']));i+=1;continue
        if line.startswith('- ') or re.match(r'^\d+\. ',line):
            prefix='- ' if line.startswith('- ') else ''
            text=line[2:] if prefix else line
            flow.append(Paragraph(rich(prefix+text),st['bullet']));i+=1;continue
        chunk=[line];i+=1
        while i<len(lines) and lines[i].strip() and not lines[i].lstrip().startswith(('#','|','```','<!--','>','- ')):
            chunk.append(lines[i].strip());i+=1
        text=' '.join(chunk)
        kind='probe' if text.startswith('**If pressed.**') else 'small' if text.startswith(('Code anchors:','Source reports:','Rehearsal rule:')) else 'body'
        flow.append(Paragraph(rich(text),st[kind]))
    return flow


def main():
    fonts();st=styles();text=SOURCE.read_text(encoding='utf-8');pages=parse_pages(text)
    questions=re.findall(r'^### Q(\d{3}) ',text,re.M)
    assert questions==[f'{i:03}' for i in range(1,105)],'Question IDs must be sequential 001-104'
    OUT.parent.mkdir(parents=True,exist_ok=True);TMP.mkdir(parents=True,exist_ok=True)
    doc=BaseDocTemplate(str(OUT),pagesize=A4,leftMargin=M,rightMargin=M,topMargin=76,bottomMargin=56,
        title='Bharat GST Interview Guide',author='Bharat GST project preparation',
        subject='Implementation decisions and evidence snapshot prepared 1 November 2026',pageCompression=1)

    def chrome(c,d):
        p=pages[d.page-1] if d.page<=len(pages) else None
        if not p:raise ValueError('Unexpected overflow page')
        c.bookmarkPage(p['slug']);c.addOutlineEntry(plain(p['title']),p['slug'],0,False)
        c.saveState()
        if d.page>1:
            c.setStrokeColor(RULE);c.line(M,H-43,W-M,H-43)
            c.setFillColor(NAVY);c.setFont('BodyB',8.5);c.drawString(M,H-32,'BHARAT GST  /  INTERVIEW GUIDE')
            c.setFillColor(MUTED);c.setFont('Body',7.6);c.drawRightString(W-M,H-32,p['group'])
        c.setStrokeColor(RULE);c.line(M,39,W-M,39)
        c.setFillColor(MUTED);c.setFont('Body',7.7);c.drawString(M,25,'Local project snapshot  |  Prepared 01 Nov 2026')
        c.setFont('BodyB',8);c.drawRightString(W-M,25,f'{d.page:02} / {len(pages):02}')
        c.restoreState()

    frame=Frame(M,52,BODY_W,BODY_H,leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)
    doc.addPageTemplates(PageTemplate(id='handbook',frames=[frame],onPage=chrome))
    story=[];measure=[]
    for i,p in enumerate(pages):
        if p['slug']=='cover':flow=[Cover(len(questions),sum(x['slug'].startswith('qa-') for x in pages))]
        else:
            flow=[Paragraph(rich(p['group']),st['eyebrow']),Paragraph(rich(p['title']),st['h1']),Paragraph(rich(p['deck']),st['deck'])]
            flow+=body_flow(p['body'],st,pages)
        height=0
        for f in flow:
            _,h=f.wrap(BODY_W,10000)
            height+=h+f.getSpaceBefore()+f.getSpaceAfter()
        measure.append({'page':i+1,'slug':p['slug'],'height':round(height,1),'budget':round(BODY_H,1)})
        story.extend(flow)
        if i<len(pages)-1:story.append(PageBreak())
    (TMP/'layout-measurements.json').write_text(json.dumps(measure,indent=2),encoding='utf-8')
    over=[x for x in measure if x['height']>BODY_H]
    if over:raise ValueError('Pages exceed layout budget: '+json.dumps(over))
    doc.build(story)
    reader=PdfReader(OUT)
    assert len(reader.pages)==len(pages),(len(reader.pages),len(pages))
    extracted=[p.extract_text() or '' for p in reader.pages]
    for number,p in enumerate(pages):
        if number and plain(p['title']) not in re.sub(r'\s+', ' ', extracted[number]):
            raise ValueError(f'Page title missing: {number+1}')
    joined='\n'.join(extracted)
    assert all(f'Q{i:03}' in joined for i in range(1,105))
    assert '\ufffd' not in joined
    report={'pdf':str(OUT),'pages':len(reader.pages),'core_questions':len(questions),
        'follow_up_prompts':text.count('**If pressed.**'),'words_extracted':len(joined.split()),
        'bytes':OUT.stat().st_size,'bookmarks':len(reader.outline),'layout_overflows':len(over)}
    (TMP/'build-report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
