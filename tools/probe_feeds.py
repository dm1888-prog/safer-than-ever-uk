import requests, sys, json, re
from concurrent.futures import ThreadPoolExecutor
UA={'User-Agent':'Mozilla/5.0 (SaferThanEverUK archive collector; +https://dm1888-prog.github.io/safer-than-ever-uk/)'}
C=[l.strip() for l in open(sys.argv[1]) if l.strip() and not l.startswith('#')]
def p(u):
    try:
        r=requests.get(u,headers=UA,timeout=20)
        b=r.text
        n=len(re.findall(r'<item[ >]|<entry[ >]',b))
        return (u,r.status_code,n,r.headers.get('content-type','')[:30], r.url if r.url!=u else '')
    except Exception as e:
        return (u,'ERR',0,str(e)[:60],'')
with ThreadPoolExecutor(12) as ex:
    for x in ex.map(p,C): print(*x, sep=' | ')
