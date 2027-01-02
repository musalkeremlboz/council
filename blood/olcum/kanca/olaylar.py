"""Oturum başı, duruş, araç öncesi ve sonrası: iki kancaya aynı olayı verir; çıktı, yazılan dosyalar ve giden istek aynı mı?
olaylar.py BLOOD_KANCASI KAPI [TOHUM]; ORAN kaçta kaçı, YALNIZ hangi olaylar (önce,sonra,dur,aktarım,baş,yetiş,biçim)   (yanında kullanılan hook.py ve transfer.py durur, sunucu.py açıktır)"""
import collections, concurrent.futures as cf, datetime as dt, json, os, pathlib, random, re, shutil, subprocess, sys, time
D = pathlib.Path(__file__).resolve().parent; BL = os.path.abspath(sys.argv[1]); U = f'http://127.0.0.1:{sys.argv[2]}'
r = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 7); T = D / 'ev2'; Y = D / 'yanit'
for k in (T, Y): shutil.rmtree(k, ignore_errors=True); k.mkdir()
(D / 'istekler.jsonl').unlink(missing_ok=True)
SID = '00000000-1111-2222-3333-444444444444'
def an(sn): return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=sn)).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'
def yaz(y, b): y.parent.mkdir(parents=True, exist_ok=True); y.write_bytes(b if isinstance(b, bytes) else b.encode())
def satirlar(x): return b'\n'.join(s if isinstance(s, bytes) else json.dumps(s, ensure_ascii=r.random() < .5).encode() for s in x) + b'\n'
V = []; ORAN = float(os.environ.get('ORAN', '.55'))   # denemelerin ne kadarı çalışsın
BASLADI = time.time()
def v(ad, olay, adimlar=None, ayar=None, yanit=(200, '{"context": ""}'), dosya=None, env=None, aktarim=False, bekle=0, kayit=None, proje=False, bag=None):
    V.append(dict(ad=ad, olay=olay, ayar=ayar, yanit=yanit, dosya=dosya or {}, env=env or {}, aktarim=aktarim, bekle=bekle, kayit=kayit, proje=proje, bag=bag or {}, adimlar=adimlar or []))

# ---- araç öncesi ----
MOD = ['claude-opus-5-6', 'claude-fable-5-2', 'claude-sonnet-5-6', 'claude-haiku-5-5', 'mythos-x', 'gpt-9', '<synthetic>', '', None, 'OPUS']
def cev(m, **k): return {'type': 'assistant', 'isSidechain': False, 'message': {'model': m, 'content': []}, **k}
def model_kaydi():
    s = [cev(r.choice(MOD)) for _ in range(r.randint(0, 2))] + [cev(r.choice(MOD[:4]))] * (r.random() < .85)
    for _ in range(r.choice([0, 0, 1, 3])):
        s.append(r.choice([{'type': 'user', 'message': {'content': '"model" ş'}}, cev('claude-fable-5-2', isSidechain=True), {'type': 'api-request', 'params': {'model': r.choice(MOD)}}, b'{"model": "yar', {'type': 'assistant', 'message': ['model']}, {'type': 'assistant', 'params': {'model': 'claude-fable-5-2'}, "x": {"model": 1}}, cev(5)]))
    return satirlar(s)
