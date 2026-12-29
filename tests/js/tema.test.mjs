import test from "node:test";
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { ILK, TEMALAR, bilinen, tema } from "../../site/tus/tema.js";

const yer = (yol) => new URL(`../../site/tus/${yol}`, import.meta.url);

test("a look is one of those there are, whatever is asked for", () => {
  assert.ok(bilinen(ILK));
  for (const yok of ["", null, undefined, "toString", "__proto__", "hades", 3]) assert.equal(bilinen(yok), false);
  assert.equal(tema(), ILK);
});

test("every look has its files", () => {
  for (const [no, t] of Object.entries(TEMALAR)) {
    assert.match(no, /^[a-z][a-z0-9]{1,19}$/);   // what the server keeps (council/panels.py, THEME)
    assert.ok(t.ad);
    for (const ad of [...t.css, ...t.wcss]) assert.ok([`${ad}.css`, `${no}/${ad}.css`, `../widget/${ad}.css`].some((y) => existsSync(yer(y))), `${no}: ${ad}.css`);
    if (t.ek) assert.ok(existsSync(yer(t.ek)), t.ek);
    if (t.kendi) for (const f of ["kabuk.js", "duzenle.js", "yolculuk.js", "widget.js"]) assert.ok(existsSync(yer(t.kendi + f)), t.kendi + f);
  }
});
