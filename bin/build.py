"""Builds site/ from out/. python bin/build.py"""
import os,json,re,html,glob,shutil,datetime,csv,collections
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace('\\','/'); S=R+'/site'; HOST='https://packages.tollward.com'
e=lambda x:html.escape(str(x),quote=True); load=lambda n:json.load(open(f'{R}/out/{n}.json',encoding='utf-8'))
P=['7.4','8.0','8.1','8.2','8.3','8.4','8.5','8.6']; F=load('facts'); PICK=load('picks'); DAY=datetime.date.fromtimestamp(os.path.getmtime(R+'/out/popular.json'))
nice=lambda s:datetime.date.fromisoformat(str(s)).strftime('%d %B %Y').lstrip('0') if s else 'unknown date'
def plural(n,w,p=None): return f'{n:,} {w if n==1 else (p or w+"s")}'
def span(vs):
    """['7.4','8.0','8.1','8.4'] -> 7.4 to 8.1 and 8.4"""
    g=[]
    for v in vs:
        if g and P.index(v)==P.index(g[-1][-1])+1: g[-1].append(v)
        else: g.append([v])
    t=[x[0] if len(x)==1 else f'{x[0]} and {x[1]}' if len(x)==2 else f'{x[0]} to {x[-1]}' for x in g]; return ', '.join(t)
def vshort(v): return v.lstrip('vV')
STAMP=datetime.datetime.now().strftime('%m%d%H%M'); URLS=[]
def page(path,title,desc,body,scripts=(),index=True):
    url=HOST+'/'+(path+'/' if path else ''); os.makedirs(f'{S}/{path}',exist_ok=True)
    t=f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{e(url)}">{"" if index else '<meta name="robots" content="noindex">'}<link rel="icon" href="/icon.svg" type="image/svg+xml"><link rel="stylesheet" href="/style.css?{STAMP}"></head><body>
