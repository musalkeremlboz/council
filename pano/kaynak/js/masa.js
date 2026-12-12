// masa: the table DOM - render, place, tooltip, motion, filing, centre question, archive, rail.
// Pure parts (markup strings, layout numbers) are exported for tests; masaKur does the DOM work.
// Every value from the record reaches markup through kac() and reaches the DOM through textContent or setAttribute.
import { METIN, kac, sayiYazi } from "./metin.js";
import { f, pol, kip, koltukAcilari, sutunYerlestir } from "./geometri.js";
import { soruDaha, projeDaha } from "./model.js";
import { maskotSvg, kagitSvg, asamaSvg, kagitlarSvg, korHalka, asamaEtiketi } from "./cizim.js";

const DERECE = 180 / Math.PI;
const YAZILI_BASLANGIC = 2;
const YAZILI_EN_COK = 4;
const DALGA_MS = 2000;
const TASIMA_MS = 840;
const KESIK_MS = 260;

// ---------- Markup strings ----------

function ajanHali(a) {
  if (a.durum === "waiting") return "bekliyor";
  if (a.durum === "stopped") return "dur";
  return ["yaz", "tara", "don", "dusun"].includes(a.hareket) ? a.hareket : "dur";
}

function kagitIci(a, yazili) {
  if (a.hareket === "yaz" && a.durum === "working") return kagitSvg(yazili);
  if (a.hareket === "tara" && a.durum === "working") return kagitSvg(0, { soluk: true, mercek: true });
  return kagitSvg(0);
}

// One agent at the table: the mascot with its name and state, then its paper as a button.
export function ajanHtml(a, yazili = YAZILI_BASLANGIC) {
  const halka = a.durum === "working" ? "calisiyor" : a.durum === "waiting" ? "bekliyor" : "";
  const halkaHtml = halka ? `<span class="c-durum" data-durum="${halka}"></span>` : "";
  const yardim = (a.yardimcilar ?? []).map((h) => maskotSvg(h, "dur", 30)).join("");
  const fazla = a.yardimciFazla ? `<span class="ajan__fazla">${kac(a.yardimciFazla)}</span>` : "";
  const etiket = a.konu ? `${a.kim} ${a.soz}: ${a.konu}` : `${a.kim} ${a.soz}`;
  const k = kac(a.kagit);
  return `<div class="ajan" data-k="${k}" data-hal="${ajanHali(a)}"><div class="ajan__sira">${maskotSvg(a.aile, ajanHali(a))}${yardim}${fazla}</div>`
    + `<p class="ajan__ad"><b>${kac(a.kim)}</b>${halkaHtml}${kac(a.soz)}</p></div>`
    + `<button class="kagit" type="button" data-k="${k}" aria-label="${kac(etiket)}">${kagitIci(a, yazili)}</button>`;
}

function klasorHtml(k) {
  const asama = k.asama
    ? `${kac(k.asama.ad)}<i>${kac(METIN.masa.buradayiz)}</i>`
    : kac(k.sakin ?? "");
  return `<button class="klasor c-kart--tik${k.asama ? "" : " klasor--sakin"}" type="button" data-p="${kac(k.slug)}" aria-label="${kac(`${k.ad} ${METIN.masa.defteriAc}`)}">`
    + `${kagitlarSvg(Math.min(4, Math.ceil(k.sayi / 4)))}<span class="klasor__ad">${kac(k.ad)}</span><span class="klasor__tanim">${kac(k.tanim)}</span>`
    + `<span class="klasor__alt"><span class="klasor__asama">${asama}</span><span class="klasor__sayi"><b>${kac(k.sayi)}</b> ${METIN.masa.kagit}</span></span></button>`;
}

function asamaHtml(k) {
  return k.asama ? asamaSvg(k.asama.parcalar, asamaEtiketi(k.asama.parcalar, k.asama.ad)) : asamaSvg(null, METIN.masa.adimYok);
}

// A whole seat: stage ring, folder, agents with their papers. yazili: Map paper -> waves written.
export function koltukHtml(k, yazili = new Map()) {
  const ajanlar = (k.ajanlar ?? []).map((a) => ajanHtml(a, yazili.get(a.kagit) ?? YAZILI_BASLANGIC)).join("");
  return `<section class="koltuk" data-p="${kac(k.slug)}" aria-label="${kac(k.ad)}">${asamaHtml(k)}${klasorHtml(k)}<div class="is">${ajanlar}</div></section>`;
}

