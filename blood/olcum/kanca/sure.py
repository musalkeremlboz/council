import sys,json,os,subprocess,time,statistics as s,pathlib,re
D=pathlib.Path(__file__).resolve().parent; EV=os.path.expanduser('~'); BL=os.path.abspath(sys.argv[2]); PY=['/usr/bin/python3',str(D/'hook.py')]
U=json.load(open(EV+'/.config/council/config.json'))['url'].rstrip('/'); kay=sys.argv[1]  # sure.py KONUŞMA_KAYDI BLOOD_KANCASI, sunucu.py 8797 açıkken
print('bu konuşmanın kaydı MB',round(os.path.getsize(kay)/1e6,1),'| yük',os.getloadavg()[0])
def ortam(ad,url):
    h=D/'sure'/ad; (h/'.config/council').mkdir(parents=True,exist_ok=True); (h/'.config/council/config.json').write_text(json.dumps({'url':url,'token':'deneme'})); return {'HOME':str(h),'PATH':'/usr/bin:/bin','LANG':'en_US.UTF-8'}
ol=json.dumps({'hook_event_name':'UserPromptSubmit','session_id':'olcum-blood','prompt':'site tasarımı nasıl gidiyor','transcript_path':kay}).encode()
def tur(ad,url,n):
    e=ortam(ad,url); R={'python':[],'blood':[]}; C={}
    for i in range(n):
        for k,c in (('python',PY),('blood',[BL])) if i%2 else (('blood',[BL]),('python',PY)):
            t=time.perf_counter(); p=subprocess.run(c,input=ol,capture_output=True,env=e); R[k].append((time.perf_counter()-t)*1000)
            m=re.search(r'unreachable \((.*?)\)',p.stdout.decode()); C.setdefault(k,{}); x=m[1] if m else 'cevap geldi'; C[k][x]=C[k].get(x,0)+1
    for k,a in R.items(): a.sort(); print(f'{ad:14}{k:8} orta {s.median(a):6.0f}  %90 {a[int(len(a)*.9)]:6.0f}  en az {a[0]:6.0f} ms',C[k])
tur('yerel','http://127.0.0.1:8797',15)
tur('gerçek-sunucu',U+'/health?x=',25)
