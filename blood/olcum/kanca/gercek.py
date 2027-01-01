"""Bu Mac'teki gerçek konuşma kayıtlarıyla: iki kanca aynı şeyi mi söylüyor, ne kadar sürüyor? Kayıtlar yalnız okunur, sahte sunucuya da içerikleri gitmez.
gercek.py BLOOD_KANCASI KAPI"""
import json, os, pathlib, random, shutil, statistics as st, subprocess, sys, time
D = pathlib.Path(__file__).resolve().parent; BL = os.path.abspath(sys.argv[1]); T = D / 'ev3'; shutil.rmtree(T, ignore_errors=True); (D / 'yanit').mkdir(exist_ok=True)
K = sorted((pathlib.Path.home() / '.claude/projects').glob('*/*.jsonl'), key=lambda p: p.stat().st_size); r = random.Random(3)
K = K[-4:] + r.sample(K[:-4], min(26, len(K) - 4)); ok = n = 0; S = {}; SON = time.time() + 75
(D / 'yanit/g.json').write_text(json.dumps([200, json.dumps({'context': '[Core · core.md]\n' + 'satır ş\n' * 900 + '[Rules · rules.md]\nkural\n', 'last_log': 5, 'skills': ['skills/a.md']})]))
def ev(ad):
    h = T / ad; (h / '.config/council').mkdir(parents=True); (h / '.council/state').mkdir(parents=True); shutil.copy(D / 'hook.py', h / '.council/hook.py')
    (h / '.config/council/config.json').write_text(json.dumps({'url': f'http://127.0.0.1:{sys.argv[2]}/v/g', 'token': 't', 'review_every': 15, 'delegation_folders': {'~/Desktop/Oyun': 'opus'}})); return h
for i, k in enumerate(K):
    if time.time() > SON: break
    h = {a: ev(f'{i}{a}') for a in 'pb'}; o = {'session_id': k.stem, 'transcript_path': str(k), 'cwd': '/'}
    for ad, x in [('PreToolUse', {'tool_name': 'Agent', 'tool_input': {'prompt': 'iş', 'subagent_type': 'Explore'}}), ('SessionStart', {'source': 'startup'}), ('UserPromptSubmit', {'prompt': 'merhaba'}), ('SessionStart', {'source': 'resume'}), ('Stop', {}), ('Stop', {})]:
        c = []
        for a in r.sample('pb', 2):
            g = json.dumps({'hook_event_name': ad, **o, **x}).encode(); t = time.perf_counter()
            p = subprocess.run(['/usr/bin/python3', str(h[a] / '.council/hook.py')] if a == 'p' else [BL], input=g, capture_output=True, env={'HOME': str(h[a]), 'PATH': '/usr/bin:/bin', 'LANG': 'en_US.UTF-8'}, timeout=60)
            S.setdefault((ad, a), []).append(time.perf_counter() - t); y = json.dumps(json.loads(p.stdout) if p.stdout else None)
            c.append((y.split(' now=')[0] + y.split(' now=')[1][22:] if ' now=' in y else y, p.returncode, {f.name: f.read_bytes() for f in (h[a] / '.council/state').glob('*')}))
        n += 1; ok += c[0] == c[1]
        if c[0] != c[1]: print('FARK', ad, x, k.stat().st_size, [len(z[0]) for z in c], [z[1] for z in c])
print(f'{i + 1} gerçek kayıt, {n} olay, aynı {ok}; en büyük kayıt {K[0].stat().st_size >> 20}-{K[3].stat().st_size >> 20} MB')
for ad in ('SessionStart', 'UserPromptSubmit', 'PreToolUse', 'Stop'):
    p, b = S[ad, 'p'], S[ad, 'b']; print(f'  {ad:17} Python ortanca {st.median(p) * 1000:.0f} en uzun {max(p) * 1000:.0f} ms · Blood {st.median(b) * 1000:.0f} en uzun {max(b) * 1000:.0f} ms')
shutil.rmtree(T)
