"""Asks the real Composer (dry run, no download, no scripts or plugins) whether packages install on PHP 8.6.1, and compares with out/facts.json. python bin/verify.py [sample size]"""
import json,os,random,re,subprocess,tempfile,sys
from concurrent.futures import ThreadPoolExecutor
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/'); F=json.load(open(R+'/out/facts.json',encoding='utf-8')); random.seed(86)
EXT=['amqp','apcu','bcmath','bz2','calendar','curl','dba','dom','exif','fileinfo','ftp','gd','gettext','gmp','grpc','igbinary','imagick','imap','intl','ldap','mbstring','memcached','mongodb','msgpack','mysqli','openssl','pcntl','pdo_mysql','pdo_pgsql','pdo_sqlite','pgsql','posix','protobuf','redis','shmop','simplexml','snmp','soap','sockets','sodium','sqlite3','swoole','sysvsem','tidy','xml','xmlreader','xmlwriter','xsl','zip']
def ask(x,v=None,php='8.6.1',block=False):
    d=tempfile.mkdtemp(prefix='cv-'); plat={'php':php,**{'ext-'+e:{'mongodb':'2.1.0','redis':'6.3.0','amqp':'2.1.2','imagick':'3.8.1','grpc':'1.70.0','protobuf':'4.30.0','swoole':'6.1.0','memcached':'3.3.0','igbinary':'3.2.16','msgpack':'3.0.0','apcu':'5.1.27'}.get(e,'8.6.1') for e in EXT}}
    json.dump({'repositories':[{'type':'composer','url':'https://asset-packagist.org','only':['bower-asset/*','npm-asset/*']}] if x['name'].startswith('yiisoft') else [],'require':{x['name']:v or x['stable']},'config':{'platform':plat,'allow-plugins':False,**({} if block else {'policy':{'advisories':{'block':False}},'audit':{'block-insecure':False}})}},open(d+'/composer.json','w'))
    r=subprocess.run(['C:/php/php.exe','C:/composer/composer.phar','update','--dry-run','--no-scripts','--no-plugins','--no-interaction','--no-audit','-d',d],capture_output=True,text=True,encoding='utf-8',errors='replace',creationflags=0x4000)
    os.remove(d+'/composer.json'); os.rmdir(d) if not os.listdir(d) else None
    return r.returncode==0,(r.stdout+r.stderr)
if __name__=='__main__':
    no=[x for x in F if x['for']['8.6'] is None or x['for']['8.6']['v']!=x['stable'] or x.get('stopped')]; rest=[x for x in F if x not in no]
    pick=no+random.sample(rest,int(sys.argv[1]) if len(sys.argv)>1 else 60); bad=0
    # newest release on 8.6 and, as a control, on 8.5; and what Composer picks on 8.6 when it is free to choose
    jobs=[(x,x['stable'],'8.6.1') for x in pick]+[(x,x['stable'],'8.5.14') for x in no]+[(x,'*','8.6.1') for x in no]+[(x,'*','8.6.1',True) for x in no]
    with ThreadPoolExecutor(6) as ex: res=list(ex.map(lambda j:ask(*j),jobs))
    out={}
    for (x,v,php,*bl),(ok,t) in zip(jobs,res):
        t=re.sub(r'\x1b\[[0-9;]*m','',t); m=re.search(r'Locking '+re.escape(x['name'])+r' \((.+?)\)',t); o=out.setdefault(x['name'],{'version':x['stable']})
        if v=='*': o['default' if bl else 'picks']=m[1] if m else None
        else: o[php[:3]]=ok
        if v!='*' and not ok: o['why_'+php[:3]]=[l.strip(' -') for l in t.splitlines() if 'your php version' in l][:2] or t.strip()[-300:]
    for x in pick:
        o=out[x['name']]
        if x in no: print(x['name'],x['stable'],'8.6:',o['8.6'],'8.5:',o['8.5'],'without security block:',o['picks'],'default:',o['default'],'| expected own rule:',(x['for']['8.6'] or {}).get('v'),'installable:',x.get('installable'))
        elif not o['8.6']: bad+=1; print('SAMPLE FAILS',x['name'],o['why_8.6'])
    json.dump(out,open(R+'/out/verify.json','w'),indent=1); print(len(no),'should fail,',len(pick)-len(no),'should install,',bad,'of those fail')
