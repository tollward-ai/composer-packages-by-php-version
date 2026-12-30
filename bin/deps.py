"""Metadata of everything the popular packages require (all newest releases), so that bin/analyze.php can tell what blocks an installation. Also known security holes."""
import json,os,subprocess,glob,time,urllib.parse
from concurrent.futures import ThreadPoolExecutor
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/'); UA='package-readiness-check (you@example.com)'
def get(u,data=None):
    for i in range(3):
        r=subprocess.run(['curl','-sfL','--compressed','--ssl-no-revoke','-m','60','-A',UA,u]+(['--data-binary','@-'] if data else []),input=data,capture_output=True)
        if r.returncode==0: return r.stdout
        if r.returncode==22: return None
        time.sleep(2)
f=lambda n:R+'/out/meta/'+n.replace('/','~')+'.json'
seen=set(); todo={p['name'] for p in json.load(open(R+'/out/popular.json',encoding='utf-8'))}; gone=set()
while todo:
    new=[n for n in todo if not os.path.exists(f(n))]
    def one(n):
        b=get(f'https://repo.packagist.org/p2/{n}.json')
        if b: open(f(n),'wb').write(b)
        else: gone.add(n)
    with ThreadPoolExecutor(6) as ex: list(ex.map(one,new))
    seen|=todo; nxt=set()
    for n in todo-gone:
        vs=json.load(open(f(n),encoding='utf-8'))['packages'][n]; cur={}
        for i,v in enumerate(vs):          # minified: a version lists only what changed
            cur={**cur,**{k:x for k,x in v.items()}}
            if i<3 and isinstance(cur.get('require'),dict): nxt|={k for k in cur['require'] if '/' in k and k not in ('__unset',)}
    todo=nxt-seen; print('level done, new:',len(todo),flush=True)
json.dump(sorted(gone),open(R+'/out/virtual.json','w'))
names=[p['name'] for p in json.load(open(R+'/out/popular.json',encoding='utf-8'))]; adv={}
for i in range(0,len(names),100):
    b=get('https://packagist.org/api/security-advisories/','&'.join('packages[]='+urllib.parse.quote(n) for n in names[i:i+100]).encode()); adv.update({k:v for k,v in (json.loads(b)['advisories'] or {}).items() if v} if b else {})
json.dump(adv,open(R+'/out/advisories.json','w',encoding='utf-8'),ensure_ascii=False); print(len(gone),'not on Packagist (virtual)',len(adv),'packages with advisories',sum(map(len,adv.values())))
