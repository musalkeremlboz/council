"""Köprü denemesinin iki hâlini derler: program (dinle) ve kütüphane. Aramanın geçici kopyasına bilerek çöken üç iş
ekler: cok (dizi dışına erişim), yigin (sonsuz iç içe çağrı), takil (sonsuz döngü). hazirla.py KLASÖR"""
import os, pathlib, shutil, subprocess, sys
B = pathlib.Path(__file__).resolve().parent; T = pathlib.Path(sys.argv[1]).resolve(); k = T / 'kaynak'; shutil.rmtree(k, ignore_errors=True)
shutil.copytree(B.parents[1] / 'arama', k); shutil.copy(B / 'kutuphane.blood', k)
f = k / 'main.blood'; m = f.read_text(); yer = '        _ => o.push_str("{\\"hata\\":\\"bilinmeyen iş\\"}"),\n'; assert m.count(yer) == 1
f.write_text(m.replace('priv fn Dizin.cevapla', 'pub fn Dizin.cevapla').replace(yer, '''        "cok" => o.push_str("${d.sira[d.sira.len() + i.kac]}"),
        "yigin" => o.push_str("${derin(i.kac)}"),
        "takil" => { while o.len() < 1 { let _ = i.kac.black_box() } },
''' + yer) + '''
priv fn derin(n: u64) -> u64 { if n.black_box() == std.u64.MAX { 0 } else { derin(n + 1).black_box() + 1 } }
''')
p = k / 'package.blood'; p.write_text(p.read_text().rstrip().removesuffix('}') + '    ffi: Ffi { symbols: ["kopru_ac", "kopru_sor", "kopru_al"] }\n}\n')
E = os.environ.get('BLOOD', 'blood'); so = 'kopru.dylib' if sys.platform == 'darwin' else 'kopru.so'
for a in (['-o', str(T / 'program')], ['--emit', 'cdylib', '--emit-header', str(T / 'kopru.h'), '-o', str(T / so)]): subprocess.run([E, 'build', '--release', *a], cwd=k, check=True)
