import test from "node:test";
import assert from "node:assert/strict";
import { anahtar, baslik, panelAdi, sahneDosyasi } from "../../site/tus/tus.js";
import { bilinenSimge, gunAy, gunYazi, haftaGunu, renkNo, saatDk, say, sinirla, tl, yay } from "../../site/tus/sahne-kit.js";
import { haftalar } from "../../site/tus/yolculuk.js";
import { birakResmi } from "../../site/tus/sahne-birak.js";
import { ayGunleri } from "../../site/tus/sahne-takvim.js";
import { sureYazi } from "../../site/tus/sahne-oyun.js";
import { isim, olcu } from "../../site/tus/sahne-antrenman.js";
import { noktalar } from "../../site/tus/sahne-saglik.js";

test("the panel and the key come from the address", () => {
  assert.equal(panelAdi("?w=su"), "water");
  assert.equal(panelAdi("?w=oyun&boy=kucuk"), "game");
  assert.equal(panelAdi("?w=para"), null);
  assert.equal(anahtar("#k=Ab_-9"), "Ab_-9");
  for (const bozuk of ["", "#", "#x=1", "#k=", "#k=a b", "#k=a\nb"]) assert.equal(anahtar(bozuk), "");
});

test("every panel has a file of its own, whatever else the address says", () => {
  assert.equal(sahneDosyasi("?w=su"), "./sahne-su.js");
  assert.equal(sahneDosyasi("?w=su&gorunum=tus"), "./sahne-su.js");
  assert.equal(sahneDosyasi("?w=aliskanlik&gorunum=gecmis"), "./yolculuk.js");
  assert.equal(sahneDosyasi("?w=birak", "./ascii/"), "./sahne-birak.js");   // every look shows it with the shared scene
  assert.equal(sahneDosyasi("?w=../x"), null);
});

test("the panel's name leads only to a page of Notion", () => {
  assert.deepEqual(baslik("?w=su"), { yazi: "Su", simge: "damla", sayfa: null });
  assert.equal(baslik("?w=aliskanlik&gorunum=gecmis").yazi, "Geçmiş");
  assert.deepEqual(["odeme", "tarihler", "bekleyen", "kitap"].map((w) => baslik(`?w=${w}`).kisa), ["Ödemeler", "Tarihler", "Bekleyenler", "Kitap"]);
  assert.equal(baslik("?w=market&sayfa=0123456789abcdef0123456789abcdef").sayfa, "0123456789abcdef0123456789abcdef");
  assert.equal(baslik("?w=market&sayfa=01234567-89ab-cdef-0123-456789abcdef").sayfa, "0123456789abcdef0123456789abcdef");
  for (const x of ["javascript:alert(1)", "https://example.com", "../x", "0123", "g".repeat(32)]) assert.equal(baslik(`?w=market&sayfa=${encodeURIComponent(x)}`).sayfa, null);
  assert.equal(baslik("?w=yok").yazi, "");
  for (const w of ["su", "uyku", "oyun", "kitap", "aliskanlik", "bekleyen", "suren", "tarihler", "takvim", "kisiler", "butce", "odeme", "market", "antrenman", "planlar", "saglik", "hafiza", "izle", "podcast"]) assert.ok(bilinenSimge(baslik(`?w=${w}`).simge), w);
});

test("words for days, clocks and sums", () => {
  assert.deepEqual([0, 1, 12, -3].map(gunYazi), ["Bugün", "Yarın", "12 gün", "3 gün geçti"]);
  assert.equal(gunAy("2026-03-09"), "9 Mart");
  assert.equal(haftaGunu("2026-12-28"), 0);
  assert.equal(haftaGunu("2026-12-27"), 6);
  assert.equal(saatDk(460), "7:40");
  assert.deepEqual([0, 0.5, 1, 1.5, 12.25].map(sureYazi), ["0 dk", "30 dk", "1 sa", "1 sa 30 dk", "12 sa 15 dk"]);
  assert.equal(say(1234.6), "1.235");
  assert.equal(tl(25000), "25.000 TL");
  assert.equal(sinirla(7, 0, 5), 5);
});