AJAN = {'a': '---\nname: a\nmodel: haiku\n---\nx', 'b': '---\nmodel: fable\n---\n', 'c': '---\nname: c\n---\nmodel: opus', 'd': 'model: opus\n', 'e': '\n\n---\r\nmodel : "opus" \r\n---\r\n', 'f': '---\nmodel: inherit\n---', 'g': '---\nmodel: opus\n', 'h': "---\nmodel: 'sonnet'\nmodel: haiku\n---\n", 'i': b'---\nmodel: opus\xff\n---\n', 'j': '---\nmodel:\n---\n', 'k': '---\nmodel: gpt\n---\n'}
def arac_oncesi():
    acan = r.random() < .35; g = {}
    alan = {'prompt': ['yap "şunu" \\ 😀\n', 'kısa iş', 'yarım \ud83d emoji', 'x\u2028', '', '  ', None, 5], 'model': ['opus', 'sonnet', 'haiku', 'fable', '', None, 'gpt', 'claude-opus-5-6', 3, False], 'description': ['ş', 'd'], 'n': [1.0, 10**25, 1e-7, [1, {'a': None}], {'model': 'opus', 'prompt': 'iç'}]}
    if acan: alan.update(context=['fork', 'fresh', 'fresh', 'fresh', None], target=['cloud', 'ssh', 'ssh', None], host=['', 'devbox'], preset=['', 'p'], cwd=['', '~/oyun/alt', '/yok/boyle', '~/bag/x', None, 5])
    else: alan.update(subagent_type=['fork', '', 'general-purpose', 'Explore', 'claude', 'yok', '../a', '.a', 'x:y', None] + list(AJAN) * 2, run_in_background=[True])
    for a, d in alan.items():
        if r.random() < (.85 if a in ('prompt', 'subagent_type') else .35): g[a] = r.choice(d)
    x = list(g.items()); r.shuffle(x); g = dict(x)
    o = {'hook_event_name': 'PreToolUse', 'session_id': SID, 'tool_name': 'mcp__ccd_session__start_session' if acan else r.choice(['Agent', 'Agent', 'Agent', 'Task', 'Bash']), 'tool_input': g, 'transcript_path': '@KAYIT@'}
    if r.random() < .8: o['cwd'] = r.choice(['@EV@/is', '@EV@/oyun', '@EV@/oyun/alt/derin', '@EV@/bag', '@EV@/oyuncak', '', '@EV@/oyun/../is', '/'])
    if r.random() < .05: o['agent_id'] = 'x'
    if r.random() < .03: o['tool_input'] = r.choice([None, [1], 'x'])
    ay = {}
    if r.random() < .15: ay['delegation'] = r.choice(['off', 'advise', 'enforce', 'x', None])
    if r.random() < .5: ay['delegation_folders'] = r.choice([{'~/oyun': 'opus'}, {'~/oyun/': 'haiku', '~/is': 'fable'}, {'@EV@/gercek': 'sonnet'}, {'~/oyun': 'gpt'}, {'~/oyun': ['opus'], '/': 'opus'}, {'~/bag': 'opus'}, {'/': 'haiku'}, ['x'], {'~/oyun/./alt/..': 'sonnet', '~/oyun': 'opus'}])
    return o, ay
for i in range(int(330 * ORAN)):
    o, ay = arac_oncesi(); ds = {}
    for a, t in AJAN.items():
        if r.random() < .8: ds[('is/' if r.random() < .5 else '') + f'.claude/agents/{a}.md'] = t
    v(f'önce{i}', o, ayar=ay if r.random() > .04 else r.choice(['yok', 'bozuk']), dosya=ds, kayit=model_kaydi(), env={'COUNCIL_WORKER': '1'} if r.random() < .05 else None, bag={'bag': 'gercek', 'gercek/x': '../oyun'})

# ---- araç sonrası ----
SAT = ['COUNCIL: kaydedildi · "ş" 😀', 'bir', 'iki ', '\u00a0üç', '  boşluklu \n', 'iki\nsatır', '', 'x' * 400, 'ş' * 400, 'x' * 401, 5, None]
def cevap(d=0):
    k = r.random()
    if d > 5 or k < .3: return {'display': r.choice(SAT), **({'text': 'yok'} if r.random() < .3 else {})}
    if k < .5: return json.dumps(cevap(d + 1), ensure_ascii=r.random() < .5)
    if k < .7: return [r.choice([{'type': 'text', 'text': cevap(d + 1)}, 'düz', 5, None, cevap(d + 1)]) for _ in range(r.randint(0, 3))]
    if k < .95: return {r.choice(['structuredContent', 'content', 'text', 'result', 'baska']): cevap(d + 1), **({'result': cevap(d + 1)} if r.random() < .3 else {})}
    return r.choice([None, 'bozuk {', '"metin"', 5, True, {}])
