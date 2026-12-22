// site/sablon/site.js and yorunge-hesap.js: the copy helper (run against clipboard stubs) and the orbit's camera.
// Run by tests/test_site_build.py. site.js imports its neighbours as they sit in the published asset folder
// (js/denetim.js, js/sahne/), so the test lays the files out the same way in a temporary folder and imports from there.
import { test } from "node:test";
import assert from "node:assert/strict";
import { cpSync, mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL, fileURLToPath } from "node:url";

const kok = fileURLToPath(new URL("../../", import.meta.url));
const js = join(mkdtempSync(join(tmpdir(), "site-js-")), "js");
mkdirSync(join(js, "sahne"), { recursive: true });
for (const ad of ["ortak.js", "yazi-kur.js"]) cpSync(join(kok, "brand/js/sahne", ad), join(js, "sahne", ad));
cpSync(join(kok, "brand/js/denetim.js"), join(js, "denetim.js"));
for (const ad of ["site.js", "yorunge-hesap.js"]) cpSync(join(kok, "site/sablon", ad), join(js, ad));
writeFileSync(join(js, "package.json"), '{"type":"module"}\n');
const { kopyala } = await import(pathToFileURL(join(js, "site.js")).href);
const { kur, yumDog } = await import(pathToFileURL(join(js, "yorunge-hesap.js")).href);

test("kopyala: true when the clipboard takes the text", async () => {
  const yazilan = [];
  assert.equal(await kopyala("cümle", { writeText: async (t) => { yazilan.push(t); } }), true);
  assert.deepEqual(yazilan, ["cümle"]);
});

test("kopyala: false without a clipboard", async () => {
  assert.equal(await kopyala("cümle", undefined), false);
  assert.equal(await kopyala("cümle", null), false);
  assert.equal(await kopyala("cümle", {}), false);
});

test("kopyala: false when the clipboard refuses, never throws", async () => {
  assert.equal(await kopyala("cümle", { writeText: () => Promise.reject(new Error("izin yok")) }), false);
  assert.equal(await kopyala("cümle", { writeText: () => { throw new Error("izin yok"); } }), false);
});

const EKRANLAR = [[375, 667], [375, 812], [812, 375], [820, 1180], [1280, 800], [1920, 1080]];
const uzaklik = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);

test("kur: along the whole scroll the camera is a real camera and never enters a planet", () => {
  for (const [gen, yuk] of EKRANLAR) {
    for (let i = 0; i <= 500; i++) {
      const k = kur(i / 100, 1, [0, 0], gen, yuk), yer = `${gen}x${yuk} s=${i / 100}`;
      for (const x of [...k.poz, ...k.M.flat(), ...k.tan, k.pozlama, k.guc]) assert.ok(Number.isFinite(x), yer);
      for (const [a, b] of [[0, 0], [1, 1], [2, 2], [0, 1], [0, 2], [1, 2]]) {   // right, up, forward: unit length, square to each other
        const ic = k.M[a][0] * k.M[b][0] + k.M[a][1] * k.M[b][1] + k.M[a][2] * k.M[b][2];
        assert.ok(Math.abs(ic - (a === b)) < 1e-6, `${yer} M${a}${b}`);
      }
      k.cis.p.forEach((p, j) => assert.ok(uzaklik(p, k.poz) > k.cis.r[j], `${yer}: inside body ${j}`));
    }
  }
});

test("kur: no jump between two neighbouring scroll positions", () => {
  for (const [gen, yuk] of EKRANLAR) {
    let onceki = kur(0, 1, [0, 0], gen, yuk);
    for (let i = 1; i <= 5000; i++) {
      const k = kur(i / 1000, 1, [0, 0], gen, yuk), donus = uzaklik(k.M[2], onceki.M[2]);
      assert.ok(donus < .05, `${gen}x${yuk} s=${i / 1000}: ${donus}`);   // the view turns less than 3 degrees in a thousandth of a scene
      onceki = k;
    }
  }
});

test("yumDog: the sunrise starts at night, ends in full light and never goes back", () => {
  assert.equal(yumDog(0), 0);
  assert.equal(yumDog(1), 1);
  for (let i = 1; i <= 100; i++) assert.ok(yumDog(i / 100) >= yumDog((i - 1) / 100));
});
