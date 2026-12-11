import openpyxl, json, re, sys
from pathlib import Path
S=Path(__file__).resolve().parent.parent/'_sources'
def rows(f,sh):
    return [list(r) for r in openpyxl.load_workbook(S/f,read_only=True,data_only=True)[sh].iter_rows(values_only=True)]
def header(rs, pat):
    for i,r in enumerate(rs):
        if sum(1 for c in r if c is not None and re.search(pat,str(c))) >= 5: return i
def num(v):
    try: return float(v)
    except: return None
def series(f,sh,label_rx,pat=r'(20\d\d|19\d\d)',col_label=None, nth=0):
    rs=rows(f,sh); h=header(rs,pat); H=rs[h]
    hits=[r for r in rs[h+1:] if any(c is not None and re.search(label_rx,str(c).strip(),re.I) for c in r[:3])]
    r=hits[nth]
    out=[]
    for j,c in enumerate(H):
        if c is None or not re.search(pat,str(c)): continue
        v=num(r[j]) if j<len(r) else None
        if v is not None: out.append({'period':re.sub(r'\s+',' ',str(c)).strip(),'value':v})
    return {'label':re.sub(r'\s+',' ',str(next(c for c in r[:3] if c is not None and re.search(label_rx,str(c).strip(),re.I)))),'points':out}
if len(sys.argv)>1:
    f,sh=sys.argv[1],sys.argv[2]
    for i,r in enumerate(rows(f,sh)[:int(sys.argv[3]) if len(sys.argv)>3 else 60]):
        print(i,[str(c)[:28] for c in r[:3] if c is not None], len([c for c in r if c is not None]))