for i in range(int(150 * ORAN)):
    v(f'sonra{i}', {'hook_event_name': 'PostToolUse', 'session_id': SID, 'tool_name': r.choice(['mcp__x__council_skill', 'mcp__x__council_rule', 'mcp__y__council_unlearn', 'mcp__x__council_skill_feedback', 'council_skill', 5]) if r.random() < .12 else 'mcp__x__council_skill', 'tool_response': cevap()},
      ayar={'notice': r.choice(['hook'] * 12 + ['reply', None])}, env={'OPENBOT_AGENT_PROCESS': r.choice(['1', ''])} if r.random() < .15 else None)

# ---- duruş ----
AR = ['Edit', 'Write', 'Bash', 'Read', 'mcp__c__council_read', 'mcp__c__council_read', 'mcp__c__council_edit', 'mcp__c__council_session', 'mcp__c__council_thread', 'mcp__c__council_log', 'mcp__c__council_skill', 'mcp__c__council_skill_feedback', 'NotebookEdit', 'council_write', 'write_file']
def kullanim(ad): return {'type': 'tool_use', 'name': ad, 'input': r.choice([{'path': r.choice(['a.md', 'skills/ş.md', 'skills/b.md'])}, {'path': 5}, {}, None, 'x'])}
def durus_kaydi(n, ek=()):
    s = list(ek)
    for i in range(n):
        k = r.random(); z = {} if r.random() < .1 else {'timestamp': r.choice([an(5000 - i * 10), an(5000 - i * 10), an(5000 - i * 10), None, 'dün'])}
        if k < .6: s.append({'type': 'assistant', **z, 'message': {'content': [kullanim(r.choice(AR)) for _ in range(r.choice([1, 1, 1, 2, 3]))]}})
        elif k < .7: s.append({'type': 'user', 'message': {'content': 'söz "tool_use" geçer'}})
        elif k < .75: s.append(b'{"type":"tool_use" bozuk')
        elif k < .8: s.append(b'')
        elif k < .85: s.append({'created_at': an(3000), 'tool_calls': [{'name': r.choice(AR), 'args': {'path': 'c.md'}}, 5]})
        elif k < .9: s.append({'type': 'assistant', 'message': {'content': 'düz'}, 'x': '"tool_use"', 'y': {'tool_use': 1}})
        else: s.append({'type': 'user', 'message': {'content': [{'type': 'text', 'text': 'ş' * r.choice([5, 5000])}]}})
    b = satirlar(s); return b.replace(b'\n', b'\r\n') if r.random() < .05 else b
IS = [c * 32 for c in 'abc0'] + ['A' * 32, 'kisa', None]
def bilgi():
    g = {}
    if r.random() < .7: g['last_log'] = r.choice([None, 0, time.time() - r.choice([10, 4800, 4900, 9000]), int(time.time()) - 4700, str(time.time() - 4850), 'x', True])
    if r.random() < .7: g['skills'] = r.choice([[], None, ['skills/b.md'], ['skills/b.md', 5, 'skills/ş "x".md']])
    if r.random() < .4: g['unfinished'] = r.choice([None, 'x', [], [{'job': r.choice(IS), 'status': r.choice(['waiting', 'review', 'active', 'done'])} for _ in range(r.randint(1, 3))], [5, {'job': 'a' * 32, 'status': 'active'}]])
    if r.random() < .3: g['history'] = r.choice([None, {'new': 1}])
    return (200, json.dumps(g)) if r.random() < .9 else r.choice([(500, 'x'), (200, '[1]'), (200, '{"last'), (200, 'null'), (401, '{}')])
