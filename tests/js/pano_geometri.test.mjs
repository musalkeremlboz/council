// Pure geometry of the table: layout mode, seat angles, column de-overlap, arcs.
import { test } from "node:test";
import assert from "node:assert/strict";
import { kip, koltukAcilari, sutunYerlestir, pol, yay, f } from "../../pano/kaynak/js/geometri.js";

test("kip", () => {
  assert.equal(kip(390, 800, 4), "dar");
  assert.equal(kip(1280, 800, 4), "genis");
  assert.equal(kip(1280, 600, 8), "dar"); // 4 cards need 552 px, the window has 600 - 56
  assert.equal(kip(1280, 800, 8), "genis");
  assert.equal(kip(820, 1180, 4), "uzun");
  assert.equal(kip(820, 1180, 6), "dar");
  assert.equal(kip(1920, 1080, 8), "genis");
  assert.equal(kip(1280, 800, 9), "dar");
});

test("seat angles avoid the mouth", () => {
  for (const mod of ["genis", "uzun"]) {
    for (let n = 1; n <= (mod === "genis" ? 8 : 4); n++) {
      const a = koltukAcilari(mod, n);
      assert.equal(a.length, n);
      assert.equal(new Set(a).size, n, `${mod} ${n} distinct`);
      for (const x of a) assert.ok(x >= 45 && x <= 315, `${mod} ${n}: ${x}`);
    }
  }
});

test("preview angles for four", () => {
  assert.deepEqual(koltukAcilari("genis", 4).sort((a, b) => a - b), [45, 135, 225, 315]);
  assert.deepEqual(koltukAcilari("genis", 4).slice(0, 2), [135, 225]);
  assert.deepEqual(koltukAcilari("uzun", 4), [240, 300, 60, 120]);
  assert.deepEqual(koltukAcilari("uzun", 2), [240, 300]);
  assert.deepEqual(koltukAcilari("genis", 1), [180]);
});

test("columns never overlap and stay inside", () => {
  let tohum = 7;
  const rast = () => ((tohum = (tohum * 1103515245 + 12345) % 2147483648) / 2147483648);
  for (let deneme = 0; deneme < 50; deneme++) {
    const n = 1 + Math.floor(rast() * 4);
    const ist = Array.from({ length: n }, () => ({ y: rast() * 700, h: 100 + rast() * 40 }));
    const ust = 20, alt = 780, ara = 12;
    const yler = sutunYerlestir(ist, ust, alt, ara);
    assert.equal(yler.length, n);
    const sira = ist.map((_, i) => i).sort((a, b) => ist[a].y - ist[b].y || a - b);
    for (let j = 0; j < sira.length; j++) {
      const i = sira[j];
      assert.ok(yler[i] >= ust - 1e-9 && yler[i] + ist[i].h <= alt + 1e-9, "inside");
      if (j) assert.ok(yler[i] - (yler[sira[j - 1]] + ist[sira[j - 1]].h) >= ara - 1e-9, "gap");
    }
  }
});

test("columns move as little as needed", () => {
  const ist = [{ y: 100, h: 50 }, { y: 400, h: 50 }];
  assert.deepEqual(sutunYerlestir(ist, 0, 800, 10), [100, 400]);
  assert.deepEqual(sutunYerlestir([{ y: 100, h: 50 }, { y: 120, h: 50 }], 0, 800, 10), [100, 160]);
  assert.deepEqual(sutunYerlestir([{ y: 740, h: 50 }, { y: 760, h: 50 }], 0, 800, 10), [690, 750]);
});

test("arcs", () => {
  assert.equal(f(1.23456), 1.23);
  const [x, y] = pol(0, 0, 10, 90);
  assert.ok(Math.abs(x) < 1e-9 && y === 10);
  assert.equal(yay(0, 0, 26, -85, -5), "M2.27 -25.9A26 26 0 0 1 25.9 -2.27");
  assert.match(yay(0, 0, 26, -85, 265), / 0 1 1 /);
});
