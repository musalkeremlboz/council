// The drawing kit and the table: string-level checks, no DOM.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  maskotSvg, kagitSvg, asamaSvg, kagitlarSvg, korHalka, yolSvg, amblemSvg,
} from "../../pano/kaynak/js/cizim.js";
import {
  koltukHtml, soruHtml, ajanHtml, arsivModeli, tahtaSvg, masaKur,
} from "../../pano/kaynak/js/masa.js";
import { masaModeli, defterModeli } from "../../pano/kaynak/js/model.js";
import { ozetHtml, kagitHtml, defterKur } from "../../pano/kaynak/js/defter.js";
import { siraSozu, METIN } from "../../pano/kaynak/js/metin.js";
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

test("a seat is one unit holding ring, folder, agents and papers", () => {
  const h = koltukHtml(koltuk({ ajanlar: [ajan(), ajan({ kagit: "1a2b3c4d5e6f7081", aile: "gemini", kim: "Gemini", hareket: "tara" })] }));
  assert.equal((h.match(/class="koltuk birim"/g) ?? []).length, 1);
  const tut = h.slice(h.indexOf('class="birim__tut"'), h.indexOf('class="is"'));
  assert.ok(tut.includes('class="asama"') && tut.includes('class="klasor '));
  const is = h.slice(h.indexOf('class="is"'));
  assert.equal((is.match(/<button class="kagit"/g) ?? []).length, 2);
  assert.equal((is.match(/<div class="ajan"/g) ?? []).length, 2);
  assert.ok(!h.slice(0, h.indexOf('class="is"')).includes('class="kagit"'));
});

test("board drawing: ember only with a line", () => {
  const yok = tahtaSvg({ W: 1280, H: 744, ip: null });
  assert.ok(!yok.includes("--kor"));
  assert.ok(yok.includes('class="kenar"'));
  assert.ok(yok.includes('class="rehber"'));
  const var_ = tahtaSvg({ W: 1280, H: 744, ip: { x1: 640, y1: 120, x2: 300, y2: 400 } });
  assert.equal((var_.match(/var\(--kor\)/g) ?? []).length, 1);
  assert.match(var_, /<line class="ip" style="stroke:var\(--kor\)" x1="640"/);
});

test("the reset and carry words come from METIN", () => {
  assert.equal(METIN.masa.duzenSifirla, "düzeni sıfırla");
  assert.equal(METIN.masa.tasiIpucu, "Taşımak için tut ve çek; klavyede Alt ve oklar");
});

test("masaKur is exported and needs a document", () => {
  assert.equal(typeof masaKur, "function");
});

// ---------- The booklet ----------
const sayfaVerisi = (o = {}) => ({
  project: {
    name: "Kitaplık", summary: "Evdeki kitaplar", stages: ["Fikir", "Yapım", "Deneme"], current: 1,
    tasks: [{ text: "Raf listesi", state: "done" }, { text: "Arama kutusu", state: "doing" }, { text: "Bildirim", state: "todo" }],
    workers: { claude: { papers: 4, helps: 2 }, gemini: { papers: 1, helps: 0 } }, ...o.project,
  },
  live: o.live ?? [],
  papers: o.papers ?? [],
});
const kagitVeri = (o = {}) => ({
  id: "0a1b2c3d4e5f6071", title: "Raf listesi hazır", sentence: "Üç adım çalışıyor.", layout: "side", proofs: [],
  finished: SIMDI - 3600, family: "claude", agent: "claude", try_link: "", try_text: "", ...o,
});
const dm = (veri) => defterModeli(veri, { sayi: 12 }, SIMDI);
const kanitV = (o = {}) => ({ image: "9f8e7d6c5b4a3921", text: "", caption: "", mark: null, chosen: false, ...o });

test("summary escapes and lists tasks", () => {
  const m = dm(sayfaVerisi({ project: { name: "<img onerror=x>", summary: "<b>t</b>", tasks: [{ text: "<x>", state: "todo" }, { text: "Bitmiş", state: "done" }, { text: "Süren", state: "doing" }] } }));
  const h = ozetHtml(m);
  assert.ok(h.includes("&lt;x&gt;") && !h.includes("<x>"));
  assert.ok(!h.includes("<img") && !h.includes("<b>t"));
  assert.match(h, /<s>Bitmiş<\/s>/);
  assert.ok(h.includes("yapılıyor"));
  assert.ok(h.includes("Neredeyiz") && h.includes("Şu an masada") && h.includes("Kalan işler") && h.includes("Kim çalıştı"));
  assert.ok(h.includes("yardımcı olarak iki kez"));
  assert.ok(h.includes("4</span>") || h.includes("4 kâğıt"));
  assert.ok(h.includes("c-serit"));
});

