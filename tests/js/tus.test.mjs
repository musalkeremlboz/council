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

import { panelAdi as ad_, sahneDosyasi } from "../../site/tus/tus.js";
import { ara, gunAy, gunYazi, kisalt, sinirla, yakla } from "../../site/tus/sahne-kit.js";
import { evre, evreAdi } from "../../site/tus/sahne-takvim.js";

test("every panel has a scene of its own; four can still be plain buttons", () => {
  assert.equal(sahneDosyasi("?w=su"), "./sahne-su.js");
  assert.equal(sahneDosyasi("?w=su&gorunum=tus"), null);
  assert.equal(sahneDosyasi("?w=uyku&boy=kucuk"), null);
  assert.equal(sahneDosyasi("?w=odeme&gorunum=tus"), "./sahne-odeme.js");
  assert.equal(sahneDosyasi("?w=aliskanlik&gorunum=gecmis"), "./yolculuk.js");
  assert.equal(sahneDosyasi("?w=../x"), null);
  assert.equal(ad_("?w=butce"), "budget");
});

test("words for days and long names", () => {
  assert.deepEqual([0, 1, 12, -3].map(gunYazi), ["bugün", "yarın", "12 gün", "3 gün geçti"]);
  assert.equal(gunAy("2026-03-09"), "9 Mart");
  assert.equal(kisalt("uzun bir ad", 7), "uzun b…");
  assert.equal(kisalt("kısa", 7), "kısa");
});

test("a value nears its goal by the same share however the time is cut", () => {
  const bir = yakla(0, 10, 3, 0.1), iki = yakla(yakla(0, 10, 3, 0.05), 10, 3, 0.05);
  assert.ok(Math.abs(bir - iki) < 1e-9 && bir > 0 && bir < 10);
  assert.equal(ara(2, 4, 0.5), 3);
  assert.equal(sinirla(7, 0, 5), 5);
});

test("the calendar's moons stand as the real ones did", () => {
  // full moons of 3 March 2026 and 31 May 2026, new moons of 18 January 2026 and 12 August 2026 (UTC days)
  for (const g of [[2026, 2, 3], [2026, 4, 31]]) assert.ok(Math.abs(evre(Date.UTC(...g)) - 0.5) < 0.04, String(g));
  for (const g of [[2026, 0, 18], [2026, 7, 12]]) { const e = evre(Date.UTC(...g)); assert.ok(Math.min(e, 1 - e) < 0.04, String(g)); }
  assert.equal(evreAdi(0.5), "dolunay");
  assert.equal(evreAdi(0.99), "yeni ay");
});

import { adimla, izgaraBas, kareAra } from "../../site/tus/sahne-kit.js";

test("a grid is written with one stroke for each ink of a row", () => {
  const yazilan = [], cx = { fillText: (y, x) => yazilan.push([cx.fillStyle, y, x]) };
  izgaraBas(cx, ["a", "", "b", "c", "", " ", "", "┐"], ["r", "", "r", "s", "", "r", "", "r"], 4, 2, 10, 12);
  assert.deepEqual(yazilan, [["r", "a b", 0], ["s", "c", 30], ["r", "┐", 30]]);
});

test("a scene nobody touches is drawn less often, and time still passes whole", () => {
  assert.ok(kareAra(true, 99) < kareAra(false, 1) && kareAra(false, 1) < kareAra(false, 20) && kareAra(false, 20) < kareAra(false, 90));
  let t = 0, n = 0;
  adimla(0.12, (dt) => { t += dt; n++; assert.ok(dt <= 0.034); });
  assert.ok(Math.abs(t - 0.12) < 1e-9 && n === 4);
});