// The centre question's text lines (the ring is drawn apart because it turns). Empty when nobody asks.
export function soruHtml(s, dahaSayisi) {
  if (!s) return "";
  const etiket = `${METIN.soru.etiket} · ${s.proje}`.toLocaleUpperCase("tr");
  const daha = dahaSayisi > 0 ? `<p class="soru__alt soru__daha">${kac(soruDaha(dahaSayisi))}</p>` : "";
  return `<p class="soru__ust yazi-etiket">${kac(etiket)}</p><h1 class="soru__metin" id="soru-metin">${kac(s.metin)}</h1>`
    + `<p class="soru__alt"><b>${kac(s.kim)}</b> · ${kac(s.ne)}</p>${daha}`;
}

// The archive button and its list: old projects, then the projects that found no seat.
export function arsivModeli(arsiv, fazla) {
  if (!arsiv.length && !fazla.length) return null;
  const dugme = arsiv.length ? `${sayiYazi(arsiv.length)} ${METIN.arsiv.eskiProje}` : projeDaha(fazla.length);
  return {
    dugme,
    halka: Math.min(4, arsiv.length),
    baslik: arsiv.length && fazla.length ? projeDaha(fazla.length) : null,
    liste: [...arsiv.map((a) => ({ slug: a.slug, ad: a.name, grup: "arsiv" })), ...fazla.map((a) => ({ slug: a.slug, ad: a.name, grup: "fazla" }))],
  };
}

// ---------- Layout (pure) ----------

// W, H: the table's own size. kutular: measured folder sizes. ajanSayilari: agents per seat. soruSeat: index of the seat that is asked, or -1.
export function masaYerlesimi({ W, H, mod, kutular, ajanSayilari, soruSeat }) {
  if (mod === "dar") return { mod };
  const n = kutular.length;
  let Hm = H;
  let R;
  if (mod === "genis") R = Math.max(110, Math.min(Hm / 2 - 30, W / 2 - 340, 290));
  else {
    R = Math.min(W / 2 - 90, (Hm - 360) / 2, 310);
    if (R < 220) {
      R = 220;
      Hm = 2 * R + 360;
    }
  }
  const cx = W / 2;
  const cy = Hm / 2;
  const acilar = koltukAcilari(mod, n);
  const oturak = acilar.map((aci) => {
    const [x, y] = pol(cx, cy, R, aci);
    return { x, y, aci };
  });

  const kutu = oturak.map((o, i) => {
    const { w, h } = kutular[i];
    let x;
    let y;
    if (mod === "genis") {
      const sol = Math.cos((o.aci * Math.PI) / 180) < 0;
      x = sol ? o.x - 52 - w : o.x + 52;
      y = o.y - h / 2 + (o.y < cy ? -14 : 14);
      y = Math.max(8, Math.min(Hm - h - 8, y));
      x = Math.max(8, Math.min(W - w - 8, x));
    } else {
      x = o.x - w / 2 + (o.x < cx ? -24 : 24);
      x = o.x < cx ? Math.min(x, cx - w - 8) : Math.max(x, cx + 8);
      y = o.y < cy ? o.y - 46 - h : o.y + 46;
      x = Math.max(16, Math.min(W - w - 16, x));
    }
    return { x, y, w, h };
  });
  // De-overlap: in the wide layout each side is a column, in the tall layout each row is a line.
  const gruplar = new Map();
  oturak.forEach((o, i) => {
    const anahtar = mod === "genis" ? (o.x < cx ? "sol" : "sag") : o.y < cy ? "ust" : "alt";
    if (!gruplar.has(anahtar)) gruplar.set(anahtar, []);
    gruplar.get(anahtar).push(i);
  });
  for (const idler of gruplar.values()) {
    if (mod === "genis") {
      const yler = sutunYerlestir(idler.map((i) => ({ y: kutu[i].y, h: kutu[i].h })), 8, Hm - 8, 8);
      idler.forEach((i, j) => { kutu[i].y = yler[j]; });
    } else {
      const xler = sutunYerlestir(idler.map((i) => ({ y: kutu[i].x, h: kutu[i].w })), 16, W - 16, 12);
      idler.forEach((i, j) => { kutu[i].x = xler[j]; });
    }
  }

  const bag = oturak.map((o, i) => {
    const k = kutu[i];
    if (mod === "genis") {
      const sol = k.x < o.x;
      return { x1: o.x + (sol ? -40 : 40), y1: o.y, x2: sol ? k.x + k.w : k.x, y2: Math.max(k.y + 14, Math.min(k.y + k.h - 14, o.y)) };
    }
    const ust = k.y < o.y;
    return { x1: o.x, y1: o.y + (ust ? -40 : 40), x2: Math.max(k.x + 14, Math.min(k.x + k.w - 14, o.x)), y2: ust ? k.y + k.h : k.y };
  });

  // Agents and papers sit between the seat and the centre; a second agent of the same project goes 22 degrees further along.
  const ajan = oturak.map((o, i) => {
    const a = ((o.aci % 360) + 360) % 360;
    const hedef = a < 180 ? 90 : 270;
    const yon0 = a === hedef ? 1 : Math.sign(hedef - a);
    const yon = mod === "genis" ? yon0 : -yon0;
    return Array.from({ length: ajanSayilari[i] ?? 0 }, (_, j) => {
      const ka = a + yon * (14 + j * 22);
      const kagitAci = a + yon * (38 + j * 22);
      const [mx, my] = pol(cx, cy, R - 60, ka);
      const [gx, gy] = pol(cx, cy, R - 66, kagitAci);
      return { x: mx - 52, y: my - 30, gx: gx - 22, gy: gy - 29, ka: kagitAci, kr: R - 66, ters: gx < mx };
    });
  });

  const sw = Math.max(220, Math.min(2 * R * 0.8, 440));
  const kucuk = Hm < 620 || R < 270;
  // The ring sits on the side of the waiting seat, so the ember line never crosses the question text:
  // above the text for an upper seat, under it for a lower one (soru.y is then the block's bottom).
  const halkaPay = mod === "uzun" ? Math.min(92, R * 0.28) : kucuk ? 60 : 92;
  const alt = soruSeat >= 0 && !!oturak[soruSeat] && oturak[soruSeat].y > cy;
  // Under the text the ring sits lower, so the text block keeps clear of the agents at the upper seats.
  const halkaY = alt ? cy + (mod === "uzun" ? Math.min(120, R * 0.36) : kucuk ? 100 : 120) : cy - halkaPay;
  const soru = { x: cx - sw / 2, y: alt ? halkaY + 44 : halkaY - 44, w: sw, kucuk, alt, ipAci: -90, ip: null };
  let bekleyen = null;
  if (soruSeat >= 0 && oturak[soruSeat]) {
    const { x: ax, y: ay } = oturak[soruSeat];
    soru.ipAci = (Math.atan2(ay - halkaY, ax - cx) * DERECE);
    const L = Math.hypot(ax - cx, ay - halkaY) || 1;
    const ux = (ax - cx) / L;
    const uy = (ay - halkaY) / L;
    soru.ip = { x1: cx + ux * 8, y1: halkaY + uy * 8, x2: ax - ux * 37, y2: ay - uy * 37 };
    const yol = Math.min(118, L * 0.55); // far enough from the seat that the name clears its stage ring
    const px = ax - ux * yol;
    const py = ay - uy * yol;
    let dx = -uy;
    let dy = ux;
    if (dy < 0) [dx, dy] = [-dx, -dy];
    // the mascot steps off the line a little, so the line passes beside its name, not through it
    bekleyen = { x: px + dx * 26 - 52, y: py + dy * 26 - 30, gx: px - dx * 64 - 22, gy: py - dy * 64 - 29, ka: null, kr: null, ters: false };
  }
  return {
    mod, cx, cy, R, H: Hm, oturak, kutu, bag, ajan, soru, bekleyen,
    arsiv: { x: Math.min(cx + R - 1.5, W - 136), y: cy - 10 },
  };
}

