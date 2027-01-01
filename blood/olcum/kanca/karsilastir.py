"""İki kancaya aynı olayı verir: çıktı, yazılan dosyalar ve sunucuya giden istek aynı mı?"""
import concurrent.futures as cf, datetime as dt, json, os, random, re, shutil, subprocess, sys, time, pathlib, collections
D=pathlib.Path(__file__).resolve().parent; BL=sys.argv[1]; U=f'http://127.0.0.1:{sys.argv[2]}'; T=D/'ev'; shutil.rmtree(T,ignore_errors=True)
(D/'istekler.jsonl').unlink(missing_ok=True); SID='00000000-1111-2222-3333-444444444444'; r=random.Random(11)
def an(sn): return (dt.datetime.now(dt.timezone.utc)-dt.timedelta(seconds=sn)).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3]+'Z'
def cevap(t,sn,**k):
    return {'type':'assistant','isSidechain':False,'timestamp':an(sn),'message':{'role':'assistant','model':'m','usage':{'input_tokens':5,'cache_read_input_tokens':t-5,'cache_creation_input_tokens':0,'output_tokens':9}},**k}
def kayit(*s): return b'\n'.join(x if isinstance(x,bytes) else json.dumps(x,ensure_ascii=r.random()<.5).encode() for x in s)+b'\n'
V=[]
def v(ad,prompt='merhaba dünya',olay=None,ham=None,ayar=None,rest=None,boy=None,kay=None,env=None,sid=SID): V.append(dict(ad=ad,prompt=prompt,olay=olay or {},ham=ham,ayar=ayar,rest=rest,boy=boy,kay=kay,env=env or {},sid=sid))
SR='<system-reminder>\nbir\niki\n</system-reminder>'
for i,p in enumerate(['merhaba','','   \n\t ','ğüşiöçİı 😀 é','"tırnak" \\ ters \\n \\" ','@/etc/passwd','-o x','satır\nsatır\r\nsatır\ttab','\x00\x01\x7f\x1f sıfır','{[a-z]} #1 %{http_code} $HOME `ls`','a'*300000,'ş'*70000,SR,SR+' asıl soru',f'{SR}\n{SR} x {SR}','<system-reminder> kapanmamış soru','<openbot_memory>x</openbot_memory>soru','<openbot_>x</openbot_>soru','<openbot_a><openbot_b>x</openbot_a>y</openbot_b>z','<system-reminder>a</openbot_x>b</system-reminder>c','önce --- collaborator message --- sonra','a --- collaborator message --- b --- collaborator message ---  c ','--- collaborator message ---','<task-notification>bitti</task-notification>',' \n <ci-monitor-event> x','<a-event>','<-event>','<event>','<x-notification ','<Task-notification>x',SR+'<side-sessions-event>x',SR+' yazı <task-notification>','<a-eventx>','< system-reminder>x</system-reminder>','\u2003\x85 boşluklu \u00a0\u2028','\ufeffbom']): v(f'mesaj{i}',p)
for q in ['kod500','kod401','kod404','kod503','kod204','bozuk','anahtarsiz','bos','yok','kop','duzutf','uzun5','uzun150','uzun175','uzun400','yavas']: v('sunucu-'+q,q+' soru'); v('sunucu-kalanla-'+q,q+' soru',rest='[Core · core.md]\n'+'satır ş\n'*900)
for i,h in enumerate([b'',b'x',b'[]',b'"a"',b'null',b'{',b'\xff{}',b'{}',b'{"hook_event_name":"UserPromptSubmit"}',b'{"hook_event_name":"UserPromptSubmit","session_id":"a","prompt":"merhaba"}',b'{"hook_event_name":"UserPromptSubmit","session_id":"abc","prompt":"yar\\ud83d m"}',b'{"hook_event_name":"UserPromptSubmit","session_id":"abc","prompt":"\\ud83d\\ude00 \\u0131"}']): v(f'ham{i}',ham=h)
for a in [{'token':'','url':U},{'token':'t'},{'url':U},{'url':U+'///','token':'t'},{'url':U,'token':'t','session_note':'off'},{'url':U,'token':'t','timezone':'America/New_York'},{'url':U,'token':'t','timezone':'Asia/Kolkata'},{'url':U,'token':'t','timezone':'Yok/Boyle'},{'url':U,'token':'t','timezone':'UTC'},{'url':'http://127.0.0.1:9','token':'t'},{'url':'http://yok.invalid','token':'t'},{'url':U,'token_file':'~/anahtar'},{'url':U,'token_file':'~/anahtar2'},{'url':U,'token_file':'~/olmayan'},{'url':U,'token':'a\nX-Kotu: 1'},{'url':U,'token':'bo"ş\\luk'.replace('ş','s')}]: v('ayar-'+json.dumps({k:x for k,x in a.items() if x!=U}),ayar=a,kay=kayit(cevap(400000,5000)))
v('ayar-yok',ayar='yok'); v('ayar-bozuk',ayar='bozuk'); v('ayar-yok-uygulama','<a-event>',ayar='yok'); v('isci',env={'COUNCIL_WORKER':'1'}); v('isci0',env={'COUNCIL_WORKER':'0'}); v('oturumsuz',sid='',rest='x',kay=kayit(cevap(400000,900))); v('kisa-oturum',sid='ab',rest='[Core]\nx\n')
for t in [1,249999,250000,299999,300000,449999,450000,612345,1000500,1001500]:
    for sn in [0,200,420,3000,3900,5400-60,9000+70,100000]:
        for b in [None,'2','3 \n','x']:
            if r.random()<.33: v(f'boy-{t}-{sn}-{b}',kay=kayit(cevap(t,sn)),boy=b)
