// Smoke test of the page source: every module loads, and the adapter names the one server and the two read tools.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync } from "node:fs";
import {
  METIN, sayiYazi, sure, sureDir, sureOnce, gunAdi, kisaTarih, kagitZamani, saat, isSozu, aileAdi, kimAdi, gunSatiri, kac,
} from "../../pano/kaynak/js/metin.js";

const t = (...a) => new Date(...a).getTime() / 1000;

const js = new URL("../../pano/kaynak/js/", import.meta.url);

test("every module of the page source loads", async () => {
  const adlar = readdirSync(js).filter((a) => a.endsWith(".js"));
  assert.equal(adlar.length, 10);
  for (const ad of adlar) await import(new URL(ad, js).href);
});

test("the adapter names the one server and the two read tools", async () => {
  const k = await import(new URL("kaynak.js", js).href);
  assert.equal(k.SUNUCU, "COUNCIL");
  assert.equal(k.OKUMA_ARACI, "council_board_read");
  assert.equal(k.KANIT_ARACI, "council_board_proof");
});

test("numbers in words up to ninety-nine, digits after", () => {
  assert.equal(sayiYazi(1), "bir"); assert.equal(sayiYazi(12), "on iki"); assert.equal(sayiYazi(40), "kırk");
  assert.equal(sayiYazi(99), "doksan dokuz"); assert.equal(sayiYazi(120), "120"); assert.equal(sayiYazi(0), "hiç");
  assert.equal(sayiYazi(21), "yirmi bir"); assert.equal(sayiYazi(100), "100");
});

test("durations", () => {
  assert.equal(sure(30), null);
  assert.deepEqual(sure(20 * 60 + 5), { sayi: 20, birim: "dakika" });
  assert.deepEqual(sure(3600), { sayi: 1, birim: "saat" });
  assert.deepEqual(sure(3 * 86400), { sayi: 3, birim: "gün" });
  assert.deepEqual(sure(15 * 86400), { sayi: 2, birim: "hafta" });
  assert.equal(sureDir(20 * 60), "yirmi dakikadır"); assert.equal(sureDir(3600), "bir saattir");
  assert.equal(sureDir(3 * 86400), "üç gündür"); assert.equal(sureDir(30), "az önce"); assert.equal(sureDir(15 * 86400), "iki haftadır");
  assert.equal(sureOnce(3 * 86400 + 5), "üç gün önce"); assert.equal(sureOnce(10), "az önce");
});

test("dates and times", () => {
  assert.equal(gunAdi(new Date(2026, 11, 12, 9)), "12 Aralık Cumartesi");
  assert.equal(kisaTarih(new Date(2026, 11, 11, 9)), "11 Aralık");
  assert.equal(kagitZamani(t(2026, 11, 11, 19), t(2026, 11, 12, 10)), "dün akşam");
  assert.equal(kagitZamani(t(2026, 11, 12, 8), t(2026, 11, 12, 10)), "bugün sabah");
  assert.equal(kagitZamani(t(2026, 11, 12, 1), t(2026, 11, 12, 10)), "bugün gece");
  assert.equal(kagitZamani(t(2026, 11, 9, 10), t(2026, 11, 12, 10)), "9 Aralık");
  assert.equal(saat(t(2026, 11, 12, 14, 5)), "14.05");
  assert.equal(saat(t(2026, 11, 12, 14, 32)), "14.32");
});

test("kinds, families, names", () => {
  assert.equal(isSozu("search", "working"), "arıyor"); assert.equal(isSozu("write", "stopped"), "durdu");
  assert.equal(isSozu("stopped", "working"), "durdu");
  assert.equal(isSozu("write", "waiting"), "bekliyor"); assert.equal(isSozu("nope", "working"), "çalışıyor");
  assert.equal(isSozu("delegate", "working"), "yardımcıya veriyor");
  assert.equal(aileAdi("claude"), "Claude"); assert.equal(aileAdi("gemini"), "Gemini"); assert.equal(aileAdi("x"), "Ajan");
  assert.equal(kimAdi({ family: "claude", agent: "claude" }), "Claude"); assert.equal(kimAdi({ family: "gemini", agent: "ozan" }), "Ozan");
  assert.equal(kimAdi({ family: "gemini", agent: "" }), "Gemini");
});

test("the day line", () => {
  assert.equal(gunSatiri({ calisan: 2, soru: 1 }), "iki ajan çalışıyor, bir soru seni bekliyor");
  assert.equal(gunSatiri({ calisan: 1, soru: 0 }), "bir ajan çalışıyor");
  assert.equal(gunSatiri({ calisan: 0, soru: 1 }), "bir soru seni bekliyor");
  assert.equal(gunSatiri({ calisan: 0, soru: 2 }), "iki soru seni bekliyor");
  assert.equal(gunSatiri({ calisan: 0, soru: 0 }), "masada kimse çalışmıyor");
});

test("kac escapes", () => {
  assert.equal(kac(`<img src=x onerror="a">&'`), "&lt;img src=x onerror=&quot;a&quot;&gt;&amp;&#39;");
  assert.equal(kac(null), "");
});

test("METIN holds the referenced strings, all non-empty Turkish", () => {
  const yollar = [];
  const gez = (o, yol) => {
    for (const [k, v] of Object.entries(o)) {
      if (v && typeof v === "object") gez(v, `${yol}.${k}`);
      else yollar.push([`${yol}.${k}`, v]);
    }
  };
  gez(METIN, "METIN");
  for (const [yol, v] of yollar) {
    assert.equal(typeof v, "string", yol);
    assert.ok(v.length > 0, yol);
    assert.ok(!/\b(error|loading|undefined|null|server|timeout)\b/i.test(v), yol);
  }
  for (const k of ["yok", "izinYok", "bagliDegil", "izin", "yenidenGiris", "gecici", "kapali", "buyuk"]) assert.ok(METIN.hata[k], k);
  assert.ok(Object.isFrozen(METIN) && Object.isFrozen(METIN.hata));
  assert.ok(METIN.hata.bagliDegil.includes("Bağlayıcılar"));
  assert.ok(METIN.ornek.isaret.includes("Örnek veri"));
});