test("summary without stages or tasks", () => {
  const m = dm(sayfaVerisi({ project: { stages: [], current: null, tasks: [], workers: {} } }));
  const h = ozetHtml(m);
  assert.ok(h.includes("Bu projenin adımları yazılmadı"));
  assert.ok(h.includes("kalan iş yazılmadı"));
  assert.ok(h.includes("masada kimse yok"));
  assert.ok(!h.includes('class="yol"'));
  const dolu = ozetHtml(dm(sayfaVerisi()));
  assert.ok(dolu.includes('class="yol"') && !dolu.includes("kalan iş yazılmadı"));
});

test("summary: who is at the table now", () => {
  const live = [{ paper: "0a1b2c3d4e5f6071", family: "claude", agent: "claude", kind: "write", state: "working", topic: "Raf <sayfası>", since: SIMDI - 720, helpers: [] }];
  const h = ozetHtml(dm(sayfaVerisi({ live })));
  assert.ok(h.includes("Raf &lt;sayfası&gt;"));
  assert.ok(h.includes("yazıyor · on iki dakikadır"));
  assert.ok(h.includes("maskot"));
});

test("paper with side proofs and a mark", () => {
  const m = dm(sayfaVerisi({ papers: [kagitVeri({ proofs: [kanitV({ caption: "Birinci", mark: { x: 40, y: 80, w: 10, h: 10 } }), kanitV({ image: "9f8e7d6c5b4a3922", caption: "İkinci" })] })] }));
  const h = kagitHtml(m.kagitlar[0]);
  assert.equal((h.match(/data-kanit="/g) ?? []).length, 2);
  assert.ok(h.includes("Kâğıt 12") && h.includes(">kanıt<"));
  assert.match(h, /class="ekran__halka"[^>]*left:45%;top:85%;inline-size:10%/);
  assert.equal((h.match(/ekran__halka/g) ?? []).length, 1);
  assert.ok(h.includes("<figcaption>Birinci</figcaption>"));
  assert.ok(h.includes("Bitti"));
});

test("mark values are clamped and never break out", () => {
  const m = dm(sayfaVerisi({ papers: [kagitVeri({ proofs: [kanitV({ mark: { x: '5";x', y: 500, w: -3, h: 10 } })] })] }));
  const h = kagitHtml(m.kagitlar[0]);
  assert.ok(!h.includes('";x'));
});

test("steps: numbered frames", () => {
  const m = dm(sayfaVerisi({ papers: [kagitVeri({ layout: "steps", proofs: [kanitV({ caption: "Birinci" }), kanitV({ image: "9f8e7d6c5b4a3922", caption: "İkinci" }), kanitV({ image: "9f8e7d6c5b4a3923", caption: "Üçüncü" })] })] }));
  const h = kagitHtml(m.kagitlar[0]);
  assert.ok(h.includes('class="adimlar"'));
  assert.equal((h.match(/class="numara"/g) ?? []).length, 3);
});

test("options: chosen frame says seçildi", () => {
  const m = dm(sayfaVerisi({ papers: [kagitVeri({ layout: "options", proofs: [kanitV({ caption: "A" }), kanitV({ image: "9f8e7d6c5b4a3922", caption: "B", chosen: true }), kanitV({ image: "9f8e7d6c5b4a3923", caption: "C" })] })] }));
  const h = kagitHtml(m.kagitlar[0]);
  assert.equal((h.match(/seçildi/g) ?? []).length, 1);
  assert.ok(h.includes('class="secildi"'));
});

test("text-only proof is a frame with its text, escaped", () => {
  const m = dm(sayfaVerisi({ papers: [kagitVeri({ proofs: [kanitV({ image: null, text: "Eski <i>Gönder</i>" })] })] }));
  const h = kagitHtml(m.kagitlar[0]);
  assert.ok(h.includes("Eski &lt;i&gt;Gönder&lt;/i&gt;") && !h.includes("<i>"));
  assert.ok(!h.includes("data-kanit"));
});

test("no proofs: big sentence and the note", () => {
  const m = dm(sayfaVerisi({ papers: [kagitVeri()] }));
  const h = kagitHtml(m.kagitlar[0]);
  assert.ok(h.includes("bu işin görüntüsü yok"));
  assert.ok(h.includes("sayfa__cumle--b"));
  assert.ok(!h.includes("data-kanit"));
});

test("try link only when https", () => {
  const yok = kagitHtml(dm(sayfaVerisi({ papers: [kagitVeri({ try_link: "javascript:alert(1)" })] })).kagitlar[0]);
  assert.ok(!yok.includes("<a "));
  const var_ = kagitHtml(dm(sayfaVerisi({ papers: [kagitVeri({ try_link: "https://ornek.test/a", try_text: "Kendin dene: <aç>" })] })).kagitlar[0]);
  assert.ok(var_.includes('<a class="c-dugme" href="https://ornek.test/a" target="_blank" rel="noopener noreferrer"'));
  assert.ok(var_.includes("Kendin dene: &lt;aç&gt;"));
});

test("title and sentence of a paper are escaped", () => {
  const h = kagitHtml(dm(sayfaVerisi({ papers: [kagitVeri({ title: "<script>x</script>", sentence: "\"><svg onload=1>" })] })).kagitlar[0]);
  assert.ok(!h.includes("<script") && !h.includes("<svg onload"));
});

test("no ember on paper pages", () => {
  const h = kagitHtml(dm(sayfaVerisi({ papers: [kagitVeri({ try_link: "https://ornek.test/a", layout: "options", proofs: [kanitV({ chosen: true })] })] })).kagitlar[0]);
  assert.ok(!h.includes("--kor") && !h.includes("c-dugme--kor") && !h.includes("simdi-p"));
});

test("paper numbers never reach zero", () => {
  const m = defterModeli(sayfaVerisi({ papers: [kagitVeri(), kagitVeri(), kagitVeri()] }), { sayi: 1 }, SIMDI);
  assert.deepEqual(m.kagitlar.map((k) => k.no), [3, 2, 1]);
});

test("defterKur is exported and needs a document", () => {
  assert.equal(typeof defterKur, "function");
});

test("summary top line: name and the date", () => {
  const m = dm(sayfaVerisi());
  assert.match(m.tarih, /^\d{1,2} [A-ZÇĞİÖŞÜ][a-zçğıöşü]+$/);
  const h = ozetHtml(m);
  assert.ok(h.includes(`<span>${m.tarih}</span>`));
});

test("try link has noopener noreferrer", () => {
  const h = kagitHtml(dm(sayfaVerisi({ papers: [kagitVeri({ try_link: "https://ornek.test/a" })] })).kagitlar[0]);
  assert.ok(h.includes('rel="noopener noreferrer"'));
});

test("a stopped mascot has its eyes closed", () => {
  for (const aile of ["claude", "gemini", "diger"]) {
    const s = maskotSvg(aile, "dur");
    assert.ok(s.includes("goz-kapali"), aile);
    assert.ok(!s.includes('class="goz"'), aile);
  }
  assert.ok(maskotSvg("claude", "yaz").includes('class="goz"'));
});

test("a thinking mascot's C turns", () => {
  assert.ok(maskotSvg("gemini", "dusun").includes("dusun-c"));
});

test("motion css is continuous and has a still twin", async () => {
  const fs = await import("node:fs");
  const css = fs.readFileSync(new URL("../../pano/kaynak/pano.css", import.meta.url), "utf8");
  assert.match(css, /\.ajan\[data-hal="yaz"\] \.kol\s*\{[^}]*infinite/);
  assert.match(css, /\.dusun-c\s*\{[^}]*infinite/);
  const i = css.indexOf("@media (prefers-reduced-motion");
  const blok = css.slice(i, css.indexOf("\n}", i));
  assert.match(blok, /\.dusun-c[^{}]*\{[^}]*animation: none/);
  assert.match(blok, /\.kol[^{}]*\{[^}]*animation: none/);
});
