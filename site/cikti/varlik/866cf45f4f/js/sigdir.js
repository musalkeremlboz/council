// Words never lie on a drawing: where the frame is narrow or a number is long, the drawing on the cover gets smaller and, if
// that is not enough, the number too. What counts is where the ink of a drawing is, not the box around it.
const PAY = 5, SATIR = 40, izler = new Map();   // the least room between them, rows a drawing is looked at in, what was found

/** For rows from the top of a picture down: how far in from its left edge the drawing begins (0-1; 1 is an empty row). */
function iz(img) {
  if (!img.complete || !img.naturalWidth) return null;
  if (!izler.has(img.src)) {
    const t = Object.assign(document.createElement("canvas"), { width: 60, height: SATIR }), c = t.getContext("2d", { willReadFrequently: true });
    let sol = null;
    try {
      c.drawImage(img, 0, 0, 60, SATIR);
      const d = c.getImageData(0, 0, 60, SATIR).data;
      sol = Array.from({ length: SATIR }, (_, y) => { let x = 0; while (x < 60 && d[(y * 60 + x) * 4 + 3] < 40) x++; return x / 60; });
    } catch { sol = Array(SATIR).fill(0); }
    izler.set(img.src, sol);
  }
  return izler.get(img.src);
}

/** What is drawn inside a figure: { sol, ust, en, boy, bas } with `bas(y)` the left edge of the ink at a height, 0-1 of its size. */
function murekkep(fig) {
  if (fig.matches(".hale")) {   // a round glow
    const r = (fig.querySelector(".kure_") || fig).getBoundingClientRect();
    return [{ sol: r.left, ust: r.top, en: r.width, boy: r.height, bas: (y) => 0.5 - Math.sqrt(Math.max(0, 0.25 - (y - 0.5) ** 2)) }];
  }
  if (fig.matches(".ikili")) return [...fig.children].filter((f) => getComputedStyle(f).opacity !== "0").flatMap(murekkep);   // of two drawings the one that is seen
  const z = getComputedStyle(fig);
  if (!fig.matches("img") && (z.backgroundImage !== "none" || !/^rgba\(.*, 0\)$|^transparent$/.test(z.backgroundColor))) { const r = fig.getBoundingClientRect(); return [{ sol: r.left, ust: r.top, en: r.width, boy: r.height, bas: () => 0 }]; }   // a plate with something on it
  const parca = fig.matches("img") ? [fig] : [...fig.querySelectorAll("img, svg")].filter((e) => !e.parentElement.closest("svg") && getComputedStyle(e).opacity !== "0" && getComputedStyle(e.parentElement).opacity !== "0");
  return parca.map((e) => {
    const r = e.getBoundingClientRect();
    if (e.matches("svg")) {
      const k = [...e.children].filter((x) => x.getBoundingClientRect && !x.matches("defs")).map((x) => x.getBoundingClientRect()).filter((x) => x.width && x.height);
      if (!k.length) return null;
      const sol = Math.max(r.left, Math.min(...k.map((x) => x.left))), ust = Math.max(r.top, Math.min(...k.map((x) => x.top)));
      return { sol, ust, en: Math.min(r.right, Math.max(...k.map((x) => x.right))) - sol, boy: Math.min(r.bottom, Math.max(...k.map((x) => x.bottom))) - ust, bas: () => 0 };
    }
    const s = iz(e);
    if (!s || !r.width) return null;
    const st = getComputedStyle(e), oran = st.objectFit === "contain" ? Math.min(r.width / e.naturalWidth, r.height / e.naturalHeight) : 0;
    const en = oran ? e.naturalWidth * oran : r.width, boy = oran ? e.naturalHeight * oran : r.height, [px, py] = st.objectPosition.split(" ").map((x) => (parseFloat(x) || 0) / 100);
    return { sol: r.left + (r.width - en) * px, ust: r.top + (r.height - boy) * py, en, boy, bas: (y) => s[Math.min(SATIR - 1, Math.floor(y * SATIR))] };
  }).filter(Boolean);
}

/** The lines of words on a cover and in the header above it. */
function yazilar(yuzey) {
  const bak = document.createTreeWalker(yuzey, NodeFilter.SHOW_TEXT), aralik = document.createRange(), hepsi = [];
  const al = (n, pay = 0.14) => { aralik.selectNodeContents(n); for (const r of aralik.getClientRects()) if (r.width > 1) hepsi.push({ sol: r.left, sag: r.right, ust: r.top + r.height * pay, alt: r.bottom - r.height * pay }); };
  while (bak.nextNode()) if (bak.currentNode.data.trim() && !bak.currentNode.parentElement.closest(".fig, .tuslar, .sutunlar, .hale, svg, button")) al(bak.currentNode);
  for (const e of document.querySelectorAll("#baslik, #duzenle, #yan button, #yan .ayad, #geri")) if (e.offsetWidth && !e.hidden) { if (e.matches("#geri, .simgeli")) { const r = e.getBoundingClientRect(); hepsi.push({ sol: r.left, sag: r.right, ust: r.top + 6, alt: r.bottom - 6 }); } else al(e, e.matches("#yan *") ? 0.14 : 0.02); }
  return hepsi;
}

