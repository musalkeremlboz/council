// Pure view models of the table and the booklet.
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  KOLTUK_EN_COK, YARDIMCI_EN_COK, masaModeli, degisimler, defterModeli, yapraklar, guvenliBaglanti, soruDaha, projeDaha,
} from "../../pano/kaynak/js/model.js";
import { ornekVeri } from "../../pano/kaynak/js/ornek.js";

const SIMDI = 1800000000;
const canli = (o = {}) => ({
  paper: "0a1b2c3d4e5f6071", family: "claude", agent: "claude", kind: "write", state: "working", topic: "Raf sayfası",
  since: SIMDI - 720, touched: SIMDI - 3, question: "", asked: 0, helpers: [], ...o,
});
const proje = (slug, o = {}) => ({
  slug, name: slug.toUpperCase(), summary: "özet", stages: ["Fikir", "Yapım", "Yayın"], current: 1, papers: 3,
  changed: SIMDI - 100, live: [], ...o,
});
const tablo = (projects, archive = []) => ({ mark: "1.a", changed: true, now: SIMDI, projects, archive });

test("seats: at most eight, the rest listed", () => {
  assert.equal(KOLTUK_EN_COK, 8);
  assert.equal(YARDIMCI_EN_COK, 3);
  const m = masaModeli(tablo(Array.from({ length: 9 }, (_, i) => proje(`p${i + 1}`))), SIMDI);
  assert.equal(m.koltuklar.length, 8);
  assert.deepEqual(m.fazla, [{ slug: "p9", name: "P9" }]);
  assert.deepEqual(m.koltuklar.map((k) => k.slug), ["p1", "p2", "p3", "p4", "p5", "p6", "p7", "p8"]);
});

test("day line counts working and waiting", () => {
  const m = masaModeli(tablo([
    proje("a", { live: [canli()] }),
    proje("b", { live: [canli({ paper: "b", state: "waiting", question: "S?", asked: SIMDI - 60 })] }),
  ]), SIMDI);
  assert.equal(m.gun.satir, "bir ajan çalışıyor, bir soru seni bekliyor");
  assert.match(m.gun.tarih, /^\d{1,2} \S+ \S+$/);
  assert.equal(m.calisanVar, true);
  assert.equal(masaModeli(tablo([]), SIMDI).gun.satir, "masada kimse çalışmıyor");
  assert.equal(masaModeli(tablo([]), SIMDI).calisanVar, false);
});

test("questions: oldest first, others marked", () => {
  const m = masaModeli(tablo([
    proje("a", { live: [canli({ paper: "a1", state: "waiting", question: "Yeni soru", asked: SIMDI - 100 })] }),
    proje("b", { live: [canli({ paper: "b1", state: "waiting", question: "Eski soru", asked: SIMDI - 900 })] }),
  ]), SIMDI);
  assert.equal(m.sorular.length, 2);
  assert.ok(m.sorular[0].asked < m.sorular[1].asked);
  assert.equal(m.sorular[0].metin, "Eski soru");
  assert.equal(m.sorular[0].slug, "b");
  assert.equal(m.sorular[0].proje, "B");
  const a = m.koltuklar.find((k) => k.slug === "a").ajanlar[0];
  const b = m.koltuklar.find((k) => k.slug === "b").ajanlar[0];
  assert.equal(a.soruyor, true);
  assert.equal(b.soruyor, false);
  assert.equal(soruDaha(1), "bir soru daha");
  assert.equal(soruDaha(2), "iki soru daha");
  assert.equal(soruDaha(12), "on iki soru daha");
  assert.equal(projeDaha(1), "ve bir proje daha");
  assert.equal(projeDaha(3), "ve üç proje daha");
});

test("waiting since from asked, not touched", () => {
  const m = masaModeli(tablo([proje("a", { live: [canli({ state: "waiting", question: "Q", asked: SIMDI - 1200, touched: SIMDI - 5 })] })]), SIMDI);
  assert.equal(m.sorular[0].ne, "yanıtını bekliyor, yirmi dakikadır");
  assert.equal(m.sorular[0].kim, "Claude");
});

