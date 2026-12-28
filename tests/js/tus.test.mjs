import test from "node:test";
import assert from "node:assert/strict";
import { anahtar, baslik, panelAdi, sahneDosyasi } from "../../site/tus/tus.js";
import { RESIM } from "../../site/tus/simge.js";

test("the panel and the key come from the address", () => {
  assert.equal(panelAdi("?w=su"), "water");
  assert.equal(panelAdi("?w=oyun&boy=kucuk"), "game");
  assert.equal(panelAdi("?w=para"), null);
  assert.equal(anahtar("#k=Ab_-9"), "Ab_-9");
  for (const bozuk of ["", "#", "#x=1", "#k=", "#k=a b", "#k=a\nb"]) assert.equal(anahtar(bozuk), "");
});

test("the panel's name leads only to a page of Notion", () => {
  assert.deepEqual(baslik("?w=su"), { yazi: "Su", simge: "damla", sayfa: null });
  assert.equal(baslik("?w=aliskanlik&gorunum=gecmis").yazi, "Geçmiş");
  assert.equal(baslik("?w=market&sayfa=0123456789abcdef0123456789abcdef").sayfa, "0123456789abcdef0123456789abcdef");
  assert.equal(baslik("?w=market&sayfa=01234567-89ab-cdef-0123-456789abcdef").sayfa, "0123456789abcdef0123456789abcdef");
  for (const x of ["javascript:alert(1)", "https://example.com", "../x", "0123", "g".repeat(32)]) assert.equal(baslik(`?w=market&sayfa=${encodeURIComponent(x)}`).sayfa, null);
  assert.equal(baslik("?w=yok").yazi, "");
  for (const w of ["su", "uyku", "oyun", "kitap", "aliskanlik", "bekleyen", "suren", "tarihler", "takvim", "kisiler", "butce", "odeme", "market", "antrenman", "planlar", "saglik", "hafiza", "izle", "podcast"])
    { const x = baslik(`?w=${w}`); assert.ok(x.yazi && Object.hasOwn(RESIM, x.simge), w); }
});

test("every icon is a picture of 12 by 12 squares in three inks", () => {
  for (const [ad, r] of Object.entries(RESIM)) { const l = r.split("|"); assert.ok(l.length === 12 && l.every((x) => /^[.o#x]{12}$/.test(x)), `${ad}: ${l.map((x) => x.length)}`); }
});

import { buyume, haftalar, halkalar } from "../../site/tus/yolculuk.js";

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
});

test("the past is laid out in weeks from Monday, up to the server's day", () => {
  const w = haftalar("2030-03-13", ["2030-03-13", "2030-03-11", "2030-03-10"], 2);   // a Wednesday
  assert.deepEqual(w[1], [true, false, true, null, null, null, null]);
  assert.deepEqual(w[0], [false, false, false, false, false, false, true]);
});

import { ara, gunAy, gunYazi, kisalt, sinirla, yakla } from "../../site/tus/sahne-kit.js";
import { evre, evreAdi } from "../../site/tus/sahne-takvim.js";

test("every panel has a file of its own, whatever else the address says", () => {
  assert.equal(sahneDosyasi("?w=su"), "./sahne-su.js");
  assert.equal(sahneDosyasi("?w=su&gorunum=tus"), "./sahne-su.js");
  assert.equal(sahneDosyasi("?w=aliskanlik&gorunum=gecmis"), "./yolculuk.js");
  assert.equal(sahneDosyasi("?w=../x"), null);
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

import { adimla, kareAra } from "../../site/tus/sahne-kit.js";
import { PAL, Resim, bay, rampa } from "../../site/tus/piksel.js";

test("a pixel between two inks is one of the two, and a picture keeps to its own frame", () => {
  const p = new Resim(8, 8);
  for (let y = -2; y < 12; y++) for (let x = -2; x < 12; x++) p.t(x, y, PAL.gece, 0.25);   // half way between the second ink and the third
  const kac = new Map(); for (const c of p.d) kac.set(c, (kac.get(c) || 0) + 1);
  assert.deepEqual([...kac.keys()].sort(), [PAL.gece[1], PAL.gece[2]].sort());
  assert.equal(kac.get(PAL.gece[1]), 32);
  p.t(3, 3, PAL.gece, 9); assert.equal(p.d[3 * 8 + 3], PAL.gece.at(-1));
  assert.ok([...Array(16).keys()].every((i) => bay(i, i >> 2) > 0 && bay(i, i >> 2) < 1));
});

test("a colour's ramp goes from dark to light", () => {
  const isik = (c) => (c & 255) * 0.3 + ((c >> 8) & 255) * 0.59 + ((c >> 16) & 255) * 0.11;
  for (const h of [0, 40, 130, 210, 300]) { const r = [...rampa(h, 70)].map(isik); assert.deepEqual(r, [...r].sort((a, b) => a - b)); }
});

test("a scene nobody touches is drawn less often, and time still passes whole", () => {
  assert.ok(kareAra(true, 99) < kareAra(false, 1) && kareAra(false, 1) < kareAra(false, 20) && kareAra(false, 20) < kareAra(false, 90));
  let t = 0, n = 0;
  adimla(0.12, (dt) => { t += dt; n++; assert.ok(dt <= 0.034); });
  assert.ok(Math.abs(t - 0.12) < 1e-9 && n === 4);
});

import { duzenlenir, tarihOku, tarihYaz, tutarOku } from "../../site/tus/duzenle.js";

test("a day is read the ways it is typed", () => {
  const bugun = "2026-12-26";
  for (const y of ["16.01.2027", "16.1.27", "16/1/2027", "16-01-2027", "16 ocak 2027", "16 Oca", "16.1", " 16 1 "]) assert.equal(tarihOku(y, bugun), "2027-01-16", y);
  assert.equal(tarihOku("26.12", bugun), "2026-12-26");
  assert.equal(tarihOku("25.12", bugun), "2027-12-25");
  assert.equal(tarihOku("29.2", bugun), "2028-02-29");
  assert.equal(tarihOku("3 ağustos", bugun), "2027-08-03");
  assert.equal(tarihOku("5 ŞUBAT", bugun), "2027-02-05");
  for (const y of ["", "31.02.2027", "0.1.2027", "12.13", "yarın", "2027-01-16", "16", "16.01.20277", "5 xyz"]) assert.equal(tarihOku(y, bugun), null, y);
});

test("a birthday may have no year, and two digits are a year gone by", () => {
  assert.equal(tarihOku("29.2", "2026-12-26", true), "1904-02-29");
  assert.equal(tarihOku("3.4.99", "2026-12-26", true), "1999-04-03");
  assert.equal(tarihOku("3.4.05", "2026-12-26", true), "2005-04-03");
  assert.equal(tarihYaz("1904-02-29"), "29.02");
  assert.equal(tarihYaz("1999-04-03"), "03.04.1999");
  assert.equal(tarihYaz(""), "");
});

test("an amount as it is written here", () => {
  for (const [y, n] of [["450", 450], ["1.250,50", 1250.5], ["1.250", 1250], ["12.345.678", 12345678], ["12,5", 12.5], ["12.5", 12.5]]) assert.equal(tutarOku(y), n, y);
  for (const y of ["", "-5", "1,2,3", "on", "1.25.0"]) assert.equal(tutarOku(y), null, y);
});

test("only the panels of the owner's own rows can be edited", () => {
  assert.ok(["habit", "wait", "doing", "dates", "pay", "people", "market"].every(duzenlenir));
  assert.ok(["memory", "month", "budget", "constructor"].every((x) => !duzenlenir(x)));
});
