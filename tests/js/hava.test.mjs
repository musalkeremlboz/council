// The words the clock says about the weather (site/widget/hava.js): only what the answer holds, and nothing for no answer.
import assert from "node:assert/strict";
import test from "node:test";
import { havaYazi, yuruyusYazi } from "../../site/widget/hava.js";
import { sayiOku } from "../../site/tus/sahne-kit.js";

test("the weather in words", () => {
  assert.equal(havaYazi({ now: 7, code: 61 }), "7°, hafif yağmurlu");
  assert.equal(havaYazi({ now: -3, code: 1234 }), "-3°");
  for (const yok of [undefined, null, {}, { now: "7" }]) assert.equal(havaYazi(yok), "");
  assert.equal(yuruyusYazi({ walk: "15:00" }), "Yürüyüş 15:00");
  for (const yok of [{}, { walk: null }, { walk: "<b>" }]) assert.equal(yuruyusYazi(yok), "");
});

test("an amount as it is written here", () => {
  for (const [yazi, sayi] of [["385", 385], ["1.250,50", 1250.5], ["12,5", 12.5], ["12.5", 12.5], ["1.250", 1250], ["24.500.000", 24500000]]) assert.equal(sayiOku(yazi), sayi, yazi);
  for (const yok of ["", "on", "12,", "1,2,3", "-5"]) assert.equal(sayiOku(yok), null, yok);
});
