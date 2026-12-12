// The drawing kit and the table: string-level checks, no DOM.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  maskotSvg, kagitSvg, asamaSvg, kagitlarSvg, korHalka, yolSvg, amblemSvg,
} from "../../pano/kaynak/js/cizim.js";
import {
  koltukHtml, soruHtml, ajanHtml, arsivModeli, masaYerlesimi, planSvg, masaKur,
} from "../../pano/kaynak/js/masa.js";
import { masaModeli } from "../../pano/kaynak/js/model.js";
import { kip } from "../../pano/kaynak/js/geometri.js";
import { siraSozu } from "../../pano/kaynak/js/metin.js";
import { ornekVeri } from "../../pano/kaynak/js/ornek.js";

const SIMDI = 1800000000;
const ajan = (o = {}) => ({
  kagit: "0a1b2c3d4e5f6071", aile: "claude", kim: "Claude", soz: "yazıyor", hareket: "yaz", durum: "working", konu: "Raf sayfası",
  ne: "Claude · on iki dakikadır", soruyor: false, yardimcilar: [], yardimciFazla: "", ...o,
});
const koltuk = (o = {}) => ({
  slug: "kitaplik", ad: "Kitaplık", tanim: "Evdeki kitaplar", sayi: 12,
  asama: { parcalar: [
    { a0: -85, a1: -5, durum: "bitti" }, { a0: 5, a1: 85, durum: "bitti" }, { a0: 95, a1: 175, durum: "simdi" }, { a0: 185, a1: 265, durum: "sirada" },
  ], ad: "Yardımcıların bildirmesi" },
  sakin: null, ajanlar: [], ...o,
});

test("ordinal words", () => {
  assert.equal(siraSozu(1), "birincisi");
  assert.equal(siraSozu(4), "dördüncüsü");
  assert.equal(siraSozu(10), "onuncusu");
  assert.equal(siraSozu(12), "on ikincisi");
});

test("folder html escapes and shows stage and count", () => {
  const h = koltukHtml(koltuk({ ad: "<i>x</i>", tanim: "<b>t</b>" }));
  assert.ok(h.includes("&lt;i&gt;x&lt;/i&gt;"));
  assert.ok(!h.includes("<i>x"));
  assert.ok(h.includes("12</b> kâğıt"));
  assert.ok(h.includes("buradayız"));
  assert.ok(h.includes("Yardımcıların bildirmesi"));
  assert.match(h, /aria-label="Dört adımın üçüncüsü: Yardımcıların bildirmesi"/);
  assert.match(h, /aria-label="&lt;i&gt;x&lt;\/i&gt; defterini aç"/);
  assert.ok(h.includes('data-p="kitaplik"'));
});

test("hostile text never becomes markup anywhere in a seat", () => {
  const kotu = `"><img src=x onerror=alert(1)>`;
  const h = koltukHtml(koltuk({
    slug: kotu, ad: kotu, tanim: kotu, ajanlar: [ajan({ kagit: kotu, kim: kotu, konu: kotu, ne: kotu, soz: kotu, aile: kotu, yardimcilar: [kotu], yardimciFazla: kotu })],
  }));
  assert.ok(!/<img/i.test(h));
  assert.ok(!h.includes(kotu));
});

test("calm folder shows the calm sentence", () => {
  const h = koltukHtml(koltuk({ asama: null, sakin: "sessiz · son iş üç gün önce" }));
  assert.ok(h.includes("sessiz · son iş üç gün önce"));
  assert.ok(h.includes("klasor--sakin"));
  assert.ok(!h.includes("buradayız"));
  assert.equal((asamaSvg(null).match(/<circle/g) ?? []).length, 1);
});

test("question html", () => {
  const s = { slug: "firin", proje: "Fırın <sitesi>", metin: "Fotoğraf <b>hangisi</b>?", kim: "Claude", asked: 1, ne: "yanıtını bekliyor, yirmi dakikadır" };
  const h = soruHtml(s, 1);
  assert.ok(h.includes("SENİ BEKLEYEN SORU"));
  assert.ok(h.includes("FIRIN &lt;SİTESİ&gt;"));
  assert.ok(h.includes("Fotoğraf &lt;b&gt;hangisi&lt;/b&gt;?"));
  assert.ok(h.includes("bir soru daha"));
  assert.ok(h.includes("yanıtını bekliyor, yirmi dakikadır"));
  assert.ok(!soruHtml(s, 0).includes("soru daha"));
  assert.ok(soruHtml(s, 3).includes("üç soru daha"));
});

test("no question, no ember", () => {
  assert.equal(soruHtml(null, 0), "");
  assert.ok(!korHalka(0, "cizgi").includes("--kor"));
  assert.ok(korHalka(0, "kor").includes("var(--kor)"));
});