test("agent line and words", () => {
  const m = masaModeli(tablo([proje("a", { live: [canli({ family: "gemini", agent: "gemini" })] })]), SIMDI);
  const aj = m.koltuklar[0].ajanlar[0];
  assert.equal(aj.ne, "Gemini · on iki dakikadır");
  assert.equal(aj.soz, "yazıyor");
  assert.equal(aj.kim, "Gemini");
  assert.equal(aj.aile, "gemini");
  assert.equal(aj.konu, "Raf sayfası");
  assert.equal(aj.kagit, "0a1b2c3d4e5f6071");
});

test("stopped agent line", () => {
  const m = masaModeli(tablo([proje("a", { live: [canli({ state: "stopped", kind: "stopped", touched: SIMDI - 600 })] })]), SIMDI);
  const aj = m.koltuklar[0].ajanlar[0];
  assert.equal(aj.ne, "durdu · on dakikadır");
  assert.equal(aj.hareket, "yok");
  assert.equal(m.calisanVar, false);
});

test("helpers: three drawn, the rest in words", () => {
  const m = (n) => masaModeli(tablo([proje("a", { live: [canli({ helpers: Array(n).fill("gemini") })] })]), SIMDI).koltuklar[0].ajanlar[0];
  assert.equal(m(5).yardimcilar.length, 3);
  assert.equal(m(5).yardimciFazla, "ve iki yardımcı");
  assert.equal(m(4).yardimciFazla, "ve bir yardımcı");
  assert.equal(m(3).yardimciFazla, "");
  assert.equal(m(0).yardimcilar.length, 0);
});

test("no stages: calm ring and sentence", () => {
  const m = masaModeli(tablo([proje("a", { stages: [], current: null, changed: SIMDI - 3 * 86400 })]), SIMDI);
  assert.equal(m.koltuklar[0].asama, null);
  assert.equal(m.koltuklar[0].sakin, "sessiz · son iş üç gün önce");
  const k = masaModeli(tablo([proje("a", { stages: ["A", "B"], current: null })]), SIMDI).koltuklar[0];
  assert.equal(k.asama, null);
  assert.ok(k.sakin);
  assert.equal(masaModeli(tablo([proje("a")]), SIMDI).koltuklar[0].sakin, null);
});

test("stage arcs", () => {
  const k = masaModeli(tablo([proje("a", { stages: ["Bir", "İki", "Üç", "Dört"], current: 1 })]), SIMDI).koltuklar[0];
  assert.deepEqual(k.asama.parcalar.map((p) => p.durum), ["bitti", "simdi", "sirada", "sirada"]);
  assert.equal(k.asama.parcalar[0].a0, -85);
  assert.equal(k.asama.parcalar[0].a1, -85 + 80);
  assert.equal(k.asama.parcalar[1].a0, 5);
  assert.equal(k.asama.ad, "İki");
  assert.equal(k.sakin, null);
  assert.equal(k.sayi, 3);
  const bir = masaModeli(tablo([proje("a", { stages: ["Tek"], current: 0 })]), SIMDI).koltuklar[0].asama;
  assert.equal(bir.parcalar.length, 1);
  const on = masaModeli(tablo([proje("a", { stages: Array.from({ length: 12 }, (_, i) => `A${i}`), current: 11 })]), SIMDI).koltuklar[0].asama;
  assert.equal(on.parcalar.length, 12);
  assert.equal(on.parcalar[11].durum, "simdi");
});

test("motion by kind", () => {
  const h = (kind, state = "working") => masaModeli(tablo([proje("a", { live: [canli({ kind, state })] })]), SIMDI).koltuklar[0].ajanlar[0].hareket;
  assert.equal(h("write"), "yaz");
  assert.equal(h("draw"), "yaz");
  assert.equal(h("read"), "tara");
  assert.equal(h("search"), "tara");
  assert.equal(h("run"), "don");
  assert.equal(h("test"), "don");
  assert.equal(h("delegate"), "don");
  assert.equal(h("think"), "dusun");
  assert.equal(h("stopped", "stopped"), "yok");
  assert.equal(h("think", "waiting"), "yok");
});

