"""Compiles (php -l, nothing is run) the newest stable version of each package on PHP 8.4, 8.5 and 8.6. python bin/lint.py N [workers]   out/lint/*.json"""
import sys,os,json,re,shutil,subprocess,time,zipfile
from concurrent.futures import ThreadPoolExecutor
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/'); PHPS=os.path.abspath(R+'/../php-upgrade/php').replace('\\','/'); VERS=['8.4.29','8.5.14','8.6.1']; LOW=0x4000
os.makedirs(R+'/out/lint',exist_ok=True); os.makedirs(R+'/cache/x',exist_ok=True)
TEST=re.compile(r'(^|/)(tests?|testing|fixtures?|stubs?|examples?|docs?|spec|benchmarks?|\.[^/]+)/',re.I)
def lint(v,folder,files):
    out=[]
    for i in range(0,len(files),80):
        r=subprocess.run([f'{PHPS}/{v}/php.exe','-n','-d','display_errors=1','-d','error_reporting=-1','-d','html_errors=0','-d','short_open_tag=0','-l']+files[i:i+80],capture_output=True,cwd=folder,creationflags=LOW)
        for m in re.finditer(r'^(?:PHP )?(Fatal error|Parse error|Warning|Deprecated|Notice):\s+(.*?) in (.*?) on line (\d+)\r?$',r.stdout.decode('utf-8','replace'),re.M):
            out.append([m[1],m[2],m[3].replace('\\','/').removeprefix('./'),int(m[4])])
    return [list(x) for x in sorted({tuple(x) for x in out})]
def one(p):
    f=R+'/out/lint/'+p['name'].replace('/','~')+'.json'
    if not p.get('stable') or os.path.exists(f): return
    key=str(p['rank']); z=f'{R}/cache/{key}.zip'; d=f'{R}/cache/x/{key}'; u=p['dist']; res=dict(name=p['name'],version=p['stable'])
    m=re.match(r'https://api\.github\.com/repos/([^/]+/[^/]+)/zipball/(\w+)',u); u=f'https://codeload.github.com/{m[1]}/legacy.zip/{m[2]}' if m else u
    try:
        if not u: raise RuntimeError('no download (metapackage)')
        if not u.endswith('.zip') and 'legacy.zip' not in u and 'zip' not in u: raise RuntimeError('not a zip: '+u)
        for i in range(3):
            r=subprocess.run(['curl','-sfL','--ssl-no-revoke','-m','180','-o',z,u]).returncode
            if r==0: break
            time.sleep(5)
        else: raise RuntimeError('download failed')
        names=[]
        with zipfile.ZipFile(z) as a:
            for n in a.namelist():
                if n.endswith('.php'): a.extract(n,d); names.append(n)
        top=os.path.commonprefix(names).split('/')[0] if names else ''; folder=f'{d}/{top}' if top else d
        rel=[n[len(top)+1:] for n in names]; main=[n for n in rel if not TEST.search(n)]; res['files']=len(main); res['test_files']=len(rel)-len(main)
        res['lint']={v[:3]:lint(v,folder,main) for v in VERS} if main else {}
    except Exception as e: res['error']=f'{type(e).__name__}: {e}'[:200]
    json.dump(res,open(f,'w',encoding='utf-8'),ensure_ascii=False)
    shutil.rmtree(d,ignore_errors=True)
    if os.path.exists(z): os.remove(z)
if __name__=='__main__':
    t=time.time(); f=json.load(open(R+'/out/facts.json',encoding='utf-8'))[:int(sys.argv[1])]
    with ThreadPoolExecutor(int(sys.argv[2]) if len(sys.argv)>2 else 5) as ex: list(ex.map(one,f))
    print('done',round(time.time()-t))
