import assert from "node:assert/strict";
import test from "node:test";
import { ay, cubuk, gezegen, kalanGun, parcalar, rakamlar, satir } from "../../site/widget/widget.js";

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
