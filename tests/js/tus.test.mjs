import test from "node:test";
import assert from "node:assert/strict";
import { anahtar, cubuk, geriDakika, panelAdi, rakamlar, saat, sayac, sayi, sure } from "../../site/tus/tus.js";

test("the panel and the key come from the address", () => {
  assert.equal(panelAdi("?w=su"), "water");
  assert.equal(panelAdi("?w=oyun&boy=kucuk"), "game");
  assert.equal(panelAdi("?w=para"), null);
  assert.equal(anahtar("#k=Ab_-9"), "Ab_-9");
  for (const bozuk of ["", "#", "#x=1", "#k=", "#k=a b", "#k=a\nb"]) assert.equal(anahtar(bozuk), "");
});

test("the bar stays inside its frame", () => {
  assert.equal(cubuk(0.5, 4), "[##..]");
  assert.equal(cubuk(1.7, 4), "[####]");
  assert.equal(cubuk(NaN, 4), "[....]");
});

test("clock, duration and hours", () => {
  assert.equal(sayac(3723.9), "1:02:03");
  assert.equal(sure(495), "8 sa 15 dk");
  assert.equal(sure(45), "45 dk");
  assert.equal(saat(1.05), "1,05 sa");
  assert.equal(rakamlar("1:2").split("\n").length, 5);
});

test("a correction goes fifteen minutes further back, within twelve hours", () => {
  assert.equal(geriDakika(0, 59), 15);
  assert.equal(geriDakika(30, 120), 47);
  assert.equal(geriDakika(710, 0), null);
  assert.equal(geriDakika(null, 0), null);
});

test("only a whole number is taken from a box", () => {
  assert.equal(sayi(" 250 "), 250);
  for (const bozuk of ["", "2,5", "-3", "1e3", "iki"]) assert.equal(sayi(bozuk), null);
});