test("mascots per family and pose", () => {
  const gemini = maskotSvg("gemini", "yaz");
  assert.ok(gemini.includes("M30 12A22 22"));
  const claude = maskotSvg("claude", "yaz");
  assert.ok(claude.includes("kubbe-kes"));
  for (const aile of ["", "gpt", "<x>", "Claude", undefined]) {
    const diger = maskotSvg(aile, "yaz");
    assert.ok(!diger.includes("kubbe-kes") && !diger.includes("M30 12A22 22"), String(aile));
    assert.equal((diger.match(/class="goz"/g) ?? []).length, 2);
  }
  const count = (s) => (s.match(/<path/g) ?? []).length;
  for (const aile of ["claude", "gemini", "other"]) assert.equal(count(maskotSvg(aile, "dusun")), count(maskotSvg(aile, "yaz")) + 1, aile);
  assert.ok(maskotSvg("claude", "don").includes('class="don"'));
  assert.ok(!maskotSvg("claude", "yaz").includes('class="don"'));
  assert.ok(maskotSvg("claude", "yaz", 30).includes("30px"));
  assert.ok(maskotSvg("claude", "bekliyor").includes("M46 41H57V21"));
  assert.ok(!maskotSvg("claude", "dur").includes('class="kol"'));
});

test("one ember per screen in the table markup", () => {
  const m = masaModeli(ornekVeri().anlik(), SIMDI);
  assert.ok(m.koltuklar.length >= 4);
  for (const k of m.koltuklar) {
    const h = koltukHtml(k);
    assert.ok(!h.includes("--kor"), k.slug);
    for (const a of k.ajanlar) assert.ok(!ajanHtml(a).includes("--kor"));
  }
  assert.ok(!kagitSvg(2, { mercek: true }).includes("--kor"));
});

test("stage ring", () => {
  const parcalar = [
    { a0: -85, a1: -5, durum: "bitti" }, { a0: 5, a1: 85, durum: "simdi" }, { a0: 95, a1: 175, durum: "sirada" }, { a0: 185, a1: 265, durum: "sirada" },
  ];
  const s = asamaSvg(parcalar);
  assert.equal((s.match(/<path/g) ?? []).length, 4);
  for (const c of ["bitti-p", "simdi-p", "gelecek-p"]) assert.ok(s.includes(c), c);
  assert.ok(asamaSvg(null).includes("sakin-p"));
});

test("paper, folder edges, booklet ring, emblem", () => {
  const k = kagitSvg(3, {});
  assert.equal((k.match(/class="d yazili"/g) ?? []).length, 3);
  assert.equal((k.match(/class="d"/g) ?? []).length, 1);
  assert.equal((kagitSvg(0, { soluk: true }).match(/d soluk/g) ?? []).length, 4);
  assert.ok(kagitSvg(0, { soluk: true, mercek: true }).includes('class="mercek"'));
  assert.ok(!kagitSvg(2, {}).includes("mercek"));
  assert.equal((kagitlarSvg(3).match(/<path/g) ?? []).length, 3);
  assert.equal((kagitlarSvg(9).match(/<path/g) ?? []).length, 4);
  assert.equal((kagitlarSvg(0).match(/<path/g) ?? []).length, 0);
  assert.ok(amblemSvg().includes("amblem-kesik"));
});

