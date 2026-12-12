// tahta: pure board placement (no DOM) and the guarded, device-only memory of where the units sit.
// Boxes are {x, y, w, h} in board pixels. Units keep TAHTA_ARA apart and TAHTA_KENAR from the board's sides.

export const TAHTA_ARA = 12;
export const TAHTA_KENAR = 8;
const TAHTA_ADIM = 8; // the lattice the free-spot search walks
const TAHTA_ANAHTAR = "pano.tahta.1";
const TAHTA_EN_COK = 50;
const TAHTA_FY_EN_COK = 20; // a unit may sit below the visible height (the board grows); fx never leaves 0..1

const sinirla = (n, a, b) => Math.min(b, Math.max(a, n));
const sekizle = (n) => Math.ceil(n / TAHTA_ADIM) * TAHTA_ADIM;

// True when the two boxes are closer than `ara` (or overlap).
export function ustUsteMi(a, b, ara = TAHTA_ARA) {
  return a.x < b.x + b.w + ara && b.x < a.x + a.w + ara && a.y < b.y + b.h + ara && b.y < a.y + a.h + ara;
}

const bosMu = (kutu, dolu) => !dolu.some((d) => ustUsteMi(kutu, d));

function enSag(W, w) {
  return Math.max(TAHTA_KENAR, W - w - TAHTA_KENAR);
}

// A free spot for a box of size istek.w x istek.h. "yakin": nearest to the request; "okuma": first at or after it in reading order.
// The search runs on an 8 px lattice and always ends: below every box in `dolu` everything is free.
export function bosYer(istek, dolu, W, sira) {
  const { w, h } = istek;
  const xe = enSag(W, w);
  const alt = dolu.reduce((m, d) => Math.max(m, d.y + d.h), 0) + TAHTA_ARA;
  const xler = [];
  for (let x = TAHTA_KENAR; x <= xe; x += TAHTA_ADIM) xler.push(x);
  if (xler[xler.length - 1] !== xe) xler.push(xe);
  const y0 = sekizle(Math.max(istek.y, TAHTA_KENAR));
  if (sira === "okuma") {
    for (let y = y0; ; y += TAHTA_ADIM) {
      for (const x of xler) {
        if (y === y0 && x < istek.x) continue;
        if (y > alt || bosMu({ x, y, w, h }, dolu)) return { x, y };
      }
    }
  }
  let en = null;
  let enMesafe = Infinity;
  for (let y = TAHTA_KENAR; y <= Math.max(alt, istek.y) + TAHTA_ADIM; y += TAHTA_ADIM) {
    const dy = y - istek.y;
    if (dy * dy >= enMesafe) {
      if (y > istek.y) break;
      continue;
    }
    for (const x of xler) {
      const m = (x - istek.x) ** 2 + dy * dy;
      if (m > enMesafe || (m === enMesafe && en && (y > en.y || (y === en.y && x > en.x)))) continue;
      if (y > alt || bosMu({ x, y, w, h }, dolu)) {
        en = { x, y };
        enMesafe = m;
      }
    }
  }
  return en || { x: xe, y: sekizle(alt) };
}

const kendiMi = (o, k) => o != null && Object.prototype.hasOwnProperty.call(o, k);

// birimler: [{slug, w, h}] in display order. Saved units are placed first (so a unit that grew moves its
// later neighbour, not itself), then the unsaved ones in reading order from the top left under `ust`.
export function tahtaDuzeni({ W, Hg, ust, birimler, kayitli, engeller }) {
  const yerler = new Map();
  const dolu = engeller.map((e) => ({ x: e.x, y: e.y, w: e.w, h: e.h }));
  let alt = engeller.reduce((m, e) => Math.max(m, e.y + e.h + TAHTA_KENAR), 0);
  const yerlestir = (b, yer) => {
    yerler.set(b.slug, yer);
    dolu.push({ x: yer.x, y: yer.y, w: b.w, h: b.h });
    alt = Math.max(alt, yer.y + b.h + TAHTA_KENAR);
  };
  const gecerli = (k) => k != null && Number.isFinite(k.fx) && Number.isFinite(k.fy);
  const kayitlilar = birimler.filter((b) => kendiMi(kayitli, b.slug) && gecerli(kayitli[b.slug]));
  for (const b of kayitlilar) {
    const k = kayitli[b.slug];
    const istek = {
      x: sinirla(Math.round(k.fx * W), TAHTA_KENAR, enSag(W, b.w)),
      y: Math.max(TAHTA_KENAR, Math.round(k.fy * Hg)),
      w: b.w,
      h: b.h,
    };
    yerlestir(b, bosMu(istek, dolu) ? { x: istek.x, y: istek.y } : bosYer(istek, dolu, W, "yakin"));
  }
  for (const b of birimler) {
    if (yerler.has(b.slug)) continue;
    yerlestir(b, bosYer({ x: TAHTA_KENAR, y: Math.max(ust, TAHTA_KENAR), w: b.w, h: b.h }, dolu, W, "okuma"));
  }
  return { yerler, H: Math.max(Hg, alt) };
}

