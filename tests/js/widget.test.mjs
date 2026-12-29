import assert from "node:assert/strict";
import test from "node:test";
import { ay, aydinlik, kalanGun, yil, yildizlar } from "../../site/widget/zaman.js";

const an = new Date(2026, 11, 25, 11, 38, 12);

test("countdown: days, today, past, bad or missing date", () => {
  assert.equal(kalanGun(an, "2027-01-16"), 22);
  assert.equal(kalanGun(an, "2026-12-25"), 0);
  assert.equal(kalanGun(an, "2026-12-24"), -1);
  for (const bozuk of ["2026-02-31", "bozuk", "", undefined]) assert.equal(kalanGun(an, bozuk), null);
});

test("the year runs from 0 to 1", () => {
  assert.equal(yil(new Date(2026, 0, 1)), 0);
  assert.equal(Math.floor(yil(an) * 100), 98);
  assert.ok(yil(new Date(2026, 11, 31, 23, 59)) < 1);
});

test("the moon stands as the real one did", () => {
  assert.equal(ay(new Date(Date.UTC(2026, 11, 24, 1, 28))).ad, "Dolunay");
  assert.equal(ay(new Date(Date.UTC(2026, 11, 24, 1, 28))).dolunay, 0);
  for (const g of [[2026, 2, 3, 12], [2026, 4, 31, 12]]) assert.ok(Math.abs(ay(new Date(Date.UTC(...g))).p - 0.5) < 0.04, String(g));
  for (const g of [[2026, 0, 18, 12], [2026, 7, 12, 12]]) { const { p } = ay(new Date(Date.UTC(...g))); assert.ok(Math.min(p, 1 - p) < 0.04, String(g)); }
});

/** The share of the disc a path of two arcs covers: half a disc, and half an ellipse more or less. */
function pay(p) {
  const [, r1, dis, ic, , icYon] = /A(\S+) \1 0 0 (\d) .*?A(\S+) (\S+) 0 0 (\d)/.exec(aydinlik(p, 40)), yarim = Number(ic) / Number(r1) / 2;
  return 0.5 + (dis === icYon ? yarim : -yarim);
}

test("the lit part grows to the full moon and wanes after it, right side first", () => {
  assert.ok(pay(0.02) < 0.03 && Math.abs(pay(0.25) - 0.5) < 0.01 && pay(0.48) > 0.97 && pay(0.52) > 0.97 && Math.abs(pay(0.75) - 0.5) < 0.01 && pay(0.98) < 0.03);
  for (let i = 1; i < 24; i++) { assert.ok(pay(i / 50 + 0.01) > pay(i / 50), String(i)); assert.ok(pay(0.5 + i / 50 + 0.01) < pay(0.5 + i / 50), String(i)); }
  assert.match(aydinlik(0.25, 40), /0 0 1 0 40/);
  assert.match(aydinlik(0.75, 40), /0 0 0 0 40/);
});

test("stars stand around the planet, off it and its rings, inside the frame", () => {
  for (const [n, r, en] of [[34, 75, 1100], [20, 50, 354]]) {
    const y = yildizlar(n, r, en);
    assert.ok(y.length >= n * 0.6 && y.length <= n, String(y.length));
    assert.ok(y.every(([x, v]) => Math.abs(x) < en / 2 && Math.hypot(x, v) > r && Math.hypot(x, v) < r * 6));
  }
});