test("booklet ring: current segment ember, long names split, one or twelve stages", () => {
  const bir = yolSvg([{ ad: "Yapım", durum: "simdi" }]);
  assert.equal((bir.match(/class="simdi-p"/g) ?? []).length, 1);
  assert.ok(bir.includes("buradayız"));
  const uzun = yolSvg([{ ad: "Hocalarla deneme", durum: "bitti" }, { ad: "<b>Yayın</b>", durum: "simdi" }, { ad: "Son", durum: "sirada" }]);
  assert.ok(uzun.includes("<tspan"));
  assert.ok(uzun.includes("&lt;b&gt;Yayın&lt;/b&gt;"));
  assert.ok(!uzun.includes("<b>"));
  assert.match(uzun, /aria-label="Üç adım: /);
  const on2 = yolSvg(Array.from({ length: 12 }, (_, i) => ({ ad: `Adım ${i}`, durum: i < 5 ? "bitti" : i === 5 ? "simdi" : "sirada" })));
  assert.equal((on2.match(/<path/g) ?? []).length, 12);
  assert.equal((on2.match(/--kor/g) ?? []).length, 0); // colour comes from the class, not from the markup
  assert.equal(yolSvg(null), "");
  assert.equal(yolSvg([]), "");
});

test("agent html: pose, ring, helpers", () => {
  const h = ajanHtml(ajan({ yardimcilar: ["gemini", "claude"], yardimciFazla: "ve bir yardımcı" }));
  assert.ok(h.includes('data-durum="calisiyor"'));
  assert.ok(h.includes("Claude</b>"));
  assert.ok(h.includes("yazıyor"));
  assert.ok(h.includes("ve bir yardımcı"));
  assert.equal((h.match(/class="maskot maskot--yar"/g) ?? []).length, 2);
  assert.ok(ajanHtml(ajan({ durum: "waiting", hareket: "yok", soz: "bekliyor" })).includes('data-durum="bekliyor"'));
  const durdu = ajanHtml(ajan({ durum: "stopped", hareket: "yok", soz: "durdu" }));
  assert.ok(!durdu.includes("c-durum"));
  assert.ok(ajanHtml(ajan({ hareket: "tara" })).includes('class="mercek"'));
});

test("archive: button, rings, list", () => {
  const a = Array.from({ length: 6 }, (_, i) => ({ slug: `eski-${i}`, name: `Eski ${i}` }));
  const m = arsivModeli(a, [{ slug: "p9", name: "P9" }]);
  assert.equal(m.dugme, "altı eski proje");
  assert.equal(m.halka, 4);
  assert.equal(m.baslik, "ve bir proje daha");
  assert.equal(m.liste.length, 7);
  assert.equal(arsivModeli([], [{ slug: "p", name: "P" }, { slug: "q", name: "Q" }, { slug: "r", name: "R" }]).dugme, "ve üç proje daha");
  assert.equal(arsivModeli([{ slug: "a", name: "A" }], []).dugme, "bir eski proje");
  assert.equal(arsivModeli([], []), null);
});

const kutular = (n, w = 272, h = 118) => Array.from({ length: n }, () => ({ w, h }));
const kesisir = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

test("layout: every card inside the table and none on another, in every layout", () => {
  const ekranlar = [[820, 1180], [1280, 800], [1920, 1080], [1000, 900], [960, 960], [700, 1000], [1280, 600]];
  let sinandi = 0;
  for (const [W, Hw] of ekranlar) {
    for (let n = 0; n <= 8; n++) {
      const mod = kip(W, Hw, n);
      if (mod === "dar") { assert.equal(masaYerlesimi({ W, H: Hw - 56, mod, kutular: kutular(n), ajanSayilari: [], soruSeat: -1 }).mod, "dar"); continue; }
      const y = masaYerlesimi({ W, H: Hw - 56, mod, kutular: kutular(n), ajanSayilari: Array(n).fill(2), soruSeat: n ? 0 : -1 });
      sinandi += 1;
      assert.equal(y.kutu.length, n);
      y.kutu.forEach((k, i) => {
        assert.ok(k.x >= 0 && k.x + k.w <= W, `${W}x${Hw} n=${n} card ${i} x=${k.x}`);
        assert.ok(k.y >= 0 && k.y + k.h <= y.H, `${W}x${Hw} n=${n} card ${i} y=${k.y} of ${y.H}`);
        for (let j = 0; j < i; j++) assert.ok(!kesisir(k, y.kutu[j]), `${W}x${Hw} n=${n} cards ${i}/${j} overlap`);
      });
      assert.equal(y.ajan.length, n);
      for (const liste of y.ajan) assert.equal(liste.length, 2);
    }
  }
  assert.ok(sinandi > 20);
});

test("layout: the question line ends at its seat, none without a question", () => {
  const a = masaYerlesimi({ W: 1280, H: 744, mod: "genis", kutular: kutular(4), ajanSayilari: [1, 1, 0, 0], soruSeat: 2 });
  assert.ok(a.soru.ip);
  assert.ok(Math.hypot(a.soru.ip.x2 - a.oturak[2].x, a.soru.ip.y2 - a.oturak[2].y) < 45);
  const b = masaYerlesimi({ W: 1280, H: 744, mod: "genis", kutular: kutular(4), ajanSayilari: [1, 1, 0, 0], soruSeat: -1 });
  assert.equal(b.soru.ip, null);
  assert.ok(!planSvg(b).includes("--kor"));
  assert.ok(planSvg(a).includes("var(--kor)"));
  assert.ok(a.bekleyen, "a waiting-agent spot on the line");
});

test("layout: a short window grows the table instead of cutting it", () => {
  const y = masaYerlesimi({ W: 820, H: 400, mod: "uzun", kutular: kutular(4), ajanSayilari: [0, 0, 0, 0], soruSeat: -1 });
  assert.ok(y.H >= 2 * y.R + 360 - 1);
});

test("masaKur is exported and needs a document", () => {
  assert.equal(typeof masaKur, "function");
});