for i in range(int(330 * ORAN)):
    ds = {}; n = r.choice([0, 3, 10, 30, 60])
    if r.random() < .6: ds['.council/state/' + SID[:16] + '.json'] = r.choice([json.dumps({'line': r.randint(-1, n), 'review_line': r.randint(-1, n), **({'continued': r.choice([['a' * 32], ['b' * 32, 'a' * 32], 'x'])} if r.random() < .5 else {})}), '{}', '[]', 'bozuk', '{"line": null}' if 0 else '{"line": 2}'])
    v(f'dur{i}', {'hook_event_name': 'Stop', 'session_id': SID, 'transcript_path': '@KAYIT@' if r.random() > .03 else '/yok', **({'stop_hook_active': r.choice([True, False])} if r.random() < .3 else {})},
      ayar=({'review_every': r.choice([5, 0, 1, -3, True, '5', 7.0, 20, None])} if r.random() < .5 else {}) if r.random() > .04 else r.choice(['yok', 'bozuk']), yanit=bilgi(), dosya=ds, kayit=durus_kaydi(n), env={'COUNCIL_WORKER': r.choice(['1', '0'])} if r.random() < .06 else None)
# geçmiş aktarımıyla: kayıt bu evin projelerinde durur
import hashlib
def oz(k): return hashlib.sha256(json.dumps(k, sort_keys=True, ensure_ascii=False).encode('utf-8', 'replace')).hexdigest()[:16]
AD = ['COUNCIL · site "ş" \\ · 01.01', 'kısa', '  iki   boşluk\u2003ve\tsekme ', 'u' * 130, 'anahtar sk-ant-api03-' + 'Ab1' * 20, '', '  ']
for i in range(int(110 * ORAN)):
    ad = r.choice(AD); eski = r.choice([ad, ad, ad, 'başka', None]); k = {'id': SID, 'title': ' '.join((eski or 'x').split())[:120], 'assistant': 'claude-code', 'started': an(9000), 'ended': None, 'n': 1.5, 'liste': [1, {'b': True, 'a': None}], 'söz': 'satır\n\t"\x01\x7f'}
    e = {'sig': oz(k) if r.random() < .85 else '', 'size': 5, 'mtime': 1.25, 'final': False, 'record': k if r.random() < .9 else None}
    h = r.choice([{'sessions': {SID: e, 'baska': {'sig': '', 'record': None}}, 'synced': time.time(), 'unsupported': 0.0}] * 6 + [{'sessions': {}, 'synced': time.time()}, {'sessions': {SID: e}, 'synced': time.time(), 'unsupported': time.time() - r.choice([5, 90000])}, {'sessions': {SID: 5}, 'synced': time.time()}, None, 'bozuk'])
    ds = {} if h is None else {'.council/state/history.json': h if h == 'bozuk' else json.dumps(h, ensure_ascii=False)}
    ek = [{'type': 'user', 'timestamp': an(9000), 'cwd': '/x', 'sessionId': SID, 'message': {'role': 'user', 'content': 'merhaba dünya'}}]; kb = durus_kaydi(r.choice([5, 30]), ek)
    for t in r.choice([[], [ad], ['önceki', ad]]): kb += satirlar([{'type': 'custom-title', 'customTitle': t, 'sessionId': SID}, {'type': 'user', 'message': {'content': 'custom-title sözü'}}]) + (b'x' * 70000 + b'\n' if r.random() < .1 else b'')
    v(f'aktarım{i}', {'hook_event_name': 'Stop', 'session_id': SID, 'transcript_path': '@KAYIT@'}, ayar={} if r.random() < .9 else {'history': r.choice([False, True, None, 0])}, yanit=bilgi(), dosya=ds, kayit=kb, aktarim=True, proje=r.choice([True, True, True, True, 'derin', 'uzantı']))