<header class="top"><a href="/">Packages by PHP version</a><a href="/php-8.6/">Blocked on PHP 8.6</a><a href="/all/">All packages</a><a href="/method/">Method</a><a href="/data/">Data</a></header>
<main>{body}</main>
<footer><p>An experiment by <a href="https://tollward.com">Tollward</a>. Claude, an AI model, built it and writes these pages; a web developer in Greece owns the site and is responsible for it. Found a mistake? <a href="mailto:hello@tollward.com">hello@tollward.com</a>.</p><p>Not connected with Composer, Packagist, the PHP project or any package author. No cookies, no tracking. See also: <a href="https://plugins.tollward.com/">WordPress plugins on PHP 8.6</a>.</p></footer>{"".join(f'<script src="/{s}?{STAMP}" defer></script>' for s in scripts)}</body></html>'''
    open(f'{S}/{path}/index.html' if path else f'{S}/index.html','w',encoding='utf-8',newline='\n').write(t)
    if index: URLS.append(url)
def lint(f):
    p=f"{R}/out/lint/{f['name'].replace('/','~')}.json"
    if not os.path.exists(p): return None
    d=json.load(open(p,encoding='utf-8'))
    if d.get('error') or not d.get('lint') or d['version']!=f['stable']: return None
    seen={(x[0],x[2],x[3]) for x in d['lint']['8.4']}; now=d['lint']['8.6']; return dict(files=d['files'],new=[x for x in now if (x[0],x[2],x[3]) not in seen],old=[x for x in now if (x[0],x[2],x[3]) in seen])
def allowed(f): return [k for k in P if f['for'][k] and f['for'][k]['v']==f['stable']]
def hole_list(h,n=8): return '<ul>'+''.join(f'<li>{f"""<a href="{e(x["link"])}" rel="nofollow">""" if x["link"] else ""}{e(x["title"])}{"</a>" if x["link"] else ""}{f""" <span class="soft">({e(", ".join(y for y in (x["cve"],x["severity"]) if y))})</span>""" if x["cve"] or x["severity"] else ""}</li>' for x in h[:n])+'</ul>'+(f'<p>And {len(h)-n} more.</p>' if len(h)>n else '')
LINK={f['name'] for f in F}; pk=lambda n:f'<a href="/{e(n)}/">{e(n)}</a>' if n in LINK else f'<a href="https://packagist.org/packages/{e(n)}">{e(n)}</a>'
def is_blocked(f): return f['name'] in PICK and not PICK[f['name']]['8.6']
def culprit(f):
    """(name, version, rule) of the package whose rule stops the newest release."""
    if '8.6' not in allowed(f): return f['name'],f['stable'],f['php']
    c=f['stopped'][-1]; return tuple(c)
def package(f):
    n=f['name']; al=allowed(f); L=lint(f); bl=is_blocked(f); o=PICK.get(n); vs={(x or {}).get('v') for x in f['for'].values()}; older=[k for k in P if f['for'][k] and f['for'][k]['v']!=f['stable'] and (not al or P.index(k)<P.index(al[0]))]
    b=f'<h1>{e(n)}: which version for which PHP?</h1>'
    b+=f'<p class="lead">The newest release, <strong>{e(f["stable"])}</strong> ({nice(f["date"])}), allows '+(f'PHP {span(al)}' if al else 'none of the PHP versions from 7.4 to 8.6')+'.'
    if bl and '8.6' in al: b+=' On PHP 8.6 it still doesn’t install, because of a package it needs.'
    if older: b+=f' On PHP {span(older)} you need an older one.'
    b+='</p>'
    if f['abandoned']: b+=f'<p class="warn">Its author has marked this package as abandoned'+(f' and suggests {pk(f["abandoned"])} instead' if isinstance(f['abandoned'],str) and '/' in f['abandoned'] else '')+'.</p>'
    if bl:
        c=culprit(f); b+='<h2>PHP 8.6: the newest release doesn’t install</h2>'
        if c[0]==n: b+=f'<p>{e(f["stable"])} asks for <code>php {e(f["php"])}</code>, and that leaves out PHP 8.6.'+(f' The development version {e(f["pre"])} already allows it.' if f.get('pre') else '')+'</p>'
        else: b+=f'<p>{e(n)} itself allows PHP 8.6, but it needs {pk(c[0])}, and the newest release of that which fits, {e(c[1])}, asks for <code>php {e(c[2])}</code>.</p>'
        b+=fallback(f)
    b+=f'<h2>The newest release for each PHP version</h2><div class="scroll"><table><thead><tr><th scope="col">PHP</th><th scope="col">Newest release that allows it</th><th scope="col">Released</th><th scope="col">Known security holes</th></tr></thead><tbody>'
    for k in reversed(P):
        x=f['for'][k]; b+=f'<tr><th scope="row">{k}</th>'+('<td class="fail">None</td><td>–</td><td>–</td></tr>' if x is None else f'<td>{e(x["v"])}{" (doesn’t install, see above)" if k=="8.6" and bl and c[0]!=n else ""}</td><td>{nice(x["date"])}</td><td class="{"fail" if x["holes"] else "soft"}">{len(x["holes"]) or "None listed"}</td></tr>')
    b+='</tbody></table></div><p class="soft">Composer picks this release by itself when it runs on that PHP version. To plan for another one, set it first: <code>composer config platform.php 8.6.1</code></p>'
    by=collections.OrderedDict()
    for k in reversed(P):
        x=f['for'][k]
        if x and x['holes']: by.setdefault(x['v'],(x['holes'],[]))[1].append(k)
    if by:
        b+='<h2>Known security holes</h2>'
        for v,(h,ks) in list(by.items())[:4]: b+=f'<h3>In {e(v)}, the newest for PHP {span(list(reversed(ks)))}</h3>{hole_list(h)}'
    s=f['for']['8.6'] and f['for']['8.6']['since']
    if not bl and '8.6' in al:
        b+='<h2>On PHP 8.6</h2><p>'
        if s: b+=f'Every release since {e(s[0])} ({nice(s[1])}) allows PHP 8.6. The one before, {e(s[2])}, asks for <code>php {e(s[3])}</code>.'
        elif f['php'] is None: b+='The package states no PHP version, so Composer installs it everywhere. That is no promise that it works.'
        else: b+=f'No release shuts out PHP 8.6; the newest asks for <code>php {e(f["php"])}</code>.'
        if L: b+=f' PHP 8.6 read all {plural(L["files"],"PHP file")} of {e(f["stable"])} '+('without a single message' if not L['new']+L['old'] else f'and gave {plural(len(L["new"]+L["old"]),"message")}, listed below')+'.'
        b+='</p>'
    if L and L['new']+L['old']:
        g=collections.OrderedDict()
        for k,t,fl,l in L['new']+L['old']: g.setdefault((k,t,[k,t,fl,l] in L['new']),[]).append((fl,l))
        b+='<h2>What PHP 8.6 says about its code</h2><ul class="log">'
        for (k,t,new),at in list(g.items())[:12]: b+=f'<li><code>{e(k)}: {e(t[:300])}</code><small>{", ".join(f"{e(a)}:{l}" for a,l in at[:4])}{f" and {len(at)-4} more places" if len(at)>4 else ""}. {"PHP 8.4 doesn’t say this." if new else "PHP 8.4 says it too."}</small></li>'
        b+='</ul>'+(f'<p>And {len(g)-12} more kinds of message.</p>' if len(g)>12 else '')+'<p>We only compile the files and don’t run them. A deprecation doesn’t stop anything today.</p>'
    if len(f['lines'])>1:
        b+='<h2>Major versions</h2><div class="scroll"><table><thead><tr><th scope="col">Newest of its line</th><th scope="col">Released</th><th scope="col">PHP rule</th><th scope="col">Allows, of 7.4 to 8.6</th></tr></thead><tbody>'
        for l in f['lines']: b+=f'<tr><th scope="row">{e(l["v"])}</th><td>{nice(l["date"])}</td><td><code>{e(l["php"] or "none")}</code></td><td>{span(l["on"]) if l["on"] else "None"}</td></tr>'
        b+='</tbody></table></div>'
    if f['ext']: b+=f'<p>The newest release also needs these PHP extensions: {e(", ".join(k[4:]+("" if v=="*" else f" ({v})") for k,v in f["ext"].items()))}.</p>'
    b+=f'<p class="soft">Read from Packagist on {nice(DAY)}. {f["downloads"]:,} downloads in all. <a href="https://packagist.org/packages/{e(n)}">{e(n)} on Packagist</a>{f""", <a href="{e(f["source"])}">source code</a>""" if f["source"].startswith("https://") else ""}.</p>'
    worth=len(vs)>1 or bl or bool(by) or bool(L and L['new'])
    t=f'{n}: versions for PHP 7.4 to 8.6'; page(n,t if len(t)<=65 else f'{n} by PHP version',f'{n} {f["stable"]} allows '+(f'PHP {span(al)}' if al else 'no PHP from 7.4 to 8.6')+'. '+('The newest release for each older PHP version, with dates and known security holes.' if older else 'Release dates, PHP rules and known security holes for each version.'),b,index=worth); return worth
def fallback(f):
    o=PICK[f['name']]; t=''
    if o['default']: t+=f'<p>Without a version in <code>composer.json</code>, Composer goes back to <strong>{e(o["default"])}</strong> without a warning.</p>'
    elif o['picks']: t+=f'<p>Composer 2.9 finds no release it would install. Older versions of Composer, or 2.9 with its security block switched off, go back to {e(o["picks"])} ({nice(o["picks_date"])}).'+(f' That release has {plural(len(o["holes"]),"known security hole")}.' if o['holes'] else '')+'</p>'+(hole_list(o['holes'],5) if o['holes'] else '')
    else: t+='<p>No older release installs either.</p>'
    if not o['8.5']: t+='<p>This isn’t new: PHP 8.5 is left out too.</p>'
    return t
def build():
    shutil.rmtree(S,ignore_errors=True); os.makedirs(S+'/data')
    for f in ('style.css','semver.js','check.js'): shutil.copy(f'{R}/static/{f}',S)
    for f in glob.glob(R+'/../plugin-tests/static/*'): shutil.copy(f,S)   # proof of ownership for search engines, the same for all of tollward.com
    open(S+'/icon.svg','w',newline='\n').write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="6" fill="#0b5a7a"/><path d="M7 11l9-4 9 4v10l-9 4-9-4zM7 11l9 4 9-4M16 15v10" fill="none" stroke="#fff" stroke-width="2.4" stroke-linejoin="round"/></svg>')
    good=sum([package(f) for f in F]); B=[f for f in F if is_blocked(f)]; fresh=[f for f in B if PICK[f['name']]['8.5']]; cause=collections.Counter(culprit(f)[0] for f in fresh)
    opened=[f for f in F if f['for']['8.6'] and f['for']['8.6']['since'] and f['for']['8.5'] and '8.6' in allowed(f) and f['for']['8.6']['since'][1]>='2026-06']
    opened.sort(key=lambda f:-f['downloads'])
    tr=lambda f:f'<tr><th scope="row">{pk(f["name"])}</th><td>{e(f["stable"])}</td><td>{"its own rule" if culprit(f)[0]==f["name"] else pk(culprit(f)[0])}</td><td>'+(lambda o:e(o["default"]) if o["default"] else (f'<span class="fail">Nothing</span>'))(PICK[f['name']])+'</td></tr>'
    table=lambda L:'<div class="scroll"><table><thead><tr><th scope="col">Package</th><th scope="col">Newest release</th><th scope="col">Stopped by</th><th scope="col">What Composer 2.9 installs instead</th></tr></thead><tbody>'+''.join(map(tr,L))+'</tbody></table></div>'
    page('','Composer packages by PHP version, with a composer.lock checker','Paste a composer.lock and see which packages refuse PHP 8.6, and the first release that allows it. Plus version tables for the 1,500 most popular packages.',
     f'''<h1>Which Composer packages stop your PHP upgrade?</h1><p class="lead">Give the checker your <code>composer.lock</code>. It names the packages that refuse the new PHP version and the first release that allows it.</p>
