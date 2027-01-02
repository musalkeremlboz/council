"""Köprü denemesinin iki hâlini derler: program (dinle) ve kütüphane. Geçici kopyaya bilerek çöken üç iş ekler:
cok (dizi dışına erişim), yigin (sonsuz iç içe çağrı), takil (sonsuz döngü). hazirla.py KLASÖR"""
import os, pathlib, shutil, subprocess, sys
B = pathlib.Path(__file__).resolve().parent; T = pathlib.Path(sys.argv[1]).resolve(); k = T / 'kaynak'; shutil.rmtree(k, ignore_errors=True)
for x in ('arama', 'saklama', 'program'): shutil.copytree(B.parents[1] / x, k / x)
(k / 'workspace.blood').write_text('Workspace { members: ["arama", "program", "saklama"] }\n')
f = k / 'arama/istek.blood'; m = f.read_text(); yer = '        _ => return false,\n'; assert m.count(yer) == 1
f.write_text(m.replace(yer, '''        "cok" => o.push_str("${d.sira[d.sira.len() + i.kac]}"),
        "yigin" => o.push_str("${derin(i.kac)}"),
        "takil" => { while o.len() < 1 { let _ = i.kac.black_box() } },
''' + yer) + '''
priv fn derin(n: u64) -> u64 { if n.black_box() == std.u64.MAX { 0 } else { derin(n + 1).black_box() + 1 } }
''')
E = os.environ.get('BLOOD', 'blood'); so = 'kopru.dylib' if sys.platform == 'darwin' else 'kopru.so'
subprocess.run([E, 'build', '--release', '-o', str(T / 'program')], cwd=k / 'program', check=True)
# kütüphane yalnız aramadır: aynı kod, dışa açılan üç işlevle
shutil.copy(B / 'kutuphane.blood', k / 'arama'); p = k / 'arama/package.blood'
p.write_text(p.read_text().replace('    caps: [.Fs]\n', '    ffi: Ffi { symbols: ["kopru_ac", "kopru_sor", "kopru_al"] }\n'))
(k / 'workspace.blood').write_text('Workspace { members: ["arama"] }\n')
subprocess.run([E, 'build', '--release', '--emit', 'cdylib', '--emit-header', str(T / 'kopru.h'), '-o', str(T / so)], cwd=k / 'arama', check=True)
