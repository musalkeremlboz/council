// Smoke test of the page source: every module loads, and the adapter names the one server and the two read tools.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readdirSync } from "node:fs";

const js = new URL("../../pano/kaynak/js/", import.meta.url);

test("every module of the page source loads", async () => {
  const adlar = readdirSync(js).filter((a) => a.endsWith(".js"));
  assert.equal(adlar.length, 10);
  for (const ad of adlar) await import(new URL(ad, js).href);
});

test("the adapter names the one server and the two read tools", async () => {
  const k = await import(new URL("kaynak.js", js).href);
  assert.equal(k.SUNUCU, "COUNCIL");
  assert.equal(k.OKUMA_ARACI, "council_board_read");
  assert.equal(k.KANIT_ARACI, "council_board_proof");
});