test("hostile text stays text", () => {
  const m = masaModeli(tablo([proje("a", { name: "<img onerror=x>", live: [canli({ topic: "<b>x</b>" })] })]), SIMDI);
  assert.equal(m.koltuklar[0].ajanlar[0].konu, "<b>x</b>");
  assert.equal(m.koltuklar[0].ad, "<img onerror=x>");
});

test("first model has no events", () => {
  const yeni = masaModeli(tablo([proje("a", { live: [canli()] })]), SIMDI);
  assert.deepEqual(degisimler(null, yeni), []);
});

test("filed paper is an event", () => {
  const eski = masaModeli(tablo([proje("a", { papers: 5, live: [canli({ paper: "p1" })] })]), SIMDI);
  const yeni = masaModeli(tablo([proje("a", { papers: 6, live: [canli({ paper: "p2" })] })]), SIMDI);
  assert.deepEqual(degisimler(eski, yeni), [{ tur: "dosyalandi", slug: "a", kagit: "p1" }, { tur: "yeni", slug: "a", kagit: "p2" }]);
});

test("a dropped paper without growth is not filed", () => {
  const eski = masaModeli(tablo([proje("a", { papers: 5, live: [canli({ paper: "p1" })] })]), SIMDI);
  const yeni = masaModeli(tablo([proje("a", { papers: 5, live: [] })]), SIMDI);
  assert.deepEqual(degisimler(eski, yeni), []);
});

test("same paper, other motion is an event", () => {
  const eski = masaModeli(tablo([proje("a", { live: [canli({ kind: "write" })] })]), SIMDI);
  const ayni = masaModeli(tablo([proje("a", { live: [canli({ kind: "write" })] })]), SIMDI);
  const yeni = masaModeli(tablo([proje("a", { live: [canli({ kind: "read" })] })]), SIMDI);
  assert.deepEqual(degisimler(eski, ayni), []);
  assert.deepEqual(degisimler(eski, yeni), [{ tur: "is", slug: "a", kagit: "0a1b2c3d4e5f6071", hareket: "tara" }]);
});

const kagit = (id, o = {}) => ({
  id, title: "Başlık", sentence: "Cümle.", layout: "side", proofs: [], finished: SIMDI - 3600, family: "claude", agent: "claude",
  try_link: "", try_text: "", ...o,
});
const sayfa = (o = {}) => ({
  project: { slug: "a", name: "Kitaplık", summary: "Evdeki kitaplar.", stages: ["Fikir", "Yapım", "Yayın"], current: 1,
    tasks: [{ text: "Bir", state: "done" }, { text: "İki", state: "doing" }, { text: "Üç", state: "todo" }],
    updated: SIMDI, workers: { claude: { papers: 9, helps: 2 }, gemini: { papers: 3, helps: 0 } } },
  live: [], papers: [kagit("k1"), kagit("k2"), kagit("k3")], ...o,
});

test("booklet: numbers count down from the total", () => {
  const koltuk = masaModeli(tablo([proje("a", { papers: 12 })]), SIMDI).koltuklar[0];
  const d = defterModeli(sayfa(), koltuk, SIMDI);
  assert.deepEqual(d.kagitlar.map((k) => k.no), [12, 11, 10]);
  assert.match(d.kagitlar[0].ust, /^Kâğıt 12 · (bugün|dün) \S+$/);
  assert.deepEqual(defterModeli(sayfa(), null, SIMDI).kagitlar.map((k) => k.no), [3, 2, 1]);
  assert.equal(d.ad, "Kitaplık");
  assert.equal(d.tanim, "Evdeki kitaplar.");
});

test("booklet: try link only https", () => {
  const d = defterModeli(sayfa({ papers: [
    kagit("k1", { try_link: "javascript:alert(1)", try_text: "x" }),
    kagit("k2", { try_link: "https://ornek.test/a", try_text: "Aç" }),
    kagit("k3", { try_link: "https://ornek.test/a", try_text: "" }),
  ] }), null, SIMDI);
  assert.equal(d.kagitlar[0].dene, null);
  assert.deepEqual(d.kagitlar[1].dene, { metin: "Aç", adres: "https://ornek.test/a" });
  assert.equal(d.kagitlar[2].dene.metin, "Kendin dene");
  assert.equal(guvenliBaglanti("http://a.test"), null);
  assert.equal(guvenliBaglanti("https://"), null);
  assert.equal(guvenliBaglanti(42), null);
  assert.equal(guvenliBaglanti(undefined), null);
  assert.equal(guvenliBaglanti("https://ornek.test/x?a=1"), "https://ornek.test/x?a=1");
});

