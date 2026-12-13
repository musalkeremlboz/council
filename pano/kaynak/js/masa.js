// masa: the board DOM - render, place, drag, tooltip, motion, filing, top question, archive, rail.
// Pure parts (markup strings, the drawing) are exported for tests; masaKur does the DOM work.
// Every value from the record reaches markup through kac() and reaches the DOM through textContent or setAttribute.
import { METIN, kac, sayiYazi } from "./metin.js";
import { f, kip } from "./geometri.js";
import { TAHTA_ARA, TAHTA_KENAR, tahtaDuzeni, bosYer, ustUsteMi, kaydiBirlestir, tahtaDeposu } from "./tahta.js";
import { soruDaha, projeDaha } from "./model.js";
import { maskotSvg, kagitSvg, asamaSvg, kagitlarSvg, korHalka, asamaEtiketi } from "./cizim.js";

const DERECE = 180 / Math.PI;
const YAZILI_BASLANGIC = 2;
const YAZILI_EN_COK = 4;
const DALGA_MS = 1200;
const TASIMA_MS = 840;
const SURUKLEME_ESIK = 5; // pointer moves under this many pixels are a click
const KLAVYE_ADIM = 24;
const SORU_EN = 560;
const OKLAR = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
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

// A whole unit: stage ring and folder (the handle), then the agents with their papers beside them. yazili: Map paper -> waves written.
export function koltukHtml(k, yazili = new Map()) {
  const ajanlar = (k.ajanlar ?? []).map((a) => ajanHtml(a, yazili.get(a.kagit) ?? YAZILI_BASLANGIC)).join("");
  return `<section class="koltuk birim" data-p="${kac(k.slug)}" aria-label="${kac(k.ad)}"><div class="birim__tut">${asamaHtml(k)}${klasorHtml(k)}</div><div class="is">${ajanlar}</div></section>`;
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

// ---------- The drawing (pure) ----------

// The board's background: faint rings round the middle, the big open C at the bottom right with its mouth facing out,
// and the one ember line from the question ring to its unit (ip = {x1, y1, x2, y2}). W, H: the board's width and visible height.
export function tahtaSvg({ W, H, ip }) {
  const m = Math.min(W, H);
  let s = "";
  [0.22, 0.4, 0.62, 0.88, 1.2].forEach((o) => { s += `<circle class="rehber" cx="${f(W / 2)}" cy="${f(H / 2)}" r="${f(m * o)}"/>`; });
  const R = m * 0.34;
  s += `<path class="kenar" transform="translate(${f(W - R * 0.45)} ${f(H - R * 0.45)}) rotate(90)" d="M${f(R)} 0A${f(R)} ${f(R)} 0 1 1 0 ${f(-R)}"/>`;
  if (ip) s += `<line class="ip" style="stroke:var(--kor)" x1="${f(ip.x1)}" y1="${f(ip.y1)}" x2="${f(ip.x2)}" y2="${f(ip.y2)}"/>`;
  return s;
}

// ---------- The board ----------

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
  const duzenEl = bul("#duzen");
  const isaretEl = bul("#ornek-isaret");
  const ipucu = bul("#ipucu");
  const baslikEl = belge.createElement("h1");
  baslikEl.className = "gizli";
  baslikEl.textContent = METIN.masa.baslik;
  kok.insertBefore(baslikEl, kok.firstChild);
  duzenEl.textContent = METIN.masa.duzenSifirla;
  const depo = tahtaDeposu(pencere);

  const S = {
    model: null, mod: "", koltuk: new Map(), yazili: new Map(), beklet: new Set(),
    dalga: null, rz: 0, not: null, notEl: null, ipucuSahibi: null, zamanlar: new Set(), arsivImza: "", soruImza: "", durdu: false,
    W: 0, Hg: 0, H: 0, yerler: new Map(), engeller: [], arsivYer: null,
    kayit: depo.oku(), tut: null, yutZaman: -Infinity,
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
    for (const a of ajanlar(el)) {
      if (var_.has(a.dataset.k)) continue;
      // a paper about to fly stays where it is: out of the unit's flow, so the others do not shift under it
      const kg = bulK(kagitlar(el), a.dataset.k);
      if (kg && S.mod === "tahta" && ucacaklar.has(kg.dataset.k)) { kg.style.left = `${kg.offsetLeft}px`; kg.style.top = `${kg.offsetTop}px`; kg.classList.add("havada"); }
      a.remove();
    }
    for (const kg of kagitlar(el)) {
      if (var_.has(kg.dataset.k) || kg.dataset.ucuyor) continue;
      if (ucacaklar.has(kg.dataset.k) && !azHareket.matches && !belge.hidden && S.mod) ucur(k.slug, kg);
      else kg.remove();
    }
  }

  // ----- filing: the finished paper travels to its folder -----
  async function ucur(slug, kg) {
    kg.dataset.ucuyor = "1";
    S.beklet.add(slug);
    const el = S.koltuk.get(slug);
    kg.querySelectorAll(".d").forEach((d) => d.classList.add("yazili")); // the last wave is complete: the paper never flies blank
    try {
      const mr = kok.getBoundingClientRect();
      const r0 = kg.getBoundingClientRect();
      const x0 = r0.left - mr.left + 22;
      const y0 = r0.top - mr.top + 29;
      const kr = el.querySelector(".klasor").getBoundingClientRect();
      const hx = kr.left - mr.left + 50;
      const hy = kr.top - mr.top;
      const kf = [
        { transform: "translate(0,0)", offset: 0, easing: "linear" },
        { transform: `translate(${f(hx - x0)}px, ${f(hy - 34 - y0)}px)`, offset: 0.82, easing: "cubic-bezier(.4,0,1,1)" },
        { transform: `translate(${f(hx - x0)}px, ${f(hy + 40 - y0)}px)`, offset: 1 },
      ];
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
    if (S.mod !== "tahta" || !S.arsivYer) { listeEl.style.left = ""; listeEl.style.top = ""; return; }
    const lw = listeEl.offsetWidth;
    const lh = listeEl.offsetHeight;
    const a = S.arsivYer;
    const x = Math.max(TAHTA_KENAR, Math.min(S.W - lw - TAHTA_KENAR, a.x + a.w - lw));
    let y = a.y - lh - TAHTA_KENAR; // above the button: it sits at the bottom of the board
    if (y < TAHTA_KENAR) y = a.y + a.h + TAHTA_KENAR;
    yerle(listeEl, x, y);
  }
  function listeKapat() {
    listeEl.hidden = true;
    arsivEl.setAttribute("aria-expanded", "false");
  }

  // ----- placing everything -----
  const gorunur = (el) => !el.hidden && el.offsetWidth > 0;
  const birimKutular = (haric) => {
    for (const slug of [...S.yerler.keys()]) if (!S.koltuk.has(slug)) S.yerler.delete(slug); // a project that left during a drag
    return [...S.yerler].filter(([slug]) => slug !== haric).map(([slug, p]) => {
      const el = S.koltuk.get(slug);
      return { x: p.x, y: p.y, w: el.offsetWidth, h: el.offsetHeight };
    });
  };

  // The ember line runs from the middle of the question ring to the stage ring of the asking unit.
  function ipHesapla(soruVar) {
    const slug = S.model.sorular[0]?.slug;
    const asama = soruVar && S.koltuk.get(slug)?.querySelector(".asama");
    if (!asama || soruEl.hidden) return null;
    const mr = kok.getBoundingClientRect();
    const a = halkaEl.getBoundingClientRect();
    const b = asama.getBoundingClientRect();
    const x1 = a.left - mr.left + a.width / 2;
    const y1 = a.top - mr.top + a.height / 2;
    const x2 = b.left - mr.left + b.width / 2;
    const y2 = b.top - mr.top + b.height / 2;
    const L = Math.hypot(x2 - x1, y2 - y1);
    if (L < 90) return null;
    const ux = (x2 - x1) / L;
    const uy = (y2 - y1) / L;
    return { x1: x1 + ux * 36, y1: y1 + uy * 36, x2: x2 - ux * 40, y2: y2 - uy * 40, aci: Math.atan2(uy, ux) * DERECE };
  }

  function dar() {
    for (const e of kok.querySelectorAll(".birim, .soru, .arsiv, .arsiv-liste, #duzen, .taslak")) { e.style.left = ""; e.style.top = ""; e.style.width = ""; e.style.maxWidth = ""; }
    for (const k of kok.querySelectorAll(".klasor")) { k.removeAttribute("title"); k.removeAttribute("aria-description"); }
    plan.textContent = "";
    duzenEl.hidden = true;
    halkaEl.innerHTML = korHalka(90, S.model.sorular.length ? "kor" : "cizgi");
    S.yerler = new Map();
    S.engeller = [];
    S.arsivYer = null;
  }

  function yerlestir() {
    const m = S.model;
    if (!m) return;
    if (S.tut?.surdu) return; // a unit in the hand is not moved under the pointer; the drop places everything again
    const mod = kip(pencere.innerWidth);
    S.mod = mod;
    belge.body.dataset.mod = mod;
    kok.classList.toggle("mutlak", mod === "tahta");
    if (mod === "dar") { kok.style.height = ""; belge.body.style.overflow = ""; dar(); listeKonumla(); belge.documentElement.classList.add("hazir"); return; }

    const soruVar = m.sorular.length > 0;
    // The visible height comes from the window, so a grown board is never collapsed to measure it (that would reset the scroll).
    const Hg = Math.max(200, pencere.innerHeight - kok.offsetTop);
    for (let tur = 0; tur < 3; tur++) {
      const W = kok.clientWidth || pencere.innerWidth;
      const engeller = [];
      let ust = TAHTA_KENAR;
      // the question: top centre, an obstacle
      if (!soruEl.hidden) {
        const sw = Math.min(SORU_EN, W - 32);
        soruEl.style.width = `${f(sw)}px`;
        soruEl.classList.toggle("kucuk", Hg < 700);
        yerle(soruEl, Math.round((W - sw) / 2), TAHTA_KENAR);
        const q = { x: Math.round((W - sw) / 2), y: TAHTA_KENAR, w: sw, h: soruEl.offsetHeight };
        engeller.push(q);
        ust = q.y + q.h + TAHTA_ARA;
      }
      // the archive button: bottom right of the visible board; the reset button: bottom left
      S.arsivYer = null;
      duzenEl.hidden = Object.keys(S.kayit).length === 0;
      let yanlar = 0;
      for (const [el, sag] of [[arsivEl, true], [duzenEl, false]]) {
        if (!gorunur(el)) continue;
        const w = el.offsetWidth;
        const h = el.offsetHeight;
        const kutu = { x: sag ? W - w - TAHTA_KENAR : TAHTA_KENAR, y: Hg - h - TAHTA_KENAR, w, h };
        yerle(el, kutu.x, kutu.y);
        engeller.push(kutu);
        if (sag) S.arsivYer = kutu;
        yanlar = Math.max(yanlar, w);
      }
      // the sample note: bottom centre, between the two buttons
      if (!isaretEl.hidden) {
        isaretEl.style.maxWidth = `${f(Math.max(160, W - 2 * (yanlar + 40)))}px`;
        const w = isaretEl.offsetWidth;
        const h = isaretEl.offsetHeight;
        const kutu = { x: Math.round((W - w) / 2), y: Hg - h - TAHTA_KENAR, w, h };
        yerle(isaretEl, kutu.x, kutu.y);
        engeller.push(kutu);
      }
      const birimler = m.koltuklar.map((k) => { const e = S.koltuk.get(k.slug); return { slug: k.slug, w: e.offsetWidth, h: e.offsetHeight }; });
      const { yerler, H } = tahtaDuzeni({ W, Hg, ust, birimler, kayitli: S.kayit, engeller });
      for (const [slug, p] of yerler) yerle(S.koltuk.get(slug), p.x, p.y);
      Object.assign(S, { W, Hg, H, yerler, engeller });
      const yukseklik = H > Hg ? `${f(H)}px` : "";
      if (kok.style.height !== yukseklik) kok.style.height = yukseklik;
      belge.body.style.overflow = H > Hg ? "auto" : "";
      if ((kok.clientWidth || W) === W) break; // a scrollbar that just appeared narrows the board: place again
    }

    const ip = ipHesapla(soruVar);
    halkaEl.innerHTML = korHalka(ip ? ip.aci : 90, ip ? "kor" : "cizgi");
    plan.setAttribute("viewBox", `0 0 ${f(S.W)} ${f(S.H)}`);
    plan.innerHTML = tahtaSvg({ W: S.W, H: S.Hg, ip });
    for (const kl of kok.querySelectorAll(".klasor")) {
      kl.title = METIN.masa.tasiIpucu;
      kl.setAttribute("aria-description", METIN.masa.tasiIpucu);
    }
    listeKonumla();
    belge.documentElement.classList.add("hazir");
  }

  // ----- keeping where the units sit -----
  function yerleriKaydet(tasinan) {
    S.kayit = kaydiBirlestir(S.kayit, S.yerler, tasinan, S.W, S.Hg);
    depo.yaz(S.kayit);
  }
  const sinir = (n, a, b) => Math.min(b, Math.max(a, n));
  // Puts a unit near (x, y): into the nearest free spot, kept and saved.
  function birimiBirak(slug, x, y) {
    const el = S.koltuk.get(slug);
    if (!el) { S.tut = null; yerlestir(); return; } // the project left the board mid-move
    const w = el.offsetWidth;
    const h = el.offsetHeight;
    const istek = { x: Math.round(sinir(x, TAHTA_KENAR, Math.max(TAHTA_KENAR, S.W - w - TAHTA_KENAR))), y: Math.max(TAHTA_KENAR, Math.round(y)), w, h };
    const dolu = [...S.engeller, ...birimKutular(slug)];
    S.yerler.set(slug, dolu.some((d) => ustUsteMi(istek, d)) ? bosYer(istek, dolu, S.W, "yakin") : { x: istek.x, y: istek.y });
    yerleriKaydet(slug);
    yerlestir();
  }

  // ----- dragging: handles are the folder and the stage ring -----
  function surukleBasla(e) {
    if (S.mod !== "tahta" || e.button !== 0 || !e.isPrimary) return;
    const tut = e.target.closest?.(".klasor, .asama");
    const el = tut?.closest(".birim");
    const p = el && S.yerler.get(el.dataset.p);
    if (!p) return;
    S.tut = { el, slug: el.dataset.p, id: e.pointerId, x0: e.clientX, y0: e.clientY, bx: p.x, by: p.y, x: p.x, y: p.y, surdu: false };
    try { tut.setPointerCapture(e.pointerId); } catch { /* the drag still works without capture */ }
  }
  function surukle(e) {
    const t = S.tut;
    if (!t || e.pointerId !== t.id) return;
    const dx = e.clientX - t.x0;
    const dy = e.clientY - t.y0;
    if (!t.surdu) {
      if (Math.hypot(dx, dy) < SURUKLEME_ESIK) return;
      t.surdu = true;
      t.el.classList.add("tasiniyor");
      ipucuGizle();
      listeKapat();
    }
    t.x = Math.round(sinir(t.bx + dx, TAHTA_KENAR, Math.max(TAHTA_KENAR, S.W - t.el.offsetWidth - TAHTA_KENAR)));
    t.y = Math.round(sinir(t.by + dy, TAHTA_KENAR, Math.max(TAHTA_KENAR, S.H - t.el.offsetHeight - TAHTA_KENAR)));
    yerle(t.el, t.x, t.y);
  }
  function surukleBitir(e, iptal) {
    const t = S.tut;
    if (!t || e.pointerId !== t.id) return;
    S.tut = null;
    if (!t.surdu) return;
    t.el.classList.remove("tasiniyor");
    if (!t.el.isConnected) { yerlestir(); return; }
    S.yutZaman = pencere.performance.now(); // the click that follows a drag must not open the booklet
    if (iptal) { yerle(t.el, t.bx, t.by); yerlestir(); } else birimiBirak(t.slug, t.x, t.y);
  }
  function klavyeTasi(e) {
    const yon = OKLAR[e.key];
    const kl = e.target.closest?.(".klasor");
    const el = kl?.closest(".birim");
    const p = el && S.yerler.get(el.dataset.p);
    if (!e.altKey || !yon || !p || S.mod !== "tahta" || S.tut) return;
    e.preventDefault();
    birimiBirak(el.dataset.p, p.x + yon[0] * KLAVYE_ADIM, p.y + yon[1] * KLAVYE_ADIM);
  }

  // ----- motion: waves on the paper, one more every tick while someone writes, cleared after the fourth -----
  function dalgaYaz() {
    if (!S.model) return;
    for (const k of S.model.koltuklar) {
      const el = S.koltuk.get(k.slug);
      for (const a of k.ajanlar) {
        if (a.hareket !== "yaz" || a.durum !== "working") continue;
        const n = S.yazili.get(a.kagit) ?? YAZILI_BASLANGIC;
        const kg = bulK(kagitlar(el), a.kagit);
        if (n >= YAZILI_EN_COK) {
          kg?.querySelectorAll(".d").forEach((d) => d.classList.remove("yazili"));
          S.yazili.set(a.kagit, 0);
          continue;
        }
        const d = kg?.querySelectorAll(".d")[n];
        if (!d) continue;
        d.classList.add("yazili");
        S.yazili.set(a.kagit, n + 1);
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
  ekle(kok, "pointerdown", surukleBasla);
  ekle(kok, "pointermove", surukle);
  ekle(kok, "pointerup", (e) => surukleBitir(e, false));
  ekle(kok, "pointercancel", (e) => surukleBitir(e, true));
  ekle(kok, "lostpointercapture", (e) => surukleBitir(e, true)); // a pointerup that never came ends the drag too
  ekle(pencere, "blur", () => { if (S.tut) surukleBitir({ pointerId: S.tut.id }, true); });
  ekle(kok, "keydown", klavyeTasi);
  ekle(kok, "click", (e) => {
    if (pencere.performance.now() - S.yutZaman < 400) { e.stopPropagation(); e.preventDefault(); S.yutZaman = -Infinity; return; }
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
  ekle(azHareket, "change", () => {
    zamanlayici();
    if (!azHareket.matches) return;
    // reduced motion just turned on: every working writing paper settles on the still twin
    for (const k of S.model?.koltuklar ?? []) {
      for (const a of k.ajanlar) {
        if (a.hareket !== "yaz" || a.durum !== "working") continue;
        const kg = bulK(kagitlar(S.koltuk.get(k.slug)), a.kagit);
        kg?.querySelectorAll(".d").forEach((d, i) => d.classList.toggle("yazili", i < YAZILI_BASLANGIC));
        S.yazili.set(a.kagit, YAZILI_BASLANGIC);
      }
    }
  });
  ekle(duzenEl, "click", () => {
    depo.sil();
    S.kayit = Object.create(null);
    yerlestir();
  });
  belge.fonts?.ready.then(() => { if (!S.durdu) yerlestir(); }, () => {});
  // The board's own width is what the layout works from: whatever changes it (a window drag, a scrollbar) places again.
  const gozcu = pencere.ResizeObserver ? new pencere.ResizeObserver(() => { if (S.mod === "tahta" && kok.clientWidth !== S.W) yerlestir(); }) : null;
  gozcu?.observe(kok);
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
    for (const id of [...S.yazili.keys()]) if (!kagitVar.has(id) && ![...kok.querySelectorAll(".kagit")].some((e) => e.dataset.k === id)) S.yazili.delete(id);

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
      if (S.model) { merkezGoster(); yerlestir(); }
      else { soruEl.hidden = true; baslikEl.hidden = false; }
    },
    ornekIsaret(metin) {
      isaretEl.textContent = metin ?? "";
      isaretEl.hidden = !metin;
      if (S.model) yerlestir();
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
      gozcu?.disconnect();
      for (const [h, t, fn] of dinle) h.removeEventListener(t, fn);
    },
  };
}