# ---- oturum başı ----
BAS = ['[COUNCIL memory]', '[Core · core.md]', '[Rules · rules.md]', '[Active threads · threads.md]', '[Latest sessions · s · t]', '[Relevant notes]', "[Other assistants' sessions · x]", '[Corex]', ' [Core]', '[Core · rest · continued]']
def bolum(): return r.choice(BAS) + '\n' + ''.join(r.choice(['ş', 'x', '😀 ', '- madde · ']) * r.choice([1, 9, 60, 60]) + r.choice(['\n', '\n', '\n\n', '\r\n']) for _ in range(r.choice([0, 1, 5, 40, 120])))
def bas_yanit(b): return (200, json.dumps({'context': ''.join(b)}, ensure_ascii=r.random() < .5)) if r.random() < .93 else r.choice([(500, 'x'), (200, '{"context": null}'), (200, '{"x": 1}'), (200, '{'), (401, '')])
ISARET = [{'type': 'attachment', 'hookName': 'SessionStart', 'content': 'COUNCIL session=x now=…'}]
for i in range(int(260 * ORAN)):
    b = [bolum() for _ in range(r.choice([0, 1, 3, 6, 9]))]; ad_ = []
    for _ in range(r.choice([0, 1, 1, 2])):
        b2 = [x if r.random() < .7 else bolum() for x in b] + ([bolum()] if r.random() < .3 else []); ad_.append((bas_yanit(b2), {'source': r.choice(['resume', 'resume', 'resume', 'compact', 'clear', 'startup'])})); b = b2
    ay = {}
    if r.random() < .3: ay['delegation'] = r.choice(['off', 'advise', 'enforce', 5])
    if r.random() < .3: ay['delegation_folders'] = r.choice([{'~/oyun': 'opus'}, {'~/is': 'opus'}, {'/': 'sonnet'}])
    if r.random() < .1: ay['timezone'] = 'America/New_York'
    v(f'baş{i}', {'hook_event_name': 'SessionStart', 'session_id': SID if r.random() > .06 else r.choice(['', 'ab']), 'source': r.choice(['startup', 'startup', 'resume']), 'cwd': '@EV@/oyun', 'transcript_path': r.choice(['@KAYIT@', '@KAYIT@', '@KAYIT@', '/yok', 5])}, ad_, ayar=ay if r.random() > .04 else r.choice(['yok', 'bozuk']), yanit=bas_yanit(b), kayit=satirlar((ISARET if r.random() < .8 else []) + [{'x': 'SessionStart'}]),
      env=r.choice([{}] * 9 + [{'COUNCIL_WORKER': '1'}, {'OPENBOT_AGENT_PROCESS': '1'}, {'OPENBOT_AGENT_PROCESS': '1', 'KLASOR': 'OpenBot/Agents/mimar/alt'}, {'OPENBOT_AGENT_PROCESS': '1', 'KLASOR': 'OpenBot/Agents'}]), dosya={'.council/state/' + SID[:16] + '.rest': 'x'} if r.random() < .1 else None)
for i, h in enumerate([None, {'sessions': {'a': {'sig': 'x', 'record': {'id': 'a', 'ş': 1.5}}, 'b': 5}, 'synced': 1.0, 'unsupported': 0}, {'sessions': {}, 'synced': time.time() - 100}, {'synced': 5, 'unsupported': time.time() - 50}, {'synced': True, 'unsupported': time.time() - 90000}, 'bozuk', [1]]):
    for ay in ({}, {'history': False}):
        v(f'yetiş{i}{"" if not ay else "-kapalı"}', {'hook_event_name': 'SessionStart', 'session_id': SID, 'source': 'startup', 'cwd': '/', 'transcript_path': '@KAYIT@'}, ayar=ay, yanit=(200, '{"context": "[Core]\\nx", "new": 1, "changed": 0}'), dosya={} if h is None else {'.council/state/history.json': h if h == 'bozuk' else json.dumps(h, ensure_ascii=False)}, aktarim=True, bekle=2.5,
          kayit=satirlar([{'type': 'user', 'timestamp': an(9000), 'cwd': '/x', 'sessionId': SID, 'message': {'role': 'user', 'content': 'merhaba dünya'}}]), proje=True)
