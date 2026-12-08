"""Extrae materias, trimestre, créditos y prerrequisitos de los flujogramas PDF de la Unimet.
Uso: python3 extract.py <carpeta_pdfs> <salida.json>"""
import sys, re, json, glob, os, statistics
import pymupdf

CODE = re.compile(r'^(?:[A-Z]{3,6}\d{2,3}[A-Z]?|FGE|FPS|FPS[A-Za-z#]{2,4}|FGE\d{0,2})(?:-\d{1,2})?$')
ROMAN = {'I':1,'II':2,'III':3,'IV':4,'V':5,'VI':6,'VII':7,'VIII':8,'IX':9,'X':10,'XI':11,'XII':12,'XIII':13,'XIV':14}
NUM = re.compile(r'^\d{1,2}$')
STOP = ('LEYENDA','REQUISITOS','NUEVAS','CAMBIOS','PRELACIONES','INCORPORADAS','SUSTITUIDAS')

def clean(t): return t.strip('*().,;:')
def iscode(t): return bool(CODE.match(clean(t)))
def cx(w): return (w['x0']+w['x1'])/2
def cy(w): return (w['y0']+w['y1'])/2

def words_of(page):
    ws=[]
    for w in page.get_text('words'):
        x0,y0,x1,y1,t=w[:5]
        parts=[p for p in re.split(r'([+/])',t) if p]
        if len(parts)>1 and any(iscode(p) for p in parts):
            n=len(t); cur=x0
            for i,p in enumerate(parts):
                wd=(x1-x0)*len(p)/n
                ws.append(dict(x0=cur,x1=cur+wd,y0=y0,y1=y1,t=p,split=i>0)); cur+=wd
        else: ws.append(dict(x0=x0,x1=x1,y0=y0,y1=y1,t=t))
    return ws

def lines_of(ws,h):
    ws=sorted(ws,key=cy); out=[]
    for w in ws:
        if out and abs(cy(w)-cy(out[-1][-1]))<0.55*h: out[-1].append(w)
        else: out.append([w])
    return [sorted(l,key=lambda w:w['x0']) for l in out]

def header_line(ws,h,top):
    cand=[w for w in ws if w['y1']<=top+1 and (w['t'] in ROMAN or (NUM.match(w['t']) and 1<=int(w['t'])<=14))]
    best=[]
    for l in lines_of(cand,h):
        vals=[ROMAN.get(w['t']) or int(w['t']) for w in l]
        if len(l)>=5 and vals==sorted(vals) and len(set(vals))==len(vals) and len(l)>len(best): best=l
    return best

