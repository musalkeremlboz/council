// Sleep: a house by a lake, in the evening, through the night and in the morning. "Yatıyorum" puts its light out and the moon
// climbs; "Uyandım" brings the sun up, and how it was slept is the weather. The past week hangs in the sky as a
// constellation: the higher the star, the longer the night.
import { ara, dokular, dugme, el, gurultu, karma, sinirla, yakla, yumusak } from "./sahne-kit.js";
import { PAL, bay, bulutSeridi, piksel, sayac, ustu } from "./piksel.js";

const HAVA = [150, 205, 42, 2];   // the inks of the four grades, best first
const iki = (x) => String(x).padStart(2, "0");
const sa = (dk) => `${Math.floor(dk / 60)}:${iki(Math.floor(dk) % 60)}`;

export function sahne({ bas }) {
  const kok = el("div", "sahne"), sayi = sayac();
  let d = null, alindi = 0, evre = "aksam", gun = 0, uyudu = 0, bulut = 0.1, yagmur = 0, simsek = 0, kus = 0, duman = [];

  const yat = dugme("", "Yatıyorum"), kalk = dugme("", "Uyandım"), kalk2 = dugme("cip dar", "Uyandım"), once = dugme("cip", "-15 dk"), sil = dugme("cip", "Sil");
  yat.addEventListener("click", () => k.vur(() => bas(yat, "bed"), { bekle: 620, oldu: () => { for (let i = 0; i < 9; i++) setTimeout(() => k.parca({ x: Math.random() * k.W, y: 0, vx: 90 + Math.random() * 60, vy: 36 + Math.random() * 26, omur: 0.8, r: PAL.gece, v: 1, boy: 2 }), i * 90); } }));
  const uyan = (b) => k.vur(() => bas(b, "wake"), { bekle: 560, oldu: () => { const x = k.W * 0.4, y = k.H * 0.62; k.dalga(x, y, { guc: 1.4, basik: 0.4, r: PAL.safak }); k.patlat(x, y, { kac: 60, guc: 0.8, r: PAL.safak, yukari: 30 }); k.sars(4); } });
  kalk.addEventListener("click", () => uyan(kalk));
  kalk2.addEventListener("click", () => uyan(kalk2));
  const hangi = () => (d.wake ? "wake" : "bed");
  once.addEventListener("click", () => { const dk = Math.max(0, d[`${hangi()}_ago`] + Math.floor((performance.now() - alindi) / 60000)) + 15; if (dk <= 720) bas(once, hangi(), { minutes_ago: dk }); });
  sil.addEventListener("click", () => bas(sil, "clear", { what: hangi() }));
  const kose = el("div", "kose", once, sil), ana = el("div", "dizi", yat, kalk, kalk2), kalite = el("div", "dizi"), etken = el("div", "dizi sar");
  const neden = el("div", "soz tek kucukyazi");
  kok.append(sayi.kutu, kose, neden, kalite, etken, ana);

  const k = piksel(kok, {
    yer: ustu(kok, neden, kalite, etken, ana), fps: 12,
    hareketli: () => Math.abs(gun - (evre === "sabah" ? 1 : 0)) > 0.02 || Math.abs(uyudu - (evre === "aksam" ? 0 : 1)) > 0.02,
    dur() { gun = evre === "sabah" ? 1 : 0; uyudu = evre === "aksam" ? 0 : 1; },
    adim(dt) {
      gun = yakla(gun, evre === "sabah" ? 1 : 0, 1.5, dt); uyudu = yakla(uyudu, evre === "aksam" ? (k.sarj ? 0.5 : 0) : 1, 1.6, dt);
      const i = d && evre === "sabah" ? d.options.quality.indexOf(d.quality) : -1;
      bulut = yakla(bulut, [0.02, 0.3, 0.65, 1][i] ?? 0.12, 1.2, dt); yagmur = yakla(yagmur, i === 3 ? 1 : 0, 1.2, dt); kus = yakla(kus, i === 0 ? 1 : 0, 0.8, dt);
      simsek *= Math.exp(-5 * dt); if (yagmur > 0.5 && Math.random() < dt * 0.12) simsek = 1;
      if (yagmur > 0.1 && Math.random() < dt * 60 * yagmur) k.parca({ x: Math.random() * k.W, y: 0, vx: -14, vy: 150, omur: 0.8, r: PAL.su, v: 0.75, sakin: true });
      if (Math.random() < dt * 2.2) duman.push({ x: 0, y: 0, t: 0 });
      for (let j = duman.length - 1; j >= 0; j--) { const s = duman[j]; s.t += dt; s.y -= 5 * dt; s.x += (3 + Math.sin(s.t * 2)) * dt; if (s.t > 4) duman.splice(j, 1); }
    },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, dn = Math.round(H * 0.68), N = PAL.gece, S = PAL.safak, gx = ara(ara(W * 0.26, W * 0.5, uyudu), W * 0.72, gun), gy = ara(ara(H * 0.36, H * 0.27, uyudu), H * 0.95, yumusak(gun * 1.4)), sx = W * 0.4, sy = ara(H * 0.9, H * 0.42, yumusak(gun * 1.5 - 0.5)), ar = Math.min(15, H * 0.13);
      const Z = k.sakla("yer", () => ({ a: Array.from({ length: W }, (_, x) => H * 0.62 - dokular(x * 0.03 + 11, 6) * H * 0.25 + 4), b: Array.from({ length: W }, (_, x) => H * 0.47 - dokular(x * 0.022 + 4, 1) * H * 0.3 + 6), c: bulutSeridi(W, dn, 0.42), n: Float32Array.from({ length: W * H }, (_, i) => gurultu((i % W) * 0.3, Math.floor(i / W) * 0.3)) }));
      const esik = 0.12 - bulut * 0.14, kay = Math.floor(t * 1.4), saf = (x, y) => gun * 1.1 > bay(x, y) + 0.04;
      const gok = (x, y) => {   // one colour of the sky; the lake asks for it again
        const c = Math.max(0, Z.c[y * W * 2 + (x + kay) % (W * 2)] - esik) * (0.8 + bulut);
        if (saf(x, y)) { const b = Math.hypot(x - sx, y - sy); if (b < 14 && c < 0.25) return [S, 1]; return [S, 0.12 + 0.62 * (y / dn) + 0.5 * Math.exp(-b / 24) * (1 - bulut * 0.6) + c * 0.55 - bulut * 0.22 + simsek]; }
        const a = Math.hypot(x - gx, y - gy);
        if (a < ar) { const g = ar / 15, kr = [[-5, -4, 4], [4, 3, 5], [5, -6, 2.4], [-4, 7, 2.6]].some(([i, j, r]) => Math.hypot(x - gx - i * g, y - gy - j * g) < r * g); return [N, (kr ? 0.76 : 0.99) - Math.max(0, (x - gx + y - gy) / 90)]; }
        if (karma(x, y, 3) > 0.992 && y < dn * 0.7 && c < 0.05) return [N, karma(x, y, 9) > 0.4 ? 0.9 : 0.5];
        return [N, 0.04 + 0.32 * (y / dn) + 0.6 * Math.exp(-(a - ar) / 13) * (0.7 + 0.3 * uyudu) + c * (0.45 + 0.9 * Math.exp(-a / 40))];
      };
      for (let y = 0; y < dn; y++) for (let x = 0; x < W; x++) {
        const s = saf(x, y);
        if (y > Z.a[x]) p.t(x, y, s ? PAL.sicak : PAL.tas, (s ? 0.2 + 0.16 * Z.n[y * W + x] : 0.07 + 0.12 * Z.n[y * W + x]) + (y - Z.a[x] < 1.5 ? (s ? 0.35 : 0.24) : 0));
        else if (y > Z.b[x]) p.t(x, y, s ? S : N, (s ? 0.24 : 0.13) + 0.14 * ((y - Z.b[x]) / 30) + (y - Z.b[x] < 1.4 ? 0.2 : 0));
        else { const [r, v] = gok(x, y); p.t(x, y, r, v); }
      }
      if (gun < 0.9 && d.week.some((g) => g.minutes)) {   // the week, hung in the sky
        const n = d.week.length, yer = d.week.map((g, i) => (g.minutes ? [W * 0.34 + (W * 0.6) * i / Math.max(1, n - 1), ara(H * 0.3, H * 0.05, sinirla((g.minutes - 300) / 280)) + Math.sin(t * 0.6 + i) * 0.6, HAVA[d.options.quality.indexOf(g.quality)] ?? 220] : null));
        for (let i = 1; i < n; i++) if (yer[i] && yer[i - 1]) { const [a, b] = [yer[i - 1], yer[i]], u = Math.hypot(b[0] - a[0], b[1] - a[1]); for (let j = 3; j < u - 3; j += 3) p.t(ara(a[0], b[0], j / u), ara(a[1], b[1], j / u), N, 0.62); }
        for (const q of yer) if (q) for (const [i, j, v] of [[0, 0, 1], [1, 0, 0.85], [-1, 0, 0.85], [0, 1, 0.85], [0, -1, 0.85], [2, 0, 0.6], [-2, 0, 0.6], [0, 2, 0.6], [0, -2, 0.6]]) p.t(q[0] + i, q[1] + j, N, v);
      }
      for (let y = dn; y < H; y++) for (let x = 0; x < W; x++) {   // the lake gives the sky back in strokes
        const q = (y - dn) / (H - dn), e = (gurultu(x * 0.06, y * 0.9, t * 0.8) - 0.5) * (4 + q * 26), ky = Math.max(0, Math.round(dn - (y - dn) * 2.1 - 2)), ix = saf(x, y) ? sx : gx, sut = Math.abs(x - ix + e) < 3 + q * 13 && gurultu(x * 0.11 + t * 0.3, y * 1.4, t * 1.2) > 0.42 + bulut * 0.2, [r, v] = gok(sinirla(Math.round(x + e * 0.5), 0, W - 1), ky);
        p.t(x, y, r, sut ? 0.94 - q * 0.2 : v * 0.62 + (Z.n[((y * 3) % H) * W + x] > 0.7 ? 0.1 : 0));
      }
      const kx = Math.round(W * 0.76), ky = Math.round(H * 0.79), K = gun > 0.5 ? PAL.sicak : PAL.tas, yan = (1 - uyudu) * (1 - gun);
      for (let x = Math.floor(W * 0.5); x < W; x++) { const u = sinirla((x - W * 0.5) / (W * 0.16)), ust = ky + 5 + (1 - u) * 24 - gurultu(x * 0.09, 2) * 4; for (let y = Math.max(0, Math.floor(ust)); y < H; y++) p.t(x, y, K, 0.1 + 0.16 * Z.n[y * W + x] + (y - ust < 1.5 ? 0.22 + gun * 0.25 : 0) + yan * 0.5 * Math.exp(-Math.hypot((x - kx + 6) / 16, (y - ky - 8) / 7))); }
      for (let y = -13; y < 8; y++) for (let x = -14; x <= 14; x++) { const cati = 16 + y * 1.35; if (y < 0 ? Math.abs(x) > cati : Math.abs(x) > 12) continue; p.t(kx + x, ky + y, K, y < 0 ? 0.14 + ((y + 20) % 3 === 0 ? 0.1 : 0) + (x < 0 ? 0.1 : 0) + (Math.abs(x) > cati - 2 ? 0.25 : 0) : 0.26 - x * 0.008 + (y % 3 === 0 ? -0.09 : 0) + gun * 0.15); }
      for (let y = 1; y < 6; y++) for (let x = -7; x <= -2; x++) p.n(kx + x, ky + y, yan > bay(x + 8, y) * 0.8 ? PAL.ates[x === -5 || y === 3 ? 3 : 6] : PAL.tas[x === -5 || y === 3 ? 1 : 2]);
      p.kare(kx + 3, ky + 1, 5, 7, PAL.kumas, (i) => 0.25 + (i ? 0 : 0.2)); p.kare(kx + 6, ky - 17, 4, 10, K, (i) => 0.3 - i * 0.05);
      for (const s of duman) { const r = 1 + s.t * 0.9, X = kx + 8 + s.x, Y = ky - 18 + s.y; for (let y = -r; y <= r; y++) for (let x = -r; x <= r; x++) if (x * x + y * y < r * r && bay(Math.floor(X + x), Math.floor(Y + y)) > 0.25 + s.t * 0.18) p.n(X + x, Y + y, K[4]); }
      if (kus > 0.05) for (let i = 0; i < 5; i++) { const X = ((t * (9 + i) + i * 47) % (W + 40)) - 20, Y = H * (0.16 + 0.05 * i) + Math.sin(t + i) * 3, f = Math.sin(t * 7 + i * 2) > 0 ? -1 : 1; for (const [x, y] of [[-2, f], [-1, 0], [0, 0], [1, 0], [2, f]]) p.n(X + x, Y + y, PAL.tas[1]); }
      const dk = evre === "gece" && d.bed_ago !== null ? d.bed_ago + (performance.now() - alindi) / 60000 : evre === "sabah" && d.minutes !== null ? d.minutes : null, hafta = d.week.map((g) => g.minutes).filter(Boolean);
      if (dk !== null) sayi.yaz(sa(Math.max(0, dk)), evre === "gece" ? `${d.bed} yattın` : `${d.bed || "?"} › ${d.wake || "?"}`);
      else if (evre === "aksam" && hafta.length) sayi.yaz(sa(hafta.reduce((a, b) => a + b, 0) / hafta.length), "hafta ortalaması");
      sayi.kutu.hidden = dk === null && !(evre === "aksam" && hafta.length);
    },
  });
  const ver = k.durum((yeni) => {
    const ilk = !d; d = yeni; alindi = performance.now();
    evre = d.wake ? "sabah" : d.bed ? "gece" : d.next === "wake" ? "gece" : "aksam";
    kok.style.setProperty("--ton", { aksam: 36, gece: 222, sabah: 26 }[evre]);
    yat.hidden = d.bed || d.wake || d.next === "wake"; kalk.hidden = Boolean(d.wake) || !yat.hidden; kalk2.hidden = yat.hidden;
    ana.hidden = Boolean(d.wake); kose.hidden = !d.bed && !d.wake;
    kalite.hidden = etken.hidden = !d.wake;
    const why = !d.bed && !d.wake ? d.why?.[0] : null;
    neden.hidden = !why; neden.textContent = why ? `${why.name}: −${-why.minutes} dk` : "";
    if (d.wake) {
      kalite.replaceChildren(...d.options.quality.map((q, i) => { const b = dugme("cip", q); b.style.setProperty("--ton", HAVA[i]); b.classList.add("tonlu"); b.classList.toggle("secili", d.quality === q); b.setAttribute("aria-pressed", String(d.quality === q));
        b.addEventListener("click", () => k.vur(() => bas(b, "quality", { value: q }), { bekle: 260, oldu: () => { if (i === 3) { simsek = 1; k.sars(6); } if (i === 0) k.patlat(k.W / 2, k.H * 0.35, { kac: 46, guc: 0.6, r: PAL.altin }); } })); return b; }));
      etken.replaceChildren(...d.options.factors.map((f) => { const b = dugme("cip", f), v = d.factors.includes(f); b.classList.toggle("secili", v); b.setAttribute("aria-pressed", String(v)); b.addEventListener("click", () => bas(b, "factor", { value: f })); return b; }));
    }
    if (ilk) { gun = evre === "sabah" ? 0.3 : 0; uyudu = evre === "aksam" ? 0 : 0.6; }
  });
  return { kok, ver };
}