U1={'type':'user','message':{'content':'"usage" geçen söz'}}
for ad,k in {'yan':kayit(cevap(400000,900),cevap(9,1,isSidechain=True)),'yarım':kayit(cevap(400000,900))+b'{"type":"assistant","message":{"usage":{"inp','sıfır':kayit(cevap(400000,900),{'type':'assistant','timestamp':an(1),'message':{'usage':{'input_tokens':0}}}),'kullanıcı':kayit(cevap(400000,900),U1,U1),'büyük-satır':kayit(cevap(400000,900),{'type':'user','x':'ş'*1500000},U1),'sınırda':kayit({'type':'user','x':'a'*700000},cevap(400000,900,dolgu='b'*600000),{'type':'user','x':'c'*900000}),'çok-parça':kayit(cevap(400000,900),*[{'type':'user','x':'z'*5000} for _ in range(900)]),'boş':b'','satırsız':kayit(cevap(400000,900))[:-1],'crlf':kayit(cevap(400000,900)).replace(b'\n',b'\r\n'),'bozuk-bayt':kayit(cevap(400000,900),b'{"usage": "\xff"}'),'zamansız':kayit({**cevap(400000,900),'timestamp':None}),'bozuk-zaman':kayit({**cevap(400000,900),'timestamp':'dün'}),'ondalık':kayit({'type':'assistant','timestamp':an(900),'message':{'usage':{'input_tokens':4e5,'cache_read_input_tokens':310000}}}),'liste':kayit(cevap(400000,900),{'type':'assistant','message':[1],'usage':1})}.items(): v('kayıt-'+ad,kay=k)
v('kayıt-olmayan',olay={'transcript_path':'/yok/boyle'}); v('kayıt-sayı',olay={'transcript_path':5})
BAS=['[COUNCIL · notes · x]','[Core · core.md]','[Rules]','[Active threads · threads.md]','[Latest sessions · s · t]','[Relevant notes]','[Delegation] söz','[Core·yapışık]','[Corex]',' [Core]','[Session size] a','[Host app]','[ · · ]','[Core · rest · continued]']
def rasgele():
    s=''
    for _ in range(r.randint(1,9)):
        s+=r.choice(BAS)+r.choice(['\n','\n','\r\n',' ']); 
        for _ in range(r.choice([0,1,5,40,200])): s+=r.choice(['ş','x','😀 ','- madde · '])*r.choice([1,8,60,60,900 if r.random()<.05 else 9])+r.choice(['\n','\n','\n','\r',''])
    return s