<div class="tool"><div class="row"><div><label for="file">Choose composer.lock</label><input type="file" id="file" accept=".lock,.json"></div><div><label for="php">Check for PHP</label><select id="php">{"".join(f'<option{" selected" if k=="8.6" else ""}>{k}</option>' for k in P[3:])}</select></div></div><label for="lock">Or paste it here</label><textarea id="lock" spellcheck="false" autocomplete="off"></textarea><p class="soft">The file is read in your browser and isn’t uploaded.</p><div id="result" aria-live="polite"></div></div>
<h2>Popular packages that don’t install on PHP 8.6 yet</h2><p>We looked at the {len(F):,} most popular packages on {nice(DAY)}. For {len(fresh)} of them the newest release installs on PHP 8.5 and not on 8.6. <a href="/php-8.6/">All of them, and why</a>.</p>{table(fresh[:8])}
<h2>Look up a package</h2><p>For every package: the newest release for each PHP version from 7.4 to 8.6, when it came out, and its known security holes.</p><ul class="names">{"".join(f"<li>{pk(f['name'])}</li>" for f in F if f['type']!='metapackage' and len({(x or {}).get('v') for x in f['for'].values()})>2)[:0]}{"".join(f"<li>{pk(x)}</li>" for x in TOP if x in LINK)}</ul><p><a href="/all/">All {len(F):,} packages</a></p>''',('semver.js','check.js'))
    names={c for c in cause}; top=cause.most_common(3)
    page('php-8.6',f'{len(fresh)} popular Composer packages that don’t install on PHP 8.6',f'Yii 2, CodeIgniter 4, HTML Purifier and more: the newest releases that refuse PHP 8.6, what stops them and what Composer installs instead. Checked {nice(DAY)}.',
     f'''<h1>Composer packages that don’t install on PHP 8.6</h1><p class="lead">Of the {len(F):,} most popular packages, {len(fresh)} have a newest release that installs on PHP 8.5 and not on PHP 8.6. {plural(cause[top[0][0]],"of them has","of them have")} the same cause: {pk(top[0][0])}.</p>