test("a word keeps its colour, and grey is left for what is not a word of its own", () => {
  for (const y of ["Ev", "Okul", "", "Çok uzun bir ad", "🙂"]) { const r = renkNo(y); assert.ok(Number.isInteger(r) && r >= 1 && r <= 8, y); assert.equal(renkNo(y), r); }
  assert.ok(new Set(["Ev", "Okul", "İş", "Oyun", "Mac", "Sağlık", "Para", "Halka"].map(renkNo)).size >= 4);
});

test("an arc begins at the top and may go the whole way round", () => {
  assert.match(yay(10, 0, 0.25), /^M0\.000 -10\.000A10 10 .* 10\.000 -?0\.000$/);
  const [x, y] = yay(10, 0, 0.9999).split(" ").slice(-2).map(Number);
  assert.ok(Math.hypot(x, y + 10) < 0.02);
});

test("the past is laid out in weeks from Monday, up to the server's day", () => {
  const w = haftalar("2030-03-13", ["2030-03-13", "2030-03-11", "2030-03-10"], 2);   // a Wednesday
  assert.deepEqual(w[1], [true, false, true, null, null, null, null]);
  assert.deepEqual(w[0], [false, false, false, false, false, false, true]);
});

test("a month's page holds whole weeks from Monday", () => {
  for (const [y, a, ilk, son, hafta] of [[2026, 11, "2026-11-30", "2027-01-03", 5], [2027, 1, "2027-02-01", "2027-02-28", 4], [2026, 7, "2026-07-27", "2026-09-06", 6]]) {
    const g = ayGunleri(y, a);
    assert.deepEqual([g[0], g.at(-1), g.length], [ilk, son, hafta * 7]);
  }
  assert.equal(ayGunleri(2026, 14)[0], "2027-03-01");   // months past December run into the next year
});

test("a training day is called by the program whose turn it is", () => {
  assert.equal(isim({ name: "Kuvvet A / B", program: "", part: "Kuvvet B" }), "Kuvvet B");
  assert.equal(isim({ name: "Yürüyüş", program: "Hafif yürüyüş", part: "Hafif yürüyüş" }), "Yürüyüş");
  assert.deepEqual([{ sets: 3, reps: "8–12" }, { reps: "30 dk" }, { sets: 2 }, {}].map(olcu), ["3 × 8–12", "30 dk", "2 set", ""]);
});

test("the weight's line stands inside its chart, days apart as they were", () => {
  const p = noktalar([{ date: "2026-01-01", value: 80 }, { date: "2026-01-02", value: 82 }, { date: "2026-01-11", value: 79 }]);
  assert.ok(p.every(([x, y]) => x >= 0 && x <= 340 && y >= 0 && y <= 120));
  assert.ok(Math.abs((p[1][0] - p[0][0]) * 10 - (p[2][0] - p[0][0])) < 0.01);
  assert.ok(p[1][1] < p[0][1] && p[2][1] > p[0][1]);
  assert.deepEqual(noktalar([{ date: "2026-01-01", value: 80 }]), [[170, 60]]);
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

test("the day something was given up lies behind", () => {
  for (const [y, iso] of [["25.12", "2026-12-25"], ["2 ocak", "2027-01-02"], ["3.1", "2026-01-03"], ["29.2", "2024-02-29"], ["1.1.27", "2027-01-01"]]) assert.equal(tarihOku(y, "2027-01-02", false, true), iso, y);
});

test("an amount as it is written here", () => {
  for (const [y, n] of [["450", 450], ["1.250,50", 1250.5], ["1.250", 1250], ["12.345.678", 12345678], ["12,5", 12.5], ["12.5", 12.5]]) assert.equal(tutarOku(y), n, y);
  for (const y of ["", "-5", "1,2,3", "on", "1.25.0"]) assert.equal(tutarOku(y), null, y);
});

test("only the panels of the owner's own rows can be edited", () => {
  assert.ok(["habit", "quit", "wait", "doing", "dates", "pay", "people", "market"].every(duzenlenir));
  assert.ok(["memory", "month", "budget", "constructor"].every((x) => !duzenlenir(x)));
});

test("what is given up has its own picture by a word in its name, and a knot when none is known", () => {
  for (const [ad, resim] of [["Tırnak Yemek", "b-tirnak"], ["TIRNAK YEMEK", "b-tirnak"], ["Sigara", "b-sigara"], ["Gece tatlısı", "b-tatli"], ["Erteleme", "b-dugum"]]) assert.equal(birakResmi(ad), resim, ad);
});