for i in range(150): v(f'artan{i}',r.choice(['uzun0 a','uzun20 a','uzun120 a','uzun160 a','bos a','merhaba','kod500 a',SR,'<a-event>']),rest=rasgele(),kay=kayit(cevap(400000,900)) if r.random()<.3 else None)
v('artan-bozuk-bayt',rest=b'[Core]\n\xff\n'); v('artan-boş',rest='')
PAR=[SR,'<system-reminder>','</system-reminder>','<openbot_x>','</openbot_x>','<task-notification>','<a-event>','--- collaborator message ---',' ','\n','soru','ğ','<','>','"','\\','\x1c','-','</','_']
for i in range(150): v(f'sarma{i}',''.join(r.choice(PAR) for _ in range(r.randint(1,10))))
def kos(i,c):
    c_=[]
    for ad in 'pb':
        h=T/f'{i}{ad}'; (h/'.config/council').mkdir(parents=True); st=h/'.council/state'; y=h/'.config/council/config.json'; a=c['ayar']
        if a=='bozuk': y.write_text('{"url":')
        elif a!='yok': y.write_text(json.dumps(a or {'url':U,'token':f't0k3n-{i}{ad}'}))
        (h/'anahtar').write_text('Bearer  gizli-söz \n' if 0 else 'Bearer  gizli-soz \n'); (h/'anahtar2').write_text('yalin\n'); ol={'hook_event_name':'UserPromptSubmit','session_id':c['sid'],'prompt':c['prompt']}
        if c['rest'] is not None or c['boy'] is not None: st.mkdir(parents=True)
        if c['rest'] is not None: (st/(c['sid'][:16]+'.rest')).write_bytes(c['rest'] if isinstance(c['rest'],bytes) else c['rest'].encode())
        if c['boy'] is not None: (st/(c['sid'][:16]+'.size')).write_text(c['boy'])
        if c['kay'] is not None: k=T/f'{i}.jsonl'; k.write_bytes(c['kay']); ol['transcript_path']=str(k)
        ol.update(c['olay']); g=c['ham'] if c['ham'] is not None else json.dumps(ol).encode()
        e={'HOME':str(h),'PATH':'/usr/bin:/bin','LANG':'en_US.UTF-8',**c['env']}; t=time.perf_counter()
        p=subprocess.run(['/usr/bin/python3',str(D/'hook.py')] if ad=='p' else [BL],input=g,capture_output=True,env=e,timeout=30); sure=time.perf_counter()-t
        try: o=json.loads(p.stdout) if p.stdout else None
        except ValueError: o=('BOZUK ÇIKTI',p.stdout[:200])
        ds={f.name:f.read_bytes() for f in sorted(st.glob('*'))} if st.exists() else {}
        c_.append((o,ds,p.returncode,p.stderr.decode()[-300:],sure))
    return c_
t0=time.time()
with cf.ThreadPoolExecutor(5) as ex: R=list(ex.map(lambda x:kos(*x),enumerate(V)))
IST=collections.defaultdict(list)
for s in open(D/'istekler.jsonl'):
    x=json.loads(s); m=re.fullmatch(r'Bearer t0k3n-(\d+)([pb])',x['yetki'] or ''); IST[m.groups() if m else ('ayar',x['yetki'])].append((x['yol'],x['tur'],x['govde']))
def duz(o):
    if not isinstance(o,dict): return o,None
    t=o['hookSpecificOutput']['additionalContext']; z=re.search(r' now=(\d{4}-\d\d-\d\d \d\d:\d\d [+-]\d{4})',t); z=z and dt.datetime.strptime(z[1],'%Y-%m-%d %H:%M %z')
    t=re.sub(r' now=\S+ \S+ [+-]\d{4}',' now=Z',t,count=1); t=re.sub(r'is unreachable \(.*?\); tell','is unreachable (N); tell',t,count=1); return (o['hookSpecificOutput']['hookEventName'],t),z
n=0;F=[];H=collections.Counter()
for i,(c,(p,b)) in enumerate(zip(V,R)):
    a1,z1=duz(p[0]); a2,z2=duz(b[0]); f=[]
    if a1!=a2: f.append('çıktı')
    if (z1 is None)!=(z2 is None) or (z1 and (abs((z1-z2).total_seconds())>60 or z1.utcoffset()!=z2.utcoffset())): f.append('saat')
    if p[1]!=b[1]: f.append('dosya')
    if IST[(str(i),'p')]!=IST[(str(i),'b')]: f.append('istek')
    if p[2]!=b[2]: f.append(f'çıkış {p[2]}/{b[2]}')
    if f: F.append((c['ad'],f,i))
    else: n+=1
    for w in (p,b):
        m=re.search(r'unreachable \((.*?)\); tell',json.dumps(w[0],ensure_ascii=False)) if w[0] else None
        if m: H[('py ' if w is p else 'bl ')+re.sub(r"'/.*?'","'…'",m[1])]+=1
print('durum',len(V),'aynı',n,'farklı',len(F),'süre',round(time.time()-t0),'sn'); [print('  ',*x) for x in F[:25]]
for k,x in sorted(H.items()): print('   neden',x,k)
for ad,f,i in F[:int(os.environ.get('GOSTER','3'))]:
    print('=====',ad,f); [print(w,repr(duz(x[0])[0])[-700:],{k:y[:160] for k,y in x[1].items()},x[3][-160:]) for w,x in zip('pb',R[i])]; print(str(IST[(str(i),'p')])[:300],'|',str(IST[(str(i),'b')])[:300])
yetki={k[1] for k in IST if k[0]=='ayar'}; print('ayardan gelen anahtarlar',yetki)
sys.exit(any(x[:2]!=('ham10',['istek']) for x in F))   # ham10: yarım emoji Blood'da � olarak gider, bilinen tek fark
