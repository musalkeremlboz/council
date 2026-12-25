import assert from "node:assert/strict";
import test from "node:test";
import { ay, ek, kalanGun, sozler } from "../../site/widget/metin.js";

const an = new Date(2026, 11, 25, 11, 38, 12);

test("clock: hour, the share of the minute, date", () => {
  const s = sozler("saat", an);
  assert.equal(s.sayi, "11:38");
  assert.ok(Math.abs(s.pay - 12 / 59) < 1e-9);
  assert.match(s.alt, /25 Aralık/);
});

test("countdown: days, today, past, bad or missing date, long name", () => {
  assert.equal(kalanGun(an, "2027-01-16"), 22);
  assert.equal(kalanGun(an, "2026-12-25"), 0);
  assert.equal(kalanGun(an, "2026-02-31"), null);
  assert.equal(kalanGun(an, undefined), null);
  const son = (tarih, ad = "Tatil") => sozler("geri-sayim", an, { tarih, ad });
  assert.deepEqual(son("2027-01-16"), { ust: "Tatil", sayi: "22", alt: "gün kaldı" });
  assert.deepEqual([son("2026-12-25").sayi, son("2026-12-25").alt], ["", "Bugün"]);
  assert.equal(son("2026-12-24").alt, "Geçti");
  assert.match(son("bozuk").alt, /Tarih yok/);
  assert.equal(son("2030-01-01", "x".repeat(99)).ust.length, 40);
  assert.equal(sozler("geri-sayim", an, { tarih: "2030-01-01" }).ust, "");
});

test("moon and year", () => {
  const dolu = ay(new Date(Date.UTC(2026, 11, 24, 1, 28)));
  assert.equal(dolu.ad, "Dolunay");
  assert.ok(Math.abs(dolu.pay - 0.5) < 0.04);
  assert.equal(sozler("yil", an).alt, "2026 yılının %98'i bitti");
  assert.ok(sozler("yil", an).pay > 0.98 && sozler("yil", an).pay < 0.99);
  assert.deepEqual([98, 99, 90, 40, 100, 3, 6].map(ek), ["i", "u", "ı", "ı", "ü", "ü", "sı"]);
});

test("phone summary: everything in one box", () => {
  const son = (secim) => sozler("telefon", an, secim).satirlar;
  assert.deepEqual(son({ tarih: "2027-01-16", ad: "Güz finalleri" }), [["Güz finalleri", "22 gün"], ["Yılın geçen kısmı", "%98"]]);
  assert.equal(son({}).length, 1);                       // no date, no countdown line
  assert.equal(son({ tarih: "2026-12-24" }).length, 1);  // past
  assert.equal(son({ tarih: "2026-12-25" })[0][1], "bugün");
  assert.match(sozler("telefon", an).alt, /25 Aralık.* · /);
});

test("a click shows the second text", () => {
  const son = (w) => sozler(w, an, { tarih: "2027-01-16", ad: "Tatil", ters: true }).alt;
  assert.equal(son("yil"), "Yeni yıla 7 gün");
  assert.match(son("geri-sayim"), /16 Ocak/);
  assert.equal(son("saat"), "Yılın 359. günü");
  assert.match(son("ay"), /dolunay/i);
});