def parse_page(page):
    ws=words_of(page)
    codes=[w for w in ws if iscode(w['t'])]
    if len(codes)<6: return []
    h=statistics.median([c['y1']-c['y0'] for c in codes])
    def table_like(c):
        right=sorted([w for w in ws if abs(cy(w)-cy(c))<0.5*h and 0<=w['x0']-c['x1']<60],key=lambda w:w['x0'])
        return bool(right) and not iscode(right[0]['t']) and re.search(r'[a-záéíóúñ]',right[0]['t']) and re.match(r'^[A-Za-zÁÉÍÓÚáéíóúñÑ]{3,}',right[0]['t']) and not right[0]['t'].lower().startswith(('cr','créd','cred'))
    codes=[c for c in codes if not table_like(c)]
    if not codes: return []
    top=min(c['y0'] for c in codes)
    hl=header_line(ws,h,top)
    if hl:
        centers=[cx(w) for w in hl]; pers=[ROMAN.get(w['t']) or int(w['t']) for w in hl]
    else:
        xs=sorted(c['x0'] for c in codes); cl=[]
        for x in xs:
            if cl and x-cl[-1][-1]<h*3: cl[-1].append(x)
            else: cl.append([x])
        cl=[c for c in cl if len(c)>=3]
        centers=[statistics.median(c) for c in cl]; pers=list(range(1,len(centers)+1))
    if not centers: return []
    gap=statistics.median([b-a for a,b in zip(centers,centers[1:])]) if len(centers)>1 else page.rect.width/8
    if hl: bounds=[(c-gap/2,c+gap/2) for c in centers]
    else: bounds=[(c-gap*0.12,c+gap*0.88) for c in centers]
    def col(w):
        x=cx(w)
        for i,(a,b) in enumerate(bounds):
            if a<=x<b: return i
        return None
    bycol={}
    for w in ws:
        i=col(w)
        if i is not None: bycol.setdefault(i,[]).append(w)
    marks=sorted(w['y0'] for w in ws if clean(w['t']).upper() in STOP)
    codeset={id(c) for c in codes}
    out=[]
    for i,cws in bycol.items():
        ccodes=sorted([w for w in cws if id(w) in codeset],key=lambda w:w['y0'])
        courses=[c for c in ccodes if not c.get('split') and not any(o is not c and 0.6*h<o['y0']-c['y0']<2.4*h for o in ccodes)]
        lines=lines_of(cws,h)
        for c in courses:
            li=next(k for k,l in enumerate(lines) if any(w is c for w in l))
            pre=[]
            for l in lines[max(0,li-2):li]:
                if 0.5*h < c['y0']-cy(l[0]) < 2.3*h: pre+=l
            if pre and all(NUM.match(w['t']) for w in pre): pre=[]
            ptxt=' '.join(w['t'] for w in pre)
            preq=[clean(w['t']) for w in pre if iscode(w['t'])]
            nm=[]; uc=None
            for l in lines[li+1:li+7]:
                if cy(l[0])-c['y0']>7*h: break
                toks=[w['t'] for w in l]
                if all(NUM.match(t) for t in toks):
                    row=[w for w in cws if NUM.match(w['t']) and abs(cy(w)-cy(l[0]))<0.9*h]
                    uc=int(max(row,key=lambda w:w['x0'])['t']); break
                if any(iscode(t) for t in toks): break
                if not nm and re.search(r'cr[eé]d',' '.join(toks),re.I): break
                nm+=[t for t in toks if t!='*']
            crm=re.search(r'(\d{2,3})\s*(?:cr|CR|Cr|cré|CRÉ|UC)',ptxt)
            nombre=re.sub(r'\s+',' ',' '.join(nm)).strip()
            per=pers[i]
            above=[y for y in marks if y<c['y0'] and sum(1 for o in codes if o['y0']>y)<0.25*len(codes)]
            if above:
                if re.search(r'servicio|trabajo de grado|defensa|pasant',nombre,re.I): per=99
                else: continue
            out.append(dict(codigo=clean(c['t']),nombre=nombre,periodo=per,creditos=uc,prereqs=preq,
                            nota=ptxt if (crm or re.search(r'\b[oó]\b',ptxt)) else '',
                            minCreditos=int(crm.group(1)) if crm else None,_y=c['y0'],_x=c['x0']))
    return out

def parse(path):
    doc=pymupdf.open(path); allc=[]
    for page in doc:
        allc+=parse_page(page)
    out=[]; seen=set(); n={}
    for c in sorted(allc,key=lambda c:(c['periodo'],c['_y'])):
        if re.match(r'^(FGE|FPS)(?!\w*\d{2})',c['codigo']):
            base=re.sub(r'-\d+$','',c['codigo']); base=re.sub(r'[a-z#]+$','',base) or base
            n[base]=n.get(base,0)+1
            if not c['nombre'] or re.fullmatch(r'[IVX0-9 ]+',c['nombre']):
                c['nombre']=('Electiva' if base.startswith('FGE') else 'Seminario profesional')+(' '+c['nombre'] if c['nombre'] else '')
            c['codigo']=f"{base}-{n[base]}"
        if c['periodo']!=99 and not c['nombre']: continue
        if c['periodo']!=99 and c['creditos'] is None: c['creditos']=3; c['verificar']=True
        if c['codigo'] in seen: continue
        seen.add(c['codigo']); out.append(c)
    return out

if __name__=='__main__':
    res={}
    for f in sorted(glob.glob(sys.argv[1]+'/*.bin')):
        k=os.path.basename(f)[:-4]; cs=parse(f); res[k]=cs
        pers=sorted(set(c['periodo'] for c in cs))
        print(f"{k[:58]:58} materias={len(cs):3} periodos={pers[:1]}..{pers[-1:]} UC={sum(c['creditos'] or 0 for c in cs)}")
    json.dump(res,open(sys.argv[2],'w'),ensure_ascii=False,indent=1)
