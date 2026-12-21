// The withdrawn-topics section, drawn into a tiny stand-in for the page: rows, the restore button posting to
// recall/restore, the row leaving and the line that says what happened. Run by tests/test_panel_js.py.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import vm from "node:vm";

const FILE = fileURLToPath(new URL("../../council/panel/static/recall.js", import.meta.url));

function node(tag, attrs, children) {
  const n = { tag, attrs: attrs || {}, children: [], appended: null };
  (function add(c) {
    if (c === null || c === undefined || c === false) return;
    if (Array.isArray(c)) return c.forEach(add);
    n.children.push(typeof c === "object" ? c : { text: String(c) });
  })(children);
  return n;
}
function texts(n) { return n.text !== undefined ? [n.text] : n.children.flatMap(texts); }
function find(n, test) {
  if (n.tag && test(n)) return [n, ...n.children.flatMap((c) => find(c, test))];
  return (n.children || []).flatMap((c) => find(c, test));
}

function load(post) {
  const T = { recall_title: "Geri çekilenler", recall_lede: "lede", recall_notes: "{n} not", recall_since: "{date} den beri",
    recall_restore: "Geri getir", recall_restore_label: "{path} geri", recall_working: "…", recall_done: "Geri getirildi: {path}",
    recall_covered: "Önce {path}", recall_failed: "olmadı", recall_gone: "yok", recall_empty: "Geri çekilmiş konu yok.", recall_kept_title: "Kalıcı",
    recall_kept_lede: "k", recall_kept_none: "Kalıcı işaretli not yok.", recall_history_title: "h",
    recall_problems_title: "p", recall_problems_lede: "pl" };
  const Panel = { sections: {}, texts: T, el: node,
    fill: (s, v) => String(s).replace(/\{(\w+)\}/g, (_, k) => (v && v[k] !== undefined ? v[k] : "")),
    fmt: { number: String, date: (d) => d }, rebuild: (root, draw) => { root.children = []; draw(); }, post };
  const root = { children: [], appendChild(c) { this.children.push(c); } };
  const context = vm.createContext({ window: { Panel } });
  vm.runInContext(readFileSync(FILE, "utf8"), context, { filename: "recall.js" });
  return { section: Panel.sections.recall, root };
}

const DATA = { withdrawn: [{ path: "projects/a/", day: "2026-12-01", why: "bitti", notes: 3 },
  { path: "projects/b.md", day: "2026-12-02", why: "kapandı", notes: 1 }], kept: [], history: [], problems: [] };
const buttons = (root) => find(root, (n) => n.tag === "button");
const flush = () => new Promise((r) => setImmediate(r));

test("every withdrawn topic is a row with its day, reason and note count, and the empty state is said", () => {
  const { section, root } = load(() => Promise.resolve());
  section.render(root, JSON.parse(JSON.stringify(DATA)));
  const all = texts(root.children[0]).join("|");
  assert.match(all, /projects\/a\//);
  assert.match(all, /3 not/);
  assert.match(all, /bitti/);
  assert.match(all, /Kalıcı işaretli not yok\./);
  assert.equal(buttons(root).length, 2);
  const empty = load(() => Promise.resolve());
  empty.section.render(empty.root, { withdrawn: [], kept: [], history: [], problems: [] });
  assert.match(texts(empty.root.children[0]).join("|"), /Geri çekilmiş konu yok\./);
});

test("the button posts the path to recall/restore, the row goes and the line says it", async () => {
  const sent = [];
  const { section, root } = load((path, body) => { sent.push([path, body]); return Promise.resolve({ status: 200, data: { ok: true } }); });
  section.render(root, JSON.parse(JSON.stringify(DATA)));
  buttons(root)[0].attrs.onclick();
  await flush();
  assert.equal(JSON.stringify(sent), JSON.stringify([["recall/restore", { path: "projects/a/" }]]));
  const all = texts(root.children[0]).join("|");
  assert.match(all, /Geri getirildi: projects\/a\//);
  assert.equal(buttons(root).length, 1);
  assert.doesNotMatch(texts(find(root, (n) => n.tag === "ul")[0]).join("|"), /projects\/a\//);
});

test("a failed restore keeps the row and says so quietly", async () => {
  const { section, root } = load(() => Promise.resolve({ status: 500, data: { error: "unavailable" } }));
  section.render(root, JSON.parse(JSON.stringify(DATA)));
  buttons(root)[1].attrs.onclick();
  await flush();
  assert.match(texts(root.children[0]).join("|"), /olmadı/);
  assert.equal(buttons(root).length, 2);
});

test("a covering folder is named and the blocked note stays listed", async () => {
  const { section, root } = load(async () => ({ status: 409, data: { error: "covered", parent: "projects/a/" } }));
  const data = JSON.parse(JSON.stringify(DATA));
  data.withdrawn[1].path = "projects/a/b.md";
  section.render(root, data);
  buttons(root)[1].attrs.onclick();
  await flush();
  assert.ok(texts(root.children[0]).includes("Önce projects/a/"));
  assert.equal(buttons(root).length, 2);
});