const dortOndalik = (n, en) => Math.round(sinirla(n, 0, en) * 10000) / 10000;

// Positions as fractions of the board's width (0..1) and visible height (0..20): the shape that is stored.
export function kaydiOranla(yerler, W, Hg) {
  const kayit = {};
  for (const [slug, p] of yerler) kayit[slug] = { fx: dortOndalik(p.x / W, 1), fy: dortOndalik(p.y / Hg, TAHTA_FY_EN_COK) };
  return kayit;
}

// The record after a move: what was saved stays (the owner never touched those units), the moved unit takes its new spot,
// an on-board unit with no saved spot gets its current one, and projects that are away keep their entries.
// Over the cap, entries of absent projects go first; the moved unit is never the one dropped.
export function kaydiBirlestir(eski, yerler, tasinan, W, Hg) {
  const simdi = kaydiOranla(yerler, W, Hg);
  const sonuc = Object.create(null);
  for (const slug of Object.keys(eski ?? {})) if (slug !== "__proto__") sonuc[slug] = { fx: eski[slug].fx, fy: eski[slug].fy };
  for (const slug of Object.keys(simdi)) if (slug === tasinan || !kendiMi(sonuc, slug)) sonuc[slug] = simdi[slug];
  const anahtarlar = () => Object.keys(sonuc);
  while (anahtarlar().length > TAHTA_EN_COK) {
    const at = anahtarlar().find((k) => !yerler.has(k)) ?? anahtarlar().find((k) => k !== tasinan);
    delete sonuc[at];
  }
  return sonuc;
}

// Reads the stored text back; anything unexpected gives an empty layout. The result has no prototype.
export function kaydiCoz(metin) {
  const sonuc = Object.create(null);
  let ham;
  try {
    ham = JSON.parse(metin);
  } catch {
    return sonuc;
  }
  if (ham === null || typeof ham !== "object" || Array.isArray(ham)) return sonuc;
  let sayi = 0;
  for (const slug of Object.keys(ham)) {
    if (sayi >= TAHTA_EN_COK) break;
    const k = ham[slug];
    if (slug === "__proto__" || k === null || typeof k !== "object") continue;
    if (typeof k.fx !== "number" || typeof k.fy !== "number" || !Number.isFinite(k.fx) || !Number.isFinite(k.fy)) continue;
    sonuc[slug] = { fx: sinirla(k.fx, 0, 1), fy: sinirla(k.fy, 0, TAHTA_FY_EN_COK) };
    sayi++;
  }
  return sonuc;
}

// The only door to the device's storage. Every call looks it up afresh inside try, so a blocked store only means "forgets".
export function tahtaDeposu(pencere) {
  const depo = () => {
    try {
      return pencere.localStorage || null;
    } catch {
      return null;
    }
  };
  return {
    oku() {
      try {
        return kaydiCoz(depo().getItem(TAHTA_ANAHTAR));
      } catch {
        return Object.create(null);
      }
    },
    yaz(kayit) {
      try {
        depo().setItem(TAHTA_ANAHTAR, JSON.stringify(kayit));
      } catch {
        /* no storage: the board works and forgets */
      }
    },
    sil() {
      try {
        depo().removeItem(TAHTA_ANAHTAR);
      } catch {
        /* nothing to remove */
      }
    },
  };
}