/** Does the ink, made `k` times as large about (x, y) and moved by `it`, touch any of the words? */
const degiyor = (murekkepler, sozler, k = 1, x = 0, y = 0, it = 0, pay = PAY) => murekkepler.some((m) => {
  const sol = x + (m.sol - x) * k + it, ust = y + (m.ust - y) * k, en = m.en * k, boy = m.boy * k;
  return sozler.some((s) => {
    const yp = pay ? 2 : 0, a = s.ust - yp, b_ = s.alt + yp;   // a little air above and below as well, so that a rounded pixel does not count
    if (b_ < ust || a > ust + boy || s.sol > sol + en) return false;
    for (let i = 0; i <= 6; i++) { const h = (a + (b_ - a) * i / 6 - ust) / boy; if (h >= 0 && h < 1) { const b = m.bas(h); if (b < 1 && sol + b * en < s.sag + pay) return true; } }
    return false;
  });
});

/** The drawings that may be made smaller: of a sea with somebody in it only the one in it; one beside a cover has room of its own. */
const boylanan = (yuzey) => [...yuzey.querySelectorAll(".fig, .hale")].filter((f) => !f.parentElement.closest(".fig:not(.kuyu, .deniz)") && !f.matches(".kuyu, .deniz") && !f.closest(".eserkapak") && !f.matches(".eserorta > .fig") && f.getBoundingClientRect().width > 1);
/** Is there a button in the row whose word does not fit in it? */
function tasan(s) {
  const a = document.createRange();
  return s.scrollWidth > s.clientWidth + 1 || [...s.querySelectorAll("button")].some((b) => { if (!b.offsetWidth) return false; a.selectNodeContents(b); return a.getBoundingClientRect().width > b.clientWidth - 7; });
}

const temizle = (e, ...ozellik) => ozellik.forEach((o) => e.style.removeProperty(o));
export function sigdir() {
  const ad = document.querySelector("#baslik .tek");   // the panel's name, whole
  if (ad) {
    temizle(ad, "font-size"); ad.style.textOverflow = "clip";
    const a = document.createRange(), punto = parseFloat(getComputedStyle(ad).fontSize), sigmaz = () => { a.selectNodeContents(ad); return a.getBoundingClientRect().width > ad.getBoundingClientRect().width + 0.1; };
    let k = 1;
    while (sigmaz() && k > 0.62) ad.style.fontSize = `${punto * (k -= 0.04)}px`;
    if (k < 1) ad.style.fontSize = `${punto * (k - 0.02)}px`;   // a hair less: a name that just fits still ends in dots
    temizle(ad, "text-overflow");
  }
  for (const s of document.querySelectorAll("#tus .tuslar")) {   // a row of buttons: tighter, then without the one that is least needed
    s.classList.remove("sik", "ufak", "seyrek");
    for (const c of ["sik", "ufak", "seyrek"]) if (tasan(s)) s.classList.add(c);
  }
  for (const yuzey of document.querySelectorAll("#tus .yuzey")) {
    const figler = boylanan(yuzey), sayi = yuzey.querySelector(".buyuk b");
    for (const f of figler) temizle(f, "scale", "translate", "transform-origin");
    if (sayi) temizle(sayi, "font-size");
    if (!figler.length) continue;
    const m = figler.flatMap(murekkep), y = yuzey.getBoundingClientRect();
    if (!m.length) continue;
    const ilk = figler.find((f) => !f.matches(".hale"))?.getBoundingClientRect() || y, ortada = Math.abs((ilk.left + ilk.right) / 2 - (y.left + y.right) / 2) < 6 && innerWidth > 620;
    const px = ortada ? (ilk.left + ilk.right) / 2 : ilk.right, py = ilk.bottom, bosluk = ortada ? 0 : Math.max(0, y.right - ilk.right - 16), punto = sayi && parseFloat(getComputedStyle(sayi).fontSize);
    let bulunan = null, son = null;
    for (const p of sayi ? [1, 0.88, 0.78, 0.68] : [1]) {
      if (p < 1) sayi.style.fontSize = `${punto * p}px`;
      const s = yazilar(yuzey);
      for (let k = 1; k >= (p === 1 ? 0.7 : 0.56) && !bulunan; k -= 0.04) for (const it of bosluk ? [0, bosluk] : [0]) if (!bulunan && !degiyor(m, s, k, px, py, it)) bulunan = [k, it];
      if (bulunan) break;
      son = [0.56, bosluk];
    }
    const [k, it] = bulunan || son;
    if (k === 1 && !it) continue;
    for (const f of figler) {
      const r = f.getBoundingClientRect(), donus = new DOMMatrix(getComputedStyle(f).transform);
      f.style.transformOrigin = `${px - r.left}px ${py - r.top}px`; f.style.scale = k.toFixed(2); if (it) f.style.translate = `${it}px 0`;
      if (donus.b || donus.c) f.style.transformOrigin = "100% 100%";
    }
  }
}

/** The covers where words lie on a drawing all the same (the tests ask). */
export const degenler = () => [...document.querySelectorAll("#tus .yuzey")].filter((y) => degiyor(boylanan(y).flatMap(murekkep), yazilar(y), 1, 0, 0, 0, 0)).map((y) => y.parentElement.className);

/** Again whenever the panel, its size, its pictures or its letters change. */
export function kurSigdir(ana) {
  let bekle = 0;
  const yap = () => { cancelAnimationFrame(bekle); bekle = requestAnimationFrame(sigdir); };
  new ResizeObserver(yap).observe(ana);
  new MutationObserver(yap).observe(ana, { childList: true, subtree: true });   // a doodle comes in after its panel
  ana.addEventListener("load", yap, true);
  document.fonts?.ready.then(yap);
  document.fonts?.addEventListener?.("loadingdone", yap);
  return sigdir;
}
