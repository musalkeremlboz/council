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

import { bloklar, buyume, haftalar, halkalar } from "../../site/tus/yolculuk.js";

test("a planet grows with the days and is whole at the goal", () => {
  assert.equal(buyume(0).yaricap, 0);
  assert.equal(buyume(60).yaricap, 1);
  assert.equal(buyume(400).yaricap, 1);
  for (let i = 1; i < 60; i++) assert.ok(buyume(i + 1).yaricap > buyume(i).yaricap);
  assert.deepEqual([buyume(60).deniz, buyume(60).bulut, buyume(60).isik], [1, 1, 1]);
});

test("a full week closes a ring", () => {
  assert.deepEqual(halkalar(0), { dolu: 0, tas: 0 });
  assert.deepEqual(halkalar(6), { dolu: 0, tas: 6 });
  assert.deepEqual(halkalar(7), { dolu: 1, tas: 0 });
  assert.deepEqual(halkalar(16), { dolu: 2, tas: 2 });
  assert.equal(bloklar(12).split("\n").length, 5);
});

test("the past is laid out in weeks from Monday, up to the server's day", () => {
  const w = haftalar("2030-03-13", ["2030-03-13", "2030-03-11", "2030-03-10"], 2);   // a Wednesday
  assert.deepEqual(w[1], [true, false, true, null, null, null, null]);
  assert.deepEqual(w[0], [false, false, false, false, false, false, true]);
});
