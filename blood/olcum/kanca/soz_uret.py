"""kanca/sozler.blood dosyasını kullanılan hook.py içindeki sözlerden üretir: soz_uret.py hook.py > ../../kanca/sozler.blood"""
import importlib.util, sys
sys.dont_write_bytecode = True
s = importlib.util.spec_from_file_location("hook", sys.argv[1]); h = importlib.util.module_from_spec(s); sys.modules["hook"] = h; s.loader.exec_module(h)
def y(t):
    assert "$" not in t
    return '"' + t.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
bir, iki = h.FOLDER_BLOCK.split("{model}")
soru = h.review_question("\x01", []); a, z = soru.split("\x01"); b, c = z.split("Each save returns", 1); c = "Each save returns" + c
k = h.review_question("\x01", ["\x02"]).split("\x01")[1]; k = k[len(b):-len(c)]; k1, k2 = k.split("\x02")
print("/// hook.py içindeki sözler. Elle yazılmadı, olcum/kanca/soz_uret.py üretir.\nnamespace kanca\n")
for ad, t in [("DEVIR", h.DELEGATION_BLOCK), ("KLASOR_1", bir), ("KLASOR_2", iki), ("EV_SAHIBI", h.HOST_BLOCK_NOTE), ("YINE_ACILDI", h.RESUMED), ("ISCIYE", h.WORKER_NOTE), ("GOSTERILDI", h.SHOWN), ("SORU_1", a), ("SORU_2", b), ("SORU_3", k1), ("SORU_4", k2), ("SORU_5", c)]:
    print(f"pub const {ad}: str = {y(t)}")