test("booklet: finished line and proofs", () => {
  const t = new Date(2026, 11, 11, 12).getTime() / 1000;
  const d = defterModeli(sayfa({ papers: [kagit("k1", { finished: t, layout: "options", proofs: [{ image: "9f8e7d6c5b4a3921", text: "t", caption: "c", mark: null, chosen: true }, { image: null, text: "", caption: "" }] })] }), null, t + 10);
  assert.equal(d.kagitlar[0].bitti, "Claude · 11 Aralık");
  assert.equal(d.kagitlar[0].duzen, "options");
  assert.deepEqual(d.kagitlar[0].kanitlar[0], { image: "9f8e7d6c5b4a3921", text: "t", caption: "c", mark: null, chosen: true });
  assert.equal(d.kagitlar[0].kanitlar[1].image, null);
  assert.equal(d.kagitlar[0].kanitlar[1].chosen, false);
  assert.equal(defterModeli(sayfa({ papers: [kagit("k1", { layout: "weird" })] }), null, SIMDI).kagitlar[0].duzen, "side");
});

test("booklet: summary", () => {
  const d = defterModeli(sayfa({ live: [canli()] }), null, SIMDI);
  assert.deepEqual(d.ozet.asamalar, [{ ad: "Fikir", durum: "bitti" }, { ad: "Yapım", durum: "simdi" }, { ad: "Yayın", durum: "sirada" }]);
  assert.deepEqual(d.ozet.isler.map((i) => i.durum), ["bitti", "yapiliyor", "sirada"]);
  assert.equal(d.ozet.masada.length, 1);
  assert.equal(d.ozet.masada[0].soz, "yazıyor");
  const bos = defterModeli(sayfa({ project: { ...sayfa().project, stages: [], current: null, tasks: [], workers: {} }, papers: [] }), null, SIMDI);
  assert.equal(bos.ozet.asamalar, null);
  assert.deepEqual(bos.ozet.isler, []);
  assert.deepEqual(bos.ozet.kimler, []);
  assert.deepEqual(bos.kagitlar, []);
});

test("booklet: workers ratio", () => {
  const { kimler } = defterModeli(sayfa(), null, SIMDI).ozet;
  assert.equal(kimler[0].aile, "claude");
  assert.equal(kimler[0].kim, "Claude");
  assert.equal(kimler[0].kagit, 9);
  assert.equal(kimler[0].yardim, 2);
  assert.equal(kimler[0].oran, 1);
  assert.ok(Math.abs(kimler[1].oran - 1 / 3) < 1e-9);
});

test("spreads", () => {
  assert.deepEqual(yapraklar(5, true), [[0, 1], [2, 3], [4]]);
  assert.deepEqual(yapraklar(3, false), [[0], [1], [2]]);
  assert.deepEqual(yapraklar(0, true), []);
  assert.deepEqual(yapraklar(4, true), [[0, 1], [2, 3]]);
});

test("the sample payloads feed the models", () => {
  const o = ornekVeri();
  const t = o.anlik("");
  const m = masaModeli(t, t.now);
  assert.equal(m.koltuklar.length, 4);
  assert.equal(m.arsiv.length, 4);
  assert.equal(m.sorular.length, 1);
  assert.equal(m.koltuklar[0].slug, "firin");
  assert.equal(m.calisanVar, true);
  const kit = m.koltuklar.find((k) => k.slug === "kitaplik");
  const d = defterModeli(o.sayfa("kitaplik"), kit, t.now);
  assert.equal(d.kagitlar.length, 3);
  assert.equal(d.kagitlar[0].no, kit.sayi);
  const butce = m.koltuklar.find((k) => k.slug === "butce");
  assert.equal(butce.asama, null);
  assert.match(butce.sakin, /^sessiz · son iş /);
});
