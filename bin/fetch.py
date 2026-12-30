"""Package names and metadata from Packagist: the N most popular of the last weeks. python bin/fetch.py N   Metadata is kept in out/meta; delete it to refresh."""
import sys,os,json,subprocess,time
from concurrent.futures import ThreadPoolExecutor
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/'); N=int(sys.argv[1])
def get(u):
    for i in range(3):
        r=subprocess.run(['curl','-sfL','--compressed','--ssl-no-revoke','-m','60','-A','package-readiness-check (you@example.com)',u],capture_output=True)
        if r.returncode==0: return r.stdout
        if r.returncode==22: return None
        time.sleep(2)
lst=[]
for p in range(1,N//100+1):
    lst+=json.loads(get(f'https://packagist.org/explore/popular.json?per_page=100&page={p}'))['packages']
json.dump(lst,open(R+'/out/popular.json','w',encoding='utf-8'),ensure_ascii=False,indent=0); print(len(lst),lst[-1]['name'],lst[-1]['downloads'])
def one(p):
    f=R+'/out/meta/'+p['name'].replace('/','~')+'.json'
    if not os.path.exists(f):
        b=get(f"https://repo.packagist.org/p2/{p['name']}.json")
        if b: open(f,'wb').write(b)
        else: return p['name']
with ThreadPoolExecutor(6) as ex: print('missing',[x for x in ex.map(one,lst) if x])