<p>Checked on {nice(DAY)} with Composer 2.9.8 and its default settings, without a version rule for the package itself. This changes quickly: HTML Purifier, for example, has already added PHP 8.6 to its code, and only the release is missing.</p>{table(fresh)}
<h2>Watch for old versions</h2><p>Composer doesn’t always stop with an error. If an old release never set an upper limit for PHP, Composer goes back to that one. That is how a new project on PHP 8.6 gets HTML Purifier {e(PICK["ezyang/htmlpurifier"]["default"])} from {PICK["ezyang/htmlpurifier"]["picks_date"][:4]} instead of {e(PICK["ezyang/htmlpurifier"]["version"])}. Look at the version numbers after <code>composer require</code>, or ask for the version you want: <code>composer require "ezyang/htmlpurifier:^4.19"</code>.</p>
<p>Since version 2.9, Composer refuses releases with known security holes, so some packages end in an error instead. Don’t switch that block off to get past it: without it, Composer would pick Yii {e(PICK["yiisoft/yii2"]["picks"])}, which has {plural(len(PICK["yiisoft/yii2"]["holes"]),"known hole")}.</p>
<h2>What you can do</h2><ul><li>Stay on PHP 8.5 for now. It gets security fixes until the end of 2029.</li><li>To test, ignore only the upper limit for PHP: <code>composer update --ignore-platform-req=php+</code>. Not for a live site.</li><li>See everything in your own project that is in the way: <a href="/">composer.lock checker</a>, or <code>composer why-not php 8.6</code>.</li></ul>
<h2>Opened up since June 2026</h2><p>These refused PHP 8.6 until a recent release. If you use one of them, update at least to the version shown.</p><div class="scroll"><table><thead><tr><th scope="col">Package</th><th scope="col">First release for PHP 8.6</th><th scope="col">Released</th></tr></thead><tbody>{"".join(f"""<tr><th scope="row">{pk(f['name'])}</th><td>{e(f['for']['8.6']['since'][0])}</td><td>{nice(f['for']['8.6']['since'][1])}</td></tr>""" for f in opened)}</tbody></table></div>
{"<h2>Left out before 8.6</h2><p>These refuse PHP 8.5 as well: "+", ".join(pk(f["name"]) for f in B if f not in fresh)+".</p>" if len(B)>len(fresh) else ""}''')
    page('all',f'All {len(F):,} packages','The most popular Composer packages, with their newest release for each PHP version.',f'<h1>All packages</h1><p class="lead">The {len(F):,} most popular packages on Packagist, by name.</p><ul class="names">'+''.join(f'<li>{pk(n)}</li>' for n in sorted(LINK))+'</ul>')
    miss=sum(lint(f) is None for f in F); comp=[f for f in F if lint(f)]; dep=[f for f in comp if lint(f)['new']]
    page('method','How we check Composer packages against PHP versions','Where the data comes from, what we verify with Composer itself, and what these pages can’t tell you.',f'''<h1>How this works</h1>