// The drawn table: guide rings, ruler, the wave, the C rim, seat hollows, links, the ember line. Numbers only.
export function planSvg(y) {
  if (y.mod === "dar") return "";
  const { cx, cy, R } = y;
  let s = "";
  [R * 0.36, (R * 2) / 3, R + 64, R + 150, R + 270, R + 420].forEach((r) => { s += `<circle class="rehber" cx="${f(cx)}" cy="${f(cy)}" r="${f(r)}"/>`; });
  for (let a = 0; a < 360; a += 7.5) {
    const uzun = a % 45 === 0;
    const [x0, y0] = pol(cx, cy, R + 16, a);
    const [x1, y1] = pol(cx, cy, R + (uzun ? 34 : 24), a);
    s += `<line class="${uzun ? "cetvel-uzun" : "cetvel"}" x1="${f(x0)}" y1="${f(y0)}" x2="${f(x1)}" y2="${f(y1)}"/>`;
  }
  const w = R / 3;
  s += `<path class="dalga" d="M${f(cx - w)} ${f(cy)}A${f(w)} ${f(w)} 0 0 1 ${f(cx + w)} ${f(cy)}A${f(w)} ${f(w)} 0 0 0 ${f(cx + 3 * w)} ${f(cy)}"/>`;
  s += `<path class="kenar" transform="translate(${f(cx)} ${f(cy)}) rotate(45)" d="M${f(R)} 0A${f(R)} ${f(R)} 0 1 1 0 ${f(-R)}"/>`;
  for (const o of y.oturak) s += `<circle class="oyuk" cx="${f(o.x)}" cy="${f(o.y)}" r="40"/>`;
  for (const b of y.bag) s += `<line class="bag" x1="${f(b.x1)}" y1="${f(b.y1)}" x2="${f(b.x2)}" y2="${f(b.y2)}"/>`;
  if (y.soru.ip) {
    const p = y.soru.ip;
    s += `<line class="ip" style="stroke:var(--kor)" x1="${f(p.x1)}" y1="${f(p.y1)}" x2="${f(p.x2)}" y2="${f(p.y2)}"/>`;
  }
  return s;
}