# ---- başka biçimler ----
for i, h in enumerate([{'hookEventName': 'SessionStart', 'conversationId': 'c1'}, {'hookEventName': 'PreInvocation', 'conversationId': 'c1', 'lastUserInput': '<USER_REQUEST> soru </USER_REQUEST>', 'invocationNum': 0}, {'hookEventName': 'Stop', 'conversationId': 'c1', 'transcriptPath': '/yok'}, {'hookEventName': 'Stop', 'rootConversationId': 'k', 'conversationId': 'c'}, {'hook_event_name': 'SubagentStop'}, {'hook_event_name': 'Stop'}, {'hook_event_name': 'SessionStart'}, {'hook_event_name': 5}]):
    v(f'biçim{i}', h, yanit=(200, '{"context": "[Core]\\nş"}'), aktarim=True)

if os.environ.get('YALNIZ'): V = [c for c in V if re.sub(r'\d.*', '', c['ad']) in os.environ['YALNIZ'].split(',')]

def kos(i, c):
    c_ = []
    for ad in 'pb':
        h = (T / f'{i}{ad}').resolve(); st = h / '.council/state'; h.mkdir(); [(h / k).mkdir(parents=True) for k in ('is', 'oyun/alt', 'gercek', 'oyuncak', 'OpenBot/Agents/mimar/alt')]
        for k, hd in c['bag'].items(): (h / k).symlink_to(hd)
        ev = lambda x: json.loads(json.dumps(x).replace('@EV@', str(h)))
        y = h / '.config/council/config.json'; a = c['ayar']
        if a == 'bozuk': yaz(y, '{"url":')
        elif a != 'yok': yaz(y, json.dumps({'url': f'{U}/v/{i}{ad}', 'token': f't0k3n-{i}{ad}', **ev(a or {})}))
        for k, b in c['dosya'].items(): yaz(h / k, b)
        yaz(h / '.council/hook.py', (D / 'hook.py').read_bytes())
        if c['aktarim']: yaz(h / '.council/transfer.py', (D / 'transfer.py').read_bytes())
        kay = h / 'kayit.jsonl' if not c['proje'] else h / '.claude/projects' / {True: f'p/{SID}.jsonl', 'derin': f'p/q/{SID}.jsonl', 'uzantı': f'p/{SID}.txt'}[c['proje']]
        if c['kayit'] is not None: yaz(kay, c['kayit']); os.utime(kay, (1.7e9, 1.7e9))
        env = {'HOME': str(h), 'PATH': '/usr/bin:/bin', 'LANG': 'en_US.UTF-8', 'PYTHONDONTWRITEBYTECODE': '1', **c['env']}; yer = h / env.pop('KLASOR', 'is'); cik = []; sure = []
        for yanit, ek in [(c['yanit'], {})] + c['adimlar']:
            (Y / f'{i}{ad}.json').write_text(json.dumps(yanit)); g = json.dumps({**c['olay'], **ek}).replace('@EV@', str(h)).replace('@KAYIT@', str(kay)).encode(); t = time.perf_counter()
            p = subprocess.run(['/usr/bin/python3', str(h / '.council/hook.py')] if ad == 'p' else [BL], input=g, capture_output=True, env=env, timeout=30, cwd=yer); sure.append(time.perf_counter() - t)
            try: o = json.loads(p.stdout) if p.stdout else None
            except ValueError: o = ('BOZUK', p.stdout[:300].decode(errors='replace'))
            cik.append((o, p.returncode, p.stderr.decode(errors='replace')[-300:]))
        time.sleep(c['bekle']); ds = {}
        try: verilen = json.loads(c['dosya'].get('.council/state/history.json', '{}')); verilen = verilen if isinstance(verilen, dict) else {}
        except ValueError: verilen = {}
        for f in sorted(st.glob('*')):
            b = f.read_bytes()
            if f.name == 'history.json':
                # kancanın yeni yazdığı saat iki tarafta farklıdır; verilen saat değişmediyse olduğu gibi karşılaştırılır
                try: b = json.loads(b); [b.__setitem__(k, 'şimdi') for k in ('synced', 'unsupported') if b.get(k, 0) > BASLADI and b[k] != verilen.get(k) and b[k] is not True]
                except (ValueError, TypeError, AttributeError): pass
            ds[f.name] = b
        c_.append((cik, ds, sure, str(h)))
    return c_