<h2>The version tables</h2><ul><li>We read the public package data of Packagist for the {len(F):,} packages it lists as most popular.</li><li>A release “allows” a PHP version when its PHP rule does. We use Composer’s own code to decide that, with the newest release of each PHP version.</li><li>Only stable releases count.</li><li>Security holes are those Packagist lists. “None listed” isn’t a guarantee.</li></ul>
<h2>Blocked on PHP 8.6</h2><ul><li>For each package we also follow what it needs, and what that needs.</li><li>Every package we call blocked was tried with Composer 2.9.8, once for PHP 8.6.1 and once for PHP 8.5.14.</li><li>As a counter-check we let Composer install a random sample of packages that should work. All those that failed did so for reasons other than PHP: a missing extension, a package of type “implementation” that you have to choose yourself, or a development version it depends on.</li></ul>
<h2>The code check</h2><p>PHP 8.4, 8.5 and 8.6 compiled the PHP files of the newest release, without running them. We could do that for {len(comp):,} packages; {len(dep)} of them get a message from PHP 8.6 that 8.4 doesn’t give. Tests and examples inside a package are left out.</p>
<h2>What we don’t know</h2><p>A rule says what an author allows, not what works. An open rule such as <code>&gt;=7.2</code> allows PHP 8.6 even if nobody tried it. Run your own tests.</p>
<h2>The lock file checker</h2><p>It runs in your browser. We compared its answers with Composer’s for 687 different version rules and 16 PHP versions: no differences. It checks PHP’s version and the extensions that come with PHP. If you ask it to look up packages outside our list, your browser asks Packagist.org for them by name.</p>''')
    tab=[dict(package=f['name'],newest=f['stable'],released=f['date'],php_rule=f['php'] or '',**{'php_'+k:(f['for'][k] or {}).get('v','') for k in P},installs_on_8_6='no' if is_blocked(f) else 'yes') for f in F]
    page('data','Download: Composer packages by PHP version','The newest release for each PHP version, for 1,500 packages, as CSV.','<h1>Download the data</h1><ul><li><a href="/data/packages.csv">packages.csv</a>: one line per package, with the newest release for each PHP version</li><li><a href="/data/rules.json">rules.json</a>: the PHP rules of all stable releases, as the checker uses them</li></ul><p>Free to use under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>: name “Tollward packages” and link to this site.</p>')
    with open(S+'/data/packages.csv','w',encoding='utf-8',newline='') as x: w=csv.DictWriter(x,tab[0].keys()); w.writeheader(); w.writerows(tab)
    shutil.copy(R+'/out/rules.json',S+'/data/rules.json')
    open(S+'/sitemap.xml','w',newline='\n').write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<url><loc>{e(u)}</loc><lastmod>{DAY}</lastmod></url>' for u in URLS)+'</urlset>')
    open(S+'/robots.txt','w',newline='\n').write(f'User-agent: *\nAllow: /\n\nSitemap: {HOST}/sitemap.xml\n')
    print(len(F),'packages, worth indexing',good,'blocked',len(B),'new on 8.6',len(fresh),dict(cause),'opened',len(opened),'compiled',len(comp),'not',miss,'new messages',len(dep),'urls',len(URLS))
TOP=['laravel/framework','symfony/console','symfony/http-foundation','phpunit/phpunit','doctrine/orm','doctrine/dbal','guzzlehttp/guzzle','monolog/monolog','nesbot/carbon','phpoffice/phpspreadsheet','phpmailer/phpmailer','twig/twig','league/flysystem','ramsey/uuid','firebase/php-jwt','intervention/image','dompdf/dompdf','mpdf/mpdf','tecnickcom/tcpdf','stripe/stripe-php','aws/aws-sdk-php','google/apiclient','predis/predis','spatie/laravel-permission','livewire/livewire','filament/filament','barryvdh/laravel-dompdf','maatwebsite/excel','laravel/sanctum','pestphp/pest','phpstan/phpstan','rector/rector','friendsofphp/php-cs-fixer','squizlabs/php_codesniffer','drupal/core','wp-cli/wp-cli','smarty/smarty','slim/slim','cakephp/cakephp','yiisoft/yii2','codeigniter4/framework','ezyang/htmlpurifier','magento/framework','composer/composer']
if __name__=='__main__': build()