// ---------- The table ----------

export function masaKur(kok, { defterAc }) {
  const belge = kok.ownerDocument;
  const pencere = belge.defaultView;
  const azHareket = pencere.matchMedia("(prefers-reduced-motion: reduce)");
  const bul = (s) => kok.querySelector(s);
  const plan = bul("#plan");
  const soruEl = bul("#soru");
  const halkaEl = bul("#soru-halka");
  const arsivEl = bul("#arsiv");
  const listeEl = bul("#arsiv-liste");
  const isaretEl = bul("#ornek-isaret");
  const ipucu = bul("#ipucu");
  const baslikEl = belge.createElement("h1");
  baslikEl.className = "gizli";
  baslikEl.textContent = METIN.masa.baslik;
  kok.insertBefore(baslikEl, kok.firstChild);

  const S = {
    model: null, yer: null, koltuk: new Map(), yazili: new Map(), konum: new Map(), beklet: new Set(),
    dalga: null, rz: 0, not: null, notEl: null, ipucuSahibi: null, zamanlar: new Set(), arsivImza: "", soruImza: "", durdu: false,
  };

  const parcala = (html) => {
    const t = belge.createElement("template");
    t.innerHTML = html;
    return [...t.content.children];
  };
  const bekle = (ms) => new Promise((coz) => {
    const z = setTimeout(() => { S.zamanlar.delete(z); coz(); }, ms);
    S.zamanlar.add(z);
  });
  const ajanlar = (el) => [...el.querySelectorAll(".ajan")];
  const kagitlar = (el) => [...el.querySelectorAll(".kagit")];
  const bulK = (liste, id) => liste.find((e) => e.dataset.k === id);
  const yerle = (el, x, y) => { el.style.left = `${f(x)}px`; el.style.top = `${f(y)}px`; };

  // ----- patching one seat -----
  function klasorGuncelle(el, k) {
    const klasor = el.querySelector(".klasor");
    klasor.classList.toggle("klasor--sakin", !k.asama);
    klasor.setAttribute("aria-label", `${k.ad} ${METIN.masa.defteriAc}`);
    klasor.querySelector(".klasor__ad").textContent = k.ad;
    klasor.querySelector(".klasor__tanim").textContent = k.tanim ?? "";
    const as = klasor.querySelector(".klasor__asama");
    as.textContent = k.asama ? k.asama.ad : (k.sakin ?? "");
    if (k.asama) {
      const i = belge.createElement("i");
      i.textContent = METIN.masa.buradayiz;
      as.appendChild(i);
    }
    const kagitIs = kagitlarSvg(Math.min(4, Math.ceil(k.sayi / 4)));
    if (el.dataset.kagitlar !== kagitIs) {
      klasor.querySelector(".klasor__kagitlar").replaceWith(...parcala(kagitIs));
      el.dataset.kagitlar = kagitIs;
    }
    if (!S.beklet.has(k.slug)) sayiYaz(el, k.sayi);
  }
  function sayiYaz(el, sayi) {
    const s = el.querySelector(".klasor__sayi");
    const b = belge.createElement("b");
    b.textContent = String(sayi);
    s.textContent = ` ${METIN.masa.kagit}`;
    s.prepend(b);
  }

  function ajanlariYama(el, k, olaylar, yeniler, ucacaklar) {
    const kap = el.querySelector(".is");
    for (const a of k.ajanlar) {
      if (!S.yazili.has(a.kagit)) S.yazili.set(a.kagit, yeniler.has(a.kagit) && !azHareket.matches ? 0 : YAZILI_BASLANGIC);
      const imza = ajanHtml(a, 0);
      const eskiA = bulK(ajanlar(el), a.kagit);
      const eskiK = bulK(kagitlar(el), a.kagit);
      if (!eskiA || !eskiK) {
        const [yeniA, yeniK] = parcala(ajanHtml(a, S.yazili.get(a.kagit)));
        yeniA.dataset.imza = imza;
        if (yeniler.has(a.kagit) && !azHareket.matches) yeniK.classList.add("gel");
        kap.append(yeniA, yeniK);
      } else if (eskiA.dataset.imza !== imza) {
        const [yeniA, yeniK] = parcala(ajanHtml(a, S.yazili.get(a.kagit)));
        yeniA.dataset.imza = imza;
        eskiA.replaceWith(yeniA);
        eskiK.innerHTML = yeniK.innerHTML;
        eskiK.setAttribute("aria-label", yeniK.getAttribute("aria-label"));
      }
      const kg = bulK(kagitlar(el), a.kagit);
      kg.dataset.konu = a.konu || a.soz;
      kg.dataset.ne = a.ne;
      kg.dataset.bekleyen = a.durum === "waiting" && !a.soruyor ? "1" : "";
    }
    const var_ = new Set(k.ajanlar.map((a) => a.kagit));
    for (const a of ajanlar(el)) if (!var_.has(a.dataset.k)) a.remove();
    for (const kg of kagitlar(el)) {
      if (var_.has(kg.dataset.k) || kg.dataset.ucuyor) continue;
      if (ucacaklar.has(kg.dataset.k) && !azHareket.matches && !belge.hidden && S.yer?.mod) ucur(k.slug, kg);
      else kg.remove();
    }
  }

  // ----- filing: the finished paper travels to its folder -----
  async function ucur(slug, kg) {
    kg.dataset.ucuyor = "1";
    S.beklet.add(slug);
    const el = S.koltuk.get(slug);
    try {
      const mr = kok.getBoundingClientRect();
      const r0 = kg.getBoundingClientRect();
      const x0 = r0.left - mr.left + 22;
      const y0 = r0.top - mr.top + 29;
      const kr = el.querySelector(".klasor").getBoundingClientRect();
      const hx = kr.left - mr.left + 50;
      const hy = kr.top - mr.top;
      const kf = [];
      const konum = S.konum.get(kg.dataset.k);
      const sira = S.model.koltuklar.findIndex((k) => k.slug === slug);
      if (S.yer.mod !== "dar" && konum && S.yer.oturak[sira]) {
        const { cx, cy } = S.yer;
        const a1 = S.yer.oturak[sira].aci;
        let fark = ((a1 - konum.ka) % 360 + 540) % 360 - 180;
        for (let i = 0; i <= 10; i++) {
          const [x, y] = pol(cx, cy, konum.kr, konum.ka + (fark * i) / 10);
          kf.push({ transform: `translate(${f(x - x0)}px, ${f(y - y0)}px)`, offset: (0.62 * i) / 10, easing: "linear" });
        }
      } else kf.push({ transform: "translate(0,0)", offset: 0, easing: "linear" });
      kf.push({ transform: `translate(${f(hx - x0)}px, ${f(hy - 34 - y0)}px)`, offset: 0.82, easing: "cubic-bezier(.4,0,1,1)" });
      kf.push({ transform: `translate(${f(hx - x0)}px, ${f(hy + 40 - y0)}px)`, offset: 1 });
      kf[0].offset = 0;
      const an = kg.animate(kf, { duration: TASIMA_MS, fill: "forwards" });
      await an.finished;
      kg.style.visibility = "hidden";
      S.beklet.delete(slug);
      const k = S.model.koltuklar.find((q) => q.slug === slug);
      if (k && el.isConnected) sayiYaz(el, k.sayi);
      const klasor = el.querySelector(".klasor");
      klasor.classList.add("aldi");
      await bekle(KESIK_MS);
      klasor.classList.remove("aldi");
    } catch {
      // the element or the page went away mid-flight; the count still has to be right
    }
    S.beklet.delete(slug);
    const k = S.model?.koltuklar.find((q) => q.slug === slug);
    if (k && el.isConnected) sayiYaz(el, k.sayi);
    kg.remove();
  }

  // ----- the centre -----
  function merkezGoster() {
    const s = S.model?.sorular[0] ?? null;
    soruEl.hidden = !s || S.not !== null;
    baslikEl.hidden = !!s && S.not === null;
  }
  function soruYaz() {
    const m = S.model;
    const s = m.sorular[0] ?? null;
    const html = soruHtml(s, m.sorular.length - 1);
    if (html !== S.soruImza) {
      for (const c of [...soruEl.children]) if (c !== halkaEl) c.remove();
      soruEl.append(...parcala(html));
      S.soruImza = html;
    }
    merkezGoster();
  }

  // ----- the archive -----
  function arsivYaz() {
    const a = arsivModeli(S.model.arsiv, S.model.fazla);
    const imza = JSON.stringify(a);
    if (imza === S.arsivImza) return;
    S.arsivImza = imza;
    arsivEl.hidden = !a;
    if (!a) { listeEl.hidden = true; return; }
    arsivEl.textContent = "";
    if (a.halka) {
      const halkalar = Array.from({ length: a.halka }, (_, i) => `<circle cx="${10 + i * 28}" cy="10" r="8.5"/>`).join("");
      arsivEl.append(...parcala(`<svg viewBox="0 0 104 20" aria-hidden="true">${halkalar}</svg>`));
    }
    const yazi = belge.createElement("span");
    yazi.textContent = a.dugme;
    arsivEl.append(yazi);
    arsivEl.setAttribute("aria-expanded", String(!listeEl.hidden));
    listeEl.textContent = "";
    let baslikYazildi = false;
    for (const o of a.liste) {
      if (o.grup === "fazla" && a.baslik && !baslikYazildi) {
        const p = belge.createElement("p");
        p.className = "yazi-etiket";
        p.textContent = a.baslik;
        listeEl.append(p);
        baslikYazildi = true;
      }
      const b = belge.createElement("button");
      b.type = "button";
      b.className = "c-dugme c-dugme--k c-dugme--hayalet";
      b.dataset.p = o.slug;
      b.textContent = o.ad;
      listeEl.append(b);
    }
  }
  function listeKonumla() {
    if (!S.yer || S.yer.mod === "dar") { listeEl.style.left = ""; listeEl.style.top = ""; return; }
    const W = kok.clientWidth;
    const x = Math.max(8, Math.min(W - 216, S.yer.arsiv.x));
    let y = S.yer.arsiv.y + 36;
    if (y + listeEl.offsetHeight > S.yer.H - 8) y = Math.max(8, S.yer.arsiv.y - listeEl.offsetHeight - 8);
    yerle(listeEl, x, y);
  }
  function listeKapat() {
    listeEl.hidden = true;
    arsivEl.setAttribute("aria-expanded", "false");
  }

  // ----- placing everything -----
  function yerlestir() {
    const m = S.model;
    if (!m) return;
    const mod = kip(pencere.innerWidth, pencere.innerHeight, m.koltuklar.length);
    belge.body.dataset.mod = mod;
    kok.classList.toggle("mutlak", mod !== "dar");
    kok.style.height = "";
    belge.body.style.overflow = "";
    const soruVar = m.sorular.length > 0;
    const secili = (e) => !e.dataset.ucuyor;
    if (mod === "dar") {
      for (const e of kok.querySelectorAll(".asama, .klasor, .ajan, .kagit, .soru, .arsiv, .arsiv-liste")) if (secili(e)) { e.style.left = ""; e.style.top = ""; }
      soruEl.style.width = "";
      plan.textContent = "";
      halkaEl.innerHTML = korHalka(90, soruVar ? "kor" : "cizgi");
      S.yer = { mod };
    } else {
      const W = kok.clientWidth || pencere.innerWidth;
      const H = kok.clientHeight || pencere.innerHeight - 56;
      const seatler = m.koltuklar.map((k) => S.koltuk.get(k.slug));
      const y = masaYerlesimi({
        W, H, mod,
        kutular: seatler.map((e) => { const k = e.querySelector(".klasor"); return { w: k.offsetWidth, h: k.offsetHeight }; }),
        ajanSayilari: m.koltuklar.map((k) => k.ajanlar.length),
        soruSeat: soruVar ? m.koltuklar.findIndex((k) => k.slug === m.sorular[0].slug) : -1,
      });
      S.yer = y;
      if (y.H !== H) { kok.style.height = `${f(y.H)}px`; belge.body.style.overflow = "auto"; }
      plan.setAttribute("viewBox", `0 0 ${f(W)} ${f(y.H)}`);
      plan.innerHTML = planSvg(y);
      soruEl.style.width = `${f(y.soru.w)}px`;
      soruEl.classList.toggle("kucuk", y.soru.kucuk);
      soruEl.classList.toggle("alt", y.soru.alt);
      yerle(soruEl, y.soru.x, y.soru.alt ? y.soru.y - soruEl.offsetHeight : y.soru.y);
      halkaEl.innerHTML = korHalka(y.soru.ipAci, soruVar ? "kor" : "cizgi");
      m.koltuklar.forEach((k, i) => {
        const el = seatler[i];
        const o = y.oturak[i];
        yerle(el.querySelector(".asama"), o.x - 36, o.y - 36);
        yerle(el.querySelector(".klasor"), y.kutu[i].x, y.kutu[i].y);
        const ajs = ajanlar(el);
        const kgs = kagitlar(el);
        k.ajanlar.forEach((a, j) => {
          const yer = (a.durum === "waiting" && !a.soruyor && y.bekleyen && m.sorular[0]?.slug === k.slug) ? y.bekleyen : y.ajan[i][j];
          const aj = bulK(ajs, a.kagit);
          const kg = bulK(kgs, a.kagit);
          if (!yer || !aj || !kg) return;
          if (secili(aj)) { yerle(aj, yer.x, yer.y); aj.classList.toggle("ajan--ters", yer.ters); }
          if (secili(kg)) yerle(kg, yer.gx, yer.gy);
          if (yer.ka != null) S.konum.set(a.kagit, { ka: yer.ka, kr: yer.kr });
        });
      });
      yerle(arsivEl, y.arsiv.x, y.arsiv.y);
    }
    listeKonumla();
    belge.documentElement.classList.add("hazir");
  }

  // ----- motion: waves on the paper, one more every two seconds while someone writes -----
  function dalgaYaz() {
    if (!S.model) return;
    for (const k of S.model.koltuklar) {
      const el = S.koltuk.get(k.slug);
      for (const a of k.ajanlar) {
        if (a.hareket !== "yaz" || a.durum !== "working") continue;
        const n = S.yazili.get(a.kagit) ?? YAZILI_BASLANGIC;
        if (n >= YAZILI_EN_COK) continue;
        const kg = bulK(kagitlar(el), a.kagit);
        const d = kg?.querySelectorAll(".d")[n];
        if (!d) continue;
        d.classList.add("yazili");
        S.yazili.set(a.kagit, n + 1);
        const aj = bulK(ajanlar(el), a.kagit);
        if (aj) {
          aj.classList.remove("yaziyor");
          void aj.offsetWidth;
          aj.classList.add("yaziyor");
        }
      }
    }
  }
  function zamanlayici() {
    const yazan = !!S.model?.koltuklar.some((k) => k.ajanlar.some((a) => a.hareket === "yaz" && a.durum === "working"));
    const ac = yazan && !azHareket.matches && !belge.hidden && !S.durdu;
    if (ac && !S.dalga) S.dalga = setInterval(dalgaYaz, DALGA_MS);
    else if (!ac && S.dalga) { clearInterval(S.dalga); S.dalga = null; }
  }

  // ----- the tooltip on papers -----
  function ipucuYaz(hedef) {
    ipucu.textContent = "";
    const p = belge.createElement("p");
    p.textContent = hedef.dataset.konu ?? "";
    ipucu.append(p);
    if (hedef.dataset.ne) {
      const s = belge.createElement("small");
      s.textContent = hedef.dataset.ne;
      ipucu.append(s);
    }
  }
  function ipucuGoster(hedef) {
    ipucuYaz(hedef);
    ipucu.hidden = false;
    ipucu.classList.remove("gel");
    void ipucu.offsetWidth;
    ipucu.classList.add("gel");
    const mr = kok.getBoundingClientRect();
    const hr = hedef.getBoundingClientRect();
    const iw = ipucu.offsetWidth;
    const ih = ipucu.offsetHeight;
    let x = hr.left - mr.left + hr.width / 2 - iw / 2;
    let y = hr.top - mr.top - ih - 12;
    if (y < 4) y = hr.bottom - mr.top + 12;
    x = Math.max(8, Math.min(mr.width - iw - 8, x));
    yerle(ipucu, x, y);
    S.ipucuSahibi = hedef;
  }
  function ipucuGizle(hedef) {
    if (!hedef || hedef === S.ipucuSahibi) { ipucu.hidden = true; S.ipucuSahibi = null; }
  }

  // ----- events -----
  const dinle = [];
  const ekle = (hedef, tur, fn) => { hedef.addEventListener(tur, fn); dinle.push([hedef, tur, fn]); };
  const kagidi = (e) => e.target?.closest?.(".kagit");
  ekle(kok, "pointerover", (e) => { const g = kagidi(e); if (g) ipucuGoster(g); });
  ekle(kok, "pointerout", (e) => { const g = kagidi(e); if (g && !g.contains(e.relatedTarget)) ipucuGizle(g); });
  ekle(kok, "focusin", (e) => { const g = kagidi(e); if (g) ipucuGoster(g); });
  ekle(kok, "focusout", (e) => { const g = kagidi(e); if (g) ipucuGizle(g); });
  ekle(kok, "click", (e) => {
    const g = kagidi(e);
    if (g && (S.ipucuSahibi !== g || ipucu.hidden)) ipucuGoster(g);
    const kl = e.target?.closest?.(".klasor");
    if (kl) defterAc(kl.dataset.p);
    const ar = e.target?.closest?.("#arsiv-liste [data-p]");
    if (ar) { listeKapat(); defterAc(ar.dataset.p); }
  });
  ekle(arsivEl, "click", () => {
    listeEl.hidden = !listeEl.hidden;
    arsivEl.setAttribute("aria-expanded", String(!listeEl.hidden));
    if (!listeEl.hidden) listeKonumla();
  });
  ekle(belge, "pointerdown", (e) => {
    if (!e.target.closest?.(".kagit, .klasor")) ipucuGizle();
    if (!e.target.closest?.("#arsiv, #arsiv-liste")) listeKapat();
  });
  ekle(belge, "keydown", (e) => { if (e.key === "Escape") { ipucuGizle(); listeKapat(); } });
  ekle(belge, "visibilitychange", zamanlayici);
  ekle(pencere, "resize", () => {
    pencere.cancelAnimationFrame(S.rz);
    S.rz = pencere.requestAnimationFrame(() => { yerlestir(); ipucuGizle(); });
  });

  // ----- the public side -----
  function ciz(model, olaylar = []) {
    S.model = model;
    const gun = belge.getElementById("gun");
    if (gun) {
      const b = belge.createElement("b");
      b.textContent = model.gun.tarih;
      gun.textContent = ` · ${model.gun.satir}`;
      gun.prepend(b);
    }
    kok.setAttribute("aria-label", `${METIN.masa.baslik}: ${sayiYazi(model.koltuklar.length + model.fazla.length)} ${METIN.masa.proje}`);
    const yeniler = new Set(olaylar.filter((o) => o.tur === "yeni").map((o) => o.kagit));
    const ucacaklar = new Set(olaylar.filter((o) => o.tur === "dosyalandi").map((o) => o.kagit));

    const var_ = new Set(model.koltuklar.map((k) => k.slug));
    for (const [slug, el] of S.koltuk) if (!var_.has(slug)) { el.remove(); S.koltuk.delete(slug); }
    for (const k of model.koltuklar) {
      let el = S.koltuk.get(k.slug);
      if (!el) {
        [el] = parcala(koltukHtml({ ...k, ajanlar: [] }));
        el.dataset.kagitlar = kagitlarSvg(Math.min(4, Math.ceil(k.sayi / 4)));
        kok.insertBefore(el, arsivEl);
        S.koltuk.set(k.slug, el);
      }
      const asama = asamaHtml(k);
      if (el.dataset.asama !== asama) {
        el.querySelector(".asama").replaceWith(...parcala(asama));
        el.dataset.asama = asama;
      }
      klasorGuncelle(el, k);
      ajanlariYama(el, k, olaylar, yeniler, ucacaklar);
    }
    let ref = arsivEl;
    for (let i = model.koltuklar.length - 1; i >= 0; i--) {
      const el = S.koltuk.get(model.koltuklar[i].slug);
      if (el.nextElementSibling !== ref) kok.insertBefore(el, ref);
      ref = el;
    }
    const kagitVar = new Set(model.koltuklar.flatMap((k) => k.ajanlar.map((a) => a.kagit)));
    for (const id of [...S.yazili.keys()]) if (!kagitVar.has(id) && ![...kok.querySelectorAll(".kagit")].some((e) => e.dataset.k === id)) { S.yazili.delete(id); S.konum.delete(id); }

    soruYaz();
    arsivYaz();
    yerlestir();
    zamanlayici();
    if (S.ipucuSahibi && !ipucu.hidden) ipucuYaz(S.ipucuSahibi);
  }

  return {
    ciz,
    merkezNot(metin) {
      S.not = metin || null;
      if (S.not && !S.notEl) {
        S.notEl = belge.createElement("p");
        S.notEl.className = "merkez-not";
        soruEl.after(S.notEl);
      }
      if (S.notEl) {
        S.notEl.hidden = !S.not;
        S.notEl.textContent = S.not ?? "";
      }
      if (S.model) merkezGoster();
      else { soruEl.hidden = true; baslikEl.hidden = false; }
    },
    ornekIsaret(metin) {
      isaretEl.textContent = metin ?? "";
      isaretEl.hidden = !metin;
    },
    sureleriYenile(model) {
      ciz(model, []);
    },
    durdur() {
      S.durdu = true;
      if (S.dalga) clearInterval(S.dalga);
      S.dalga = null;
      for (const z of S.zamanlar) clearTimeout(z);
      S.zamanlar.clear();
      pencere.cancelAnimationFrame(S.rz);
      for (const [h, t, fn] of dinle) h.removeEventListener(t, fn);
    },
  };
}