def duz(x, h):
    s = json.dumps(x, ensure_ascii=False, sort_keys=False, default=lambda b: b.decode(errors='replace')).replace(h, '@EV@')
    return re.sub(r'is unreachable \(.*?\); tell', 'is unreachable (N); tell', re.sub(r' now=\d{4}-\d\d-\d\d \d\d:\d\d ', ' now=Z ', s))
if __name__ == '__main__':
    t0 = time.time()
    with cf.ThreadPoolExecutor(6) as ex: R = list(ex.map(lambda x: kos(*x), enumerate(V)))
    IST = collections.defaultdict(list)
    (D / 'istekler.jsonl').touch()
    for s in open(D / 'istekler.jsonl'):
        x = json.loads(s); m = re.match(r'/v/(\d+)([pb])(/.*)', x['yol'])
        if not m or x['yetki'] != f't0k3n-{m[1]}{m[2]}'.join(['Bearer ', '']): print('BEKLENMEYEN İSTEK', s[:200]); continue
        IST[m[1], m[2]].append((m[3], x['tur'], x['govde']))
    tur = collections.defaultdict(lambda: [0, 0, [], []]); F = []; coktu = 0; isli = collections.Counter()
    for i, (c, (p, b)) in enumerate(zip(V, R)):
        k = re.sub(r'\d.*', '', c['ad']); f = []
        if any('Traceback' in z[2] for z in p[0]): coktu += 1
        if duz([z[:2] for z in p[0]], p[3]) != duz([z[:2] for z in b[0]], b[3]): f.append('çıktı')
        if duz(p[1], p[3]) != duz(b[1], b[3]): f.append('dosya')
        if duz(IST[str(i), 'p'], p[3]) != duz(IST[str(i), 'b'], b[3]): f.append('istek')
        tur[k][0] += 1; tur[k][1] += not f; tur[k][2] += p[2]; tur[k][3] += b[2]; isli[k] += any(z[0] for z in p[0])
        if f: F.append((c['ad'], f, i))
    print(f'durum {len(V)} · aynı {len(V) - len(F)} · farklı {len(F)} · Python çöktü {coktu} · {time.time() - t0:.0f} sn')
    for k, (n, ay, sp, sb) in tur.items(): print(f'  {k:8} {ay}/{n} aynı · cevap veren {isli[k]} · ortanca Python {sorted(sp)[len(sp) // 2] * 1000:.0f} ms, Blood {sorted(sb)[len(sb) // 2] * 1000:.0f} ms')
    for ad, f, i in F[:30]: print('  ', ad, f)
    for ad, f, i in F[:int(os.environ.get('GOSTER', '3'))]:
        p, b = R[i]; print('=====', ad, f, json.dumps(V[i]['olay'], ensure_ascii=False)[:500], V[i]['ayar'])
        for w, x in (('p', p), ('b', b)): print(w, duz([z for z in x[0]], x[3])[:900], '| DOSYA', duz(x[1], x[3])[:500], '| İSTEK', duz(IST[str(i), w], x[3])[:400])
    sys.exit(bool(F))
