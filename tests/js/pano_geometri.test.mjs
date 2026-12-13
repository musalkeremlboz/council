// Pure geometry: layout mode and arcs.
import { test } from "node:test";
import assert from "node:assert/strict";
import { kip, pol, yay, f } from "../../pano/kaynak/js/geometri.js";

test("kip", () => {
  assert.equal(kip(390), "dar");
  assert.equal(kip(699), "dar");
  assert.equal(kip(700), "tahta");
  assert.equal(kip(1920), "tahta");
  assert.equal(kip(1280, 600, 9), "tahta"); // extra arguments are ignored
});

test("arcs", () => {
  assert.equal(f(1.23456), 1.23);
  const [x, y] = pol(0, 0, 10, 90);
  assert.ok(Math.abs(x) < 1e-9 && y === 10);
  assert.equal(yay(0, 0, 26, -85, -5), "M2.27 -25.9A26 26 0 0 1 25.9 -2.27");
  assert.match(yay(0, 0, 26, -85, 265), / 0 1 1 /);
});
