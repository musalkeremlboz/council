import assert from "node:assert/strict";
import test from "node:test";
import { ay, cubuk, ek, gezegen, gokyuzu, isilti, kalanGun, karistir, kayan, parcalar, rakamlar, satir } from "../../site/widget/widget.js";

const an = new Date(2026, 11, 25, 11, 38, 12);

test("clock: digits, seconds bar, date", () => {
  const [saat, saniye, tarih] = parcalar("saat", an);
  assert.equal(saat[1], rakamlar("11:38"));
  assert.equal(new Set(saat[1].split("\n").map((s) => s.length)).size, 1);
  assert.equal(saniye[1], "[##............] 12");
  assert.match(tarih[1], /25 Aralık/);
});

test("countdown: days, today, past, bad or missing date, long name", () => {
  assert.equal(kalanGun(an, "2027-01-16"), 22);
  assert.equal(kalanGun(an, "2026-12-25"), 0);
  assert.equal(kalanGun(an, "2026-02-31"), null);
  assert.equal(kalanGun(an, undefined), null);
  const son = (tarih, ad = "Tatil") => parcalar("geri-sayim", an, { tarih, ad }).at(-1)[1];
  assert.equal(son("2027-01-16"), "gün kaldı");
  assert.equal(son("2026-12-25"), "Bugün");
  assert.equal(son("2026-12-24"), "Geçti");
  assert.match(son("bozuk"), /Tarih yok/);
  assert.equal(parcalar("geri-sayim", an, { tarih: "2030-01-01", ad: "x".repeat(99) })[0][1].length, 40);
  assert.equal(parcalar("geri-sayim", an, { tarih: "2030-01-01" }).length, 2);   // no name, no empty line
});

test("moon, year bar and planet", () => {
  assert.equal(ay(new Date(Date.UTC(2026, 11, 24, 1, 28))).ad, "Dolunay");
  assert.equal(cubuk(1, 4), "[####]");
  assert.equal(cubuk(0, 4), "[....]");
  assert.match(parcalar("yil", an)[1][1], /2026 yılının %98'i bitti/);
  const satirlar = gezegen(3, 60, 12).split("\n");
  assert.equal(satirlar.length, 12);
  assert.ok(satirlar.every((s) => s.length === 60));
  const koyuluk = (acik) => (gezegen(3, 60, 12, acik).split("\n")[3].match(/[#%@]/g) || []).length;
  assert.ok(koyuluk(false) > koyuluk(true));   // the lit side is dense on a dark page, sparse on a light one
});

test("phone summary: everything in one box, lines of equal length", () => {
  const son = (secim) => parcalar("telefon", an, secim).at(-1)[1].split("\n");
  const [final, yilSatiri] = son({ tarih: "2027-01-16", ad: "Güz finalleri" });
  assert.match(final, /^Güz finalleri \.+ 22 gün$/);
  assert.match(yilSatiri, /^Yılın geçen kısmı \.+ %98$/);
  assert.ok([final, yilSatiri].every((s) => s.length === 30));
  assert.equal(satir("x".repeat(99), "22 gün").length, 30);
  assert.equal(son({}).length, 1);                       // no date, no countdown line
  assert.equal(son({ tarih: "2026-12-24" }).length, 1);  // past
  assert.match(son({ tarih: "2026-12-25" })[0], /bugün$/);
  assert.match(parcalar("telefon", an)[2][1], /25 Aralık.* · /);
});

test("moving parts keep the drawing's size", () => {
  const boyut = (s) => s.split("\n").map((x) => x.length).join();
  const cizim = rakamlar("11:38");
  assert.notEqual(isilti(cizim, 2), cizim);
  assert.equal(isilti(cizim, 99), cizim);
  assert.equal(karistir(cizim, 0), cizim);
  for (const yeni of [isilti(cizim, 2), karistir(cizim, 1), rakamlar("11:38", false), kayan(cizim, 9, 2, 6), kayan(cizim, 9, 2, 15), kayan(cizim, -5, 90, 14)]) assert.equal(boyut(yeni), boyut(cizim));
  assert.equal(karistir("a b\nc", 1).replace(/\S/g, "x"), "x x\nx");
  const gok = gokyuzu(ay(an).cizim, 61, 0).split("\n");
  assert.ok(gok.length === 9 && gok.every((s) => s.length === 61));
  assert.ok(gokyuzu(ay(an).cizim, 10, 0).split("\n").every((s) => s.length === 19));   // a narrow box keeps the whole moon
});

test("a click: second text, and a move that ends where it began", () => {
  const son = (w, secim) => parcalar(w, an, { tarih: "2027-01-16", ad: "Tatil", ...secim }).at(-1)[1];
  assert.equal(son("yil", { ters: true }), "Yeni yıla 7 gün");
  assert.match(son("geri-sayim", { ters: true }), /16 Ocak/);
  assert.match(son("saat", { ters: true }), /^Yılın 359\. günü$/);
  assert.match(son("ay", { ters: true }), /dolunay/i);
  assert.match(son("yil", { oran: 0 }), /%0'ı/);
  assert.deepEqual(parcalar("ay", an, { oran: 1 }), parcalar("ay", an));
  assert.equal(parcalar("geri-sayim", an, { tarih: "2027-01-16", oran: 0.5 })[0][1], rakamlar("11"));
  assert.deepEqual([98, 99, 90, 40, 100, 3, 6].map(ek), ["i", "u", "ı", "ı", "ü", "ü", "sı"]);
});
