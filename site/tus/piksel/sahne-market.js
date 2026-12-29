// The shopping list: what is to be bought are words; a touch turns one into a thing that falls into the basket on the stall.
import { dugme, el, gurultu, karma, kutu, sayiOku, sinirla, tohum, yanDugme, yazmaSatiri } from "./sahne-kit.js";
import { PAL, bay, gokyuzu, piksel, rampa } from "./piksel.js";


const SEKIL = [[/^(süt|su|ayran|yağ|zeytinyağı|sirke|soda|kola|şampuan|deterjan|maden)/, "sise"], [/^(ekmek|pide|simit|poğaça|bazlama)/, "ekmek"], [/^yumurta/, "yumurta"], [/^(peynir|kaşar|lor)/, "peynir"], [/^(balık|ton|hamsi|somon)/, "balik"]];
const TON = { ekmek: 30, süt: 210, elma: 2, domates: 4, limon: 52, muz: 50, yumurta: 38, peynir: 48, su: 200, çay: 20, kahve: 24, salatalık: 130, biber: 120, patates: 34, portakal: 28, üzüm: 280, tavuk: 32, et: 356, balık: 205 };

export function sahne({ bas, soyle }) {
  const kok = el("div", "sahne market"), raf = el("div", "raf"), ad = kutu("Ne alınacak"), ekle = dugme("dar", "Ekle"), giris = el("div", "dizi", ad, ekle), bosluk = el("div");
  kok.style.setProperty("--ton", 128);
  bosluk.style.flex = "1 1 90px";
  const sik = el("div", "dizi sar sik"), tutar = kutu("Fişin toplamı", "decimal"), fis = yazmaSatiri([tutar], "Bütçeden düş", (b) => { const v = sayiOku(tutar.value); return v ? bas(b, "receipt", { amount: v }) : soyle("Tutarı yaz.", true); });
  const yan = yanDugme("Fiş", (v) => { fis.hidden = !v; giris.hidden = v; k.yenile(); if (v) tutar.focus(); });
  fis.hidden = true;
  kok.append(raf, bosluk, sik, giris, fis);
  let d = null, salla = 0;
  const top = [];   // the things in the basket: { id, x, y, vx, vy, r, h, don }

  const sepet = () => { const y1 = k.H - Math.max(5, Math.round(k.H * 0.09)), boy = Math.min(40, Math.max(18, y1 * 0.44)); return { x: k.W / 2 + Math.sin(k.saat * 16) * salla * 2.5, y0: y1 - boy, y1, ust: Math.min(k.W * 0.3, 42), alt: Math.min(k.W * 0.24, 32), kulp: Math.min(24, y1 * 0.24), dip: y1 - boy + 7 }; };
  const ton = (ad_) => { const n = ad_.toLocaleLowerCase("tr"), v = Object.keys(TON).find((a) => n.split(/\s+/).some((x) => x.startsWith(a))); return v ? TON[v] : Math.floor(tohum(n) * 13) % 360; };
  const koyTop = (i, x, y, vy = 0) => top.push({ id: i.id, x, y, vx: (karma(top.length, 3) - 0.5) * 20, vy, r: 0, iri: karma(top.length, 5) * 1.6, h: /^yumurta/.test(i.name.toLocaleLowerCase("tr")) ? null : ton(i.name), s: SEKIL.find(([a]) => a.test(i.name.toLocaleLowerCase("tr")))?.[1] });

  const ekleme = async () => { const n = ad.value.trim(); if (!n) return soyle("Önce adını yaz.", true); if (await bas(ekle, "add", { name: n })) { ad.value = ""; k.yenile(); } };
  ekle.addEventListener("click", ekleme);
  ad.addEventListener("keydown", (e) => { if (e.key === "Enter") ekleme(); });

  function al(i, b) {
    const { x, y } = k.nerede(b);
    return k.vur(() => bas(b, "take", { item: i.id }), { bekle: 180, oldu: () => {
      koyTop(i, x, Math.max(-12, y), -40);
      const t = top.at(-1), s = sepet(), T = 0.75; t.vx = (s.x + (karma(top.length, 9) - 0.5) * 20 - x) / T;
    } });
  }
  const k = piksel(kok, {
    yer: () => { const y = raf.offsetTop + raf.offsetHeight + 6; return { x: 0, y, en: kok.clientWidth, boy: ([sik, giris, fis].find((e) => e.offsetHeight)?.offsetTop ?? 0) - 8 - y }; }, fps: 15,
    hareketli: () => top.some((t) => Math.abs(t.vx) + Math.abs(t.vy) > 8) || salla > 0.05,
    dur() { const s = sepet(); top.forEach((t, i) => { t.x = s.x + (i % 5 - 2) * 10; t.y = s.dip - 8 - Math.floor(i / 5) * 12; }); },
    tikla(x, y) { const s = sepet(); if (y > s.y0 - 16 && Math.abs(x - s.x) < s.ust + 10) { salla = 1; for (const t of top) { t.vy -= 80 + Math.random() * 60; t.vx += (Math.random() - 0.5) * 80; } } },
    adim(dt) {
      if (!d) return;
      salla *= Math.exp(-4 * dt);
      const s = sepet(); for (const t of top) t.r = Math.min(8.4, k.H * 0.075) + t.iri;
      for (let n = 0; n < 3; n++) {
        const q = dt / 3;
        for (const t of top) {
          t.vy += 450 * q; t.x += t.vx * q; t.y += t.vy * q;
          if (t.y + t.r > s.dip) { if (t.vy > 85) { salla = Math.max(salla, 0.5); k.sars(2); } t.y = s.dip - t.r; t.vy *= -0.32; t.vx *= 0.7; }
          if (t.y > s.y0 - 34) { const w = s.ust - t.r - 1; if (t.x > s.x + w) { t.x = s.x + w; t.vx *= -0.4; } if (t.x < s.x - w) { t.x = s.x - w; t.vx *= -0.4; } }
        }
        for (let i = 0; i < top.length; i++) for (let j = i + 1; j < top.length; j++) {
          const a = top[i], b = top[j], ux = b.x - a.x, uy = b.y - a.y, u = Math.hypot(ux, uy) || 0.1, ic = a.r + b.r - u;
          if (ic > 0) { const nx = ux / u, ny = uy / u, v = ((b.vx - a.vx) * nx + (b.vy - a.vy) * ny) * 0.55; a.x -= nx * ic / 2; a.y -= ny * ic / 2; b.x += nx * ic / 2; b.y += ny * ic / 2; if (v < 0) { a.vx += v * nx; a.vy += v * ny; b.vx -= v * nx; b.vy -= v * ny; } }
        }
        for (const t of top) { t.vx *= Math.exp(-0.9 * q); t.vy *= Math.exp(-0.5 * q); }
      }
    },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, s = sepet(), tz = Math.round(s.y1 - 2), q = Math.floor(t * 6) % 3, F = [[Math.round(W * 0.14), Math.round(H * 0.42)], [Math.round(W * 0.86), Math.round(H * 0.42)]], tn = Math.max(8, Math.round(H * 0.17));
      k.arka(`tezgah ${q}`, (a) => {
        gokyuzu(a, H, 0, { r: k.acik() ? PAL.aksam : PAL.gece, alttan: 0.4 });
        for (let i = 0, x = -3; x < W; i++) { const w = 9 + Math.floor(karma(i, 1) * 12), h = H * (0.18 + karma(i, 2) * 0.2); a.kare(x, tz - h, w, h, PAL.tas, (e) => 0.12 + (e === 0 ? 0.1 : 0)); for (let y = 0; y < w / 2; y++) a.kare(x + y, tz - h - y, w - y * 2, 1, PAL.tas, 0.17); if (karma(i, 3) > 0.4) a.kare(x + 3, tz - h + 4, 2, 3, PAL.ates, 0.68); x += w; }
        for (const [x, y] of F) for (let j = -26; j <= 26; j++) for (let i = -26; i <= 26; i++) { const u = Math.hypot(i, j) / 26; if (u < 1 && bay(x + i, y + j + 200) < (1 - u) ** 1.6 * (0.5 + q * 0.05)) a.t(x + i, y + j, PAL.sicak, 0.3 + 0.4 * (1 - u)); }
        for (let y = tz; y < H; y++) for (let x = 0; x < W; x++) a.t(x, y, PAL.tahta, (y - tz < 2 ? 0.86 : 0.5 - (y - tz) * 0.02) + (gurultu(x * 0.07, y * 0.9) - 0.5) * 0.24 - ((x + (y >> 3) * 17) % 34 === 0 ? 0.2 : 0));
        for (const x of [4, W - 7]) a.kare(x, 0, 3, tz, PAL.tahta, (i) => 0.62 - i * 0.16);
        for (let x = 0; x < W; x++) { const n = Math.floor(x / 9), e = tn + 3.4 * Math.sin(((x % 9) + 0.5) / 9 * Math.PI); for (let y = 0; y < e; y++) a.t(x, y, n % 2 ? PAL.kan : PAL.kagit, (n % 2 ? 0.6 : 0.78) - y / e * 0.16 - (y > e - 1.6 ? 0.2 : 0) + (y < 2 ? 0.1 : 0)); }
      });
      for (const [x, y] of F) { p.cizgi(x, tn, x, y - 5, PAL.tahta, 0.4); p.kare(x - 2, y - 5, 5, 1, PAL.altin, 0.6); p.kare(x - 2, y - 4, 5, 6, PAL.ates, (i) => 0.66 + (i === 2 ? 0.2 : 0) + 0.1 * gurultu(t * 6, x)); p.kare(x - 2, y + 2, 5, 1, PAL.altin, 0.45); }
      const kenar = (y) => s.ust + (s.alt - s.ust) * ((y - s.y0) / (s.y1 - s.y0));
      for (let i = 0; i <= 60; i++) { const a = Math.PI * i / 60; for (let j = 0; j < 3; j++) p.t(s.x - Math.cos(a) * (s.ust * 0.94 - j * 0.6), s.y0 - Math.sin(a) * (s.kulp - j), PAL.tahta, 0.72 - j * 0.16 + (i % 6 < 3 ? 0.1 : 0)); }
      for (let y = Math.ceil(s.y0); y <= s.y1; y++) { const w = kenar(y); for (let x = -w; x <= w; x++) p.t(s.x + x, y, PAL.tahta, 0.14); }
      for (const u of top) urun(p, u);
      for (let y = Math.ceil(s.y0); y <= s.y1; y++) { const w = kenar(y), v = (y - s.y0) / (s.y1 - s.y0); for (let x = Math.ceil(-w); x <= w; x++) { const c = Math.floor((x + 200) / 5), r = Math.floor((y - s.y0) / 4), dik = ((x + 200) % 5) === 0, ust = (c + r) % 2; p.t(s.x + x, y, PAL.tahta, 0.7 - Math.abs(x / w) ** 2 * 0.3 - v * 0.16 + (ust ? 0.12 : -0.12) - (((y - s.y0) % 4) < 1 ? 0.2 : 0) - (dik ? 0.14 : 0)); } }
      for (let x = -s.ust - 2; x <= s.ust + 2; x++) for (let j = 0; j < 4; j++) p.t(s.x + x, s.y0 - 2 + j, PAL.tahta, 0.92 - j * 0.16 - Math.abs(x / s.ust) * 0.14 - ((x + j + 400) % 4 === 0 ? 0.22 : 0));
    },
  });
  /** A thing from the shop: loaf, bottle, egg, cheese or fish when its name says so, else a fruit in its colour. */
  function urun(p, u) {
    const { x, y, r } = u, m = u.h === null ? PAL.kagit : rampa(u.h, 74);
    if (u.s === "sise") { for (let j = -r * 1.5; j <= r; j++) { const w = j < -r * 0.9 ? r * 0.28 : j < -r * 0.4 ? r * (0.28 + (j + r * 0.9) / (r * 0.5) * 0.36) : r * 0.64; for (let i = Math.ceil(-w); i <= w; i++) p.t(x + i, y + j, j < -r * 1.25 ? PAL.kan : j > -r * 0.1 && j < r * 0.5 ? PAL.kagit : m, 0.66 - i / r * 0.34); } return; }
    if (u.s === "ekmek") return p.top(x, y, r * 0.72, PAL.tahta, { rx: r * 1.25, amb: 0.42, guc: 0.6, v: (l, nx) => l + 0.1 - (Math.abs(((nx * 2.4 + 9) % 1) - 0.5) < 0.12 ? 0.24 : 0) });
    if (u.s === "peynir") { for (let j = -r * 0.7; j <= r * 0.7; j++) for (let i = -r; i <= r; i++) if (j > -r * 0.7 + (i + r) * 0.35 - 1) p.t(x + i, y + j, PAL.ates, (j < -r * 0.7 + (i + r) * 0.35 + 1 ? 0.86 : 0.7) - (karma(Math.floor(i / 2), Math.floor(j / 2), 5) > 0.82 ? 0.16 : 0)); return; }
    if (u.s === "balik") { p.top(x, y, r * 0.55, PAL.celik, { rx: r * 1.1, amb: 0.3 }); for (let i = 0; i < r * 0.7; i++) p.kare(x - r * 1.05 - i, y - i * 0.7, 1, Math.max(1, i * 1.4), PAL.celik, 0.55); p.t(x + r * 0.7, y - 1, PAL.tas, 0); return; }
    p.top(x, y, r, m, { rx: u.s === "yumurta" ? r * 0.76 : r, amb: 0.24, guc: 0.72 });
    if (!u.s) { p.cizgi(x, y - r, x + 1, y - r - 2, PAL.tahta, 0.45); p.t(x + 2, y - r - 2, PAL.yosun, 0.8); p.t(x + 3, y - r - 2, PAL.yosun, 0.65); p.t(x + 3, y - r - 1, PAL.yosun, 0.6); }
  }
  const ver = k.durum((yeni) => {
    const ilk = !d;
    d = yeni;
    raf.replaceChildren(...d.items.map((i) => { const b = dugme("cip", i.count > 1 ? `${i.count} ${i.name}` : i.name, `${i.name} alındı`); b.addEventListener("click", () => al(i, b)); return b; }));
    if (!d.items.length) raf.append(el("div", "soz", d.basket.length ? "Liste bitti" : "Alınacak bir şey yok"));
    sik.hidden = !d.often?.length || d.items.length + d.basket.length > 2;   // a long list needs the room itself
    sik.replaceChildren(...(d.often || []).slice(0, 5).map((n) => { const b = dugme("cip", `+ ${n}`, `${n} ekle`); b.addEventListener("click", () => bas(b, "add", { name: n })); return b; }));
    const var_ = new Set(d.basket.map((i) => i.id));
    for (let i = top.length - 1; i >= 0; i--) if (!var_.has(top[i].id)) top.splice(i, 1);
    d.basket.slice(0, 26).forEach((i, n) => { if (!top.some((t) => t.id === i.id)) koyTop(i, (k.W || 150) / 2 + (n % 5 - 2) * 8, ilk ? -10 - n * 13 : 10); });
  });
  return { kok, yan, ver };
}
