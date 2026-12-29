// Sleep: one bay, seen in the evening, through the night and in the morning. "Yatıyorum" closes the eyes and opens them on the
// night, the moon breathes slowly while the night counts, "Uyandım" brings the sun up; how it was slept is the weather.
// The past week hangs in the sky as a constellation: the higher the star, the longer the night.
import { RAMPA, TAU, ara, dokular, dugme, el, gurultu, karma, sinirla, tuval, yakla, yumusak } from "./sahne-kit.js";

const HAVA = [150, 205, 42, 2];   // the inks of the four grades, best first
const iki = (x) => String(x).padStart(2, "0");
const sa = (dk) => `${Math.floor(dk / 60)}:${iki(Math.floor(dk) % 60)}`;

export function sahne({ bas }) {
  const kok = el("div", "sahne");
  let d = null, alindi = 0, evre = "aksam", gun = 0.2, kapak = 0, ayY = 0, gunesY = 0, bulut = 0, yagmur = 0, simsek = 0, kus = 0;

  const yat = dugme("", "Yatıyorum"), kalk = dugme("", "Uyandım"), kalk2 = dugme("cip dar", "uyandım"), once = dugme("cip", "-15 dk"), sil = dugme("cip", "sil");
  yat.addEventListener("click", () => k.vur(() => bas(yat, "bed"), { bekle: 620, oldu: () => { k.dalga(k.en * 0.76, ufuk() * 0.45, { h: 230, guc: 1.1 }); for (let i = 0; i < 9; i++) kayan(i * 0.09); } }));
  const uyan = (b) => k.vur(() => bas(b, "wake"), { bekle: 560, oldu: () => { const x = k.en * 0.66, y = ufuk(); k.dalga(x, y, { h: 38, guc: 1.6, basik: 0.4 }); k.patlat(x, y, { kac: 80, guc: 0.95, h: 40, sap: 20, r: 20, yukari: 90, ag: 160 }); k.sars(7); kapak = 0; } });
  kalk.addEventListener("click", () => uyan(kalk));
  kalk2.addEventListener("click", () => uyan(kalk2));
  const hangi = () => (d.wake ? "wake" : "bed");
  once.addEventListener("click", () => { const dk = Math.max(0, d[`${hangi()}_ago`] + Math.floor((performance.now() - alindi) / 60000)) + 15; if (dk <= 720) bas(once, hangi(), { minutes_ago: dk }); });
  sil.addEventListener("click", () => bas(sil, "clear", { what: hangi() }));
  const kose = el("div", "kose", once, sil), ana = el("div", "dizi", yat, kalk, kalk2), kalite = el("div", "dizi"), etken = el("div", "dizi sar"), neden = el("div", "soz kucukyazi tek");
  neden.dataset.delik = 0;
  kok.append(kose, neden, kalite, etken, ana);
  for (const e of [yat, kalk, kalk2, once, sil]) e.dataset.delik = 1;

  const alt = () => (ana.hidden ? kalite : ana);
  const ufuk = () => Math.max(60, (alt().offsetTop || k.boy) * 0.72);
  const kayan = (gec) => setTimeout(() => k.parca({ x: Math.random() * k.en, y: -6, vx: 190 + Math.random() * 120, vy: 80 + Math.random() * 60, omur: 1, boy: 12, g: "*", h: 220 }), gec * 1000);

  const k = tuval(kok, {
    hucre: 7.4,
    hareketli: () => kapak > 0.01 || Math.abs(gunesY - (evre === "sabah" ? 1 : 0)) > 0.01,
    dur() { gun = { aksam: 0.2, gece: 0, sabah: 1 }[evre]; gunesY = evre === "sabah" ? 1 : 0; ayY = 1 - gunesY; kapak = 0; },
    adim(dt) {
      gun = yakla(gun, { aksam: 0.2, gece: 0, sabah: 1 }[evre], 1.4, dt);
      gunesY = yakla(gunesY, evre === "sabah" ? 1 : 0, 1.7, dt);
      ayY = yakla(ayY, evre === "sabah" ? 0 : evre === "gece" ? 1 : 0.62, 1.3, dt);
      if (k.sarj && evre !== "sabah") kapak = evre === "gece" || d.next !== "bed" ? 0 : yumusak(k.sarj.t / 0.5);
      else kapak = yakla(kapak, 0, 3.2, dt);
      const i = d && evre === "sabah" ? d.options.quality.indexOf(d.quality) : -1;
      bulut = yakla(bulut, [0.05, 0.3, 0.62, 0.95][i] ?? 0.1, 1.2, dt);
      yagmur = yakla(yagmur, i === 3 ? 1 : 0, 1.2, dt);
      kus = yakla(kus, i === 0 ? 1 : 0, 0.8, dt);
      simsek *= Math.exp(-5 * dt);
      if (yagmur > 0.5 && Math.random() < dt * 0.12) simsek = 1;
    },
    ciz() {
      if (!d) return;
      const S = k.saat, U = ufuk(), us = Math.floor(U / k.hh), nefes = 1 + Math.sin(S * TAU / 9) * 0.045, sarj = k.sarj && d.next === "wake" ? yumusak(k.sarj.t / 0.6) : 0;
      const ax = k.en * 0.77, ay = ara(U + 40, U * 0.4, ayY), ar = Math.min(30, k.en * 0.075) * nefes, gx = k.en * 0.66, gy = ara(U + 46, U * 0.62, gunesY) - sarj * 34, gr = Math.min(34, k.en * 0.085);
      const gece = 1 - gun, altCiz = alt().offsetTop || k.boy;
      for (let i = 0; i < 110; i++) {   // stars stand still: only the planet's may blink
        const v = (0.25 + karma(i, 3) * 0.55) * gece;
        if (v > 0.12) k.koy(".·+."[i % 4], karma(i, 1) * k.en, karma(i, 2) * U, k.renk(225, v, 30));
      }
      for (let j = 0; j < us; j++) for (let i = 0; i < k.W; i++) {   // light above the horizon, then clouds
        const x = (i + 0.5) * k.hw, y = (j + 0.5) * k.hh, u = Math.hypot((x - gx) / k.en * 1.9, (y - U) / U);
        const isik = (gunesY * 0.85 + sarj * 0.7) * Math.pow(sinirla(1 - u), 1.5) * (0.62 + 0.38 * Math.sin(Math.atan2(y - gy, x - gx) * 11 + S * 0.35)) + gun * (1 - gunesY) * Math.pow(sinirla(1 - (U - y) / U * 1.5), 2) * 0.55;
        if (isik > 0.09) k.nokta(i, j, RAMPA[sinirla(Math.round(isik * 9), 1, 7)], k.renk(ara(18, 46, sinirla((U - y) / U + 0.1)), 0.2 + isik * 0.75, 80));
        const n = bulut > 0.08 && y < U * 0.78 ? dokular(x * 0.014 + S * 0.045, y * 0.05, 3) : 0, q = n - ara(0.72, 0.36, bulut);
        if (q > 0) k.nokta(i, j, RAMPA[sinirla(Math.round(2 + q * 24), 2, 8)], k.renk(ara(215, 225, bulut), sinirla((bulut > 0.8 ? 0.28 : 0.42) + q * 1.7 + simsek * 0.6), 16));
      }
      const kure = (mx, my, r, f) => { for (let y = Math.floor((my - r) / k.hh); y <= (my + r) / k.hh; y++) for (let x = Math.floor((mx - r) / k.hw); x <= (mx + r) / k.hw; x++) { if (y >= us) break; const nx = ((x + 0.5) * k.hw - mx) / r, ny = ((y + 0.5) * k.hh - my) / r, q = nx * nx + ny * ny; if (q <= 1) f(x, y, nx, ny, Math.sqrt(1 - q)); } };
      if (ayY > 0.05) kure(ax, ay, ar, (x, y, nx, ny, nz) => {
        const krater = dokular(nx * 2.2 + 9, ny * 2.2 + 4, nz * 2), v = sinirla(0.2 + (nx * -0.45 + ny * -0.35 + nz * 0.82) * (0.55 + krater * 0.75));
        k.nokta(x, y, RAMPA[sinirla(Math.round(v * 9), 2, 9)], k.renk(48, 0.3 + v * 0.7, 45));
      });
      if (gunesY > 0.02 || sarj > 0) kure(gx, gy, gr * (1 + Math.sin(S * 1.1) * 0.02), (x, y, nx, ny, nz) => { const v = 0.55 + nz * 0.45; k.nokta(x, y, v > 0.9 ? "@" : v > 0.75 ? "%" : "#", k.renk(ara(24, 48, nz), v, 95)); });
      if (kus > 0.05) for (let i = 0; i < 6; i++) { const x = (S * 17 + i * 21 + karma(i, 7) * 14) % (k.en + 60) - 30; k.koy(Math.sin(S * 6 + i) > 0 ? "v" : "~", x, U * 0.3 + Math.abs(i - 2.5) * 7 + Math.sin(S + i) * 3, k.renk(225, kus * 0.85, 25)); }
      for (let i = 0; i < k.W; i++) {   // two lines of hills in front of all that
        const x = (i + 0.5) * k.hw, u = Math.abs(x / k.en - 0.5) * 2, h1 = gurultu(x * 0.018, 2) * 26 * Math.pow(u, 0.8) + 3, h2 = gurultu(x * 0.03, 8) * 15 * Math.pow(u, 1.6);
        for (let j = Math.floor((U - h1) / k.hh); j < us; j++) { const y = (j + 0.5) * k.hh, on = y > U - h2; k.nokta(i, j, on ? ":" : j === Math.floor((U - h1) / k.hh) ? "^" : ".", k.renk(ara(235, 150, gun), (on ? 0.14 : 0.26) + gun * 0.12, 26)); }
      }
      for (let j = us; j * k.hh < altCiz - 3; j++) for (let i = 0; i < k.W; i++) {   // the sea, with the light's road on it
        const x = (i + 0.5) * k.hw, y = (j + 0.5) * k.hh, u = (y - U) / Math.max(20, altCiz - U), dalga = Math.sin(x * 0.11 / (0.5 + u) + S * 1.5 + j * 1.9) * Math.sin(x * 0.043 - S * 0.8 + j * 2.7);
        const yol = (mx, en) => Math.exp(-Math.pow((x - mx + dalga * 9) / (en * (0.55 + u * 1.5)), 2));
        const isik = yol(ax, 17) * ayY * gece * 0.95 + yol(gx, 30) * (gunesY + sarj * 0.8), v = 0.16 + gun * 0.1 + dalga * 0.13 + isik * (0.55 + dalga * 0.45);
        k.nokta(i, j, isik > 0.3 && dalga > -0.2 ? "=" : v > 0.24 ? "~" : v > 0.12 ? "-" : ".", k.renk(isik > 0.2 ? (gunesY > ayY ? 36 : 48) : 215, sinirla(v), isik > 0.2 ? 80 : 45));
      }
      if (yagmur > 0.05) for (let i = 0; i < k.W * 0.9 * yagmur; i++) { const x = karma(i, 5) * k.en, hiz = 160 + karma(i, 6) * 90, y = (karma(i, 7) * U * 1.4 + S * hiz) % (U * 1.35); k.koy("/", x - y * 0.18, y, k.renk(212, 0.5 + simsek * 0.4, 50)); }
      if (simsek > 0.4) { let x = k.en * 0.24; for (let y = 6; y < U; y += k.hh) { x += (karma(Math.floor(y), 2, Math.floor(S)) - 0.5) * 18; k.koy("#", x, y, k.renk(48, 1, 90)); } }

      const hafta = d.week || [], gx0 = 14, gen = k.en * 0.5, yer = (g, i) => [gx0 + i / 6 * gen, ara(U * 0.8, 14, sinirla((g.minutes - 240) / 360))];
      let onceki = null;
      if (evre === "aksam") hafta.forEach((g, i) => {   // the week, star to star
        if (!g.minutes) { onceki = null; return; }
        const p = yer(g, i);
        if (onceki) k.cizgi(...onceki, ...p, k.renk(228, 0.72, 40), "·");
        onceki = p;
      });
      if (evre === "aksam") hafta.forEach((g, i) => {
        if (!g.minutes) return;
        const [x, y] = yer(g, i), h = HAVA[d.options.quality.indexOf(g.quality)] ?? 48;
        for (const [a, b, c] of [[0, 0, "@"], [-1, 0, "-"], [1, 0, "-"], [0, -1, "'"], [0, 1, "."]]) k.koy(c, x + a * k.hw, y + b * k.hh, k.renk(h, c === "@" ? 1 : 0.7, 80));
      });

      const gecti = d.minutes ?? (d.bed && !d.wake ? d.bed_ago + (performance.now() - alindi) / 60000 : null), ort = hafta.filter((g) => g.minutes), dk = gecti ?? (ort.length ? ort.reduce((t, g) => t + g.minutes, 0) / ort.length : null);
      if (evre !== "aksam" && dk !== null) {
        k.sil(0, 0, 25 * k.hw, 8.6 * k.hh);
        k.rakam(sa(dk), 8, 10, k.renk(evre === "gece" ? 225 : 40, 1, 60), { bos: true });
        k.yaz(evre === "gece" ? `${d.bed} yattın` : `${d.bed || "?"} → ${d.wake || "?"}`, 7, k.hh * 7.4, 11.5, k.renk(225, 0.85, 30));
      } else if (dk !== null) k.yaz(`hafta ortalaması ${sa(dk)}`, 8, U - k.hh * 0.9, 11, k.renk(228, 0.75, 25));
      if (kapak > 0.01) {   // eyelids
        const yari = k.boy / 2, q = kapak * yari * 1.04;
        for (let j = 0; j < k.H; j++) { const y = (j + 0.5) * k.hh; for (let i = 0; i < k.W; i++) { const egim = Math.pow(((i + 0.5) / k.W - 0.5) * 2, 2) * 26 * (1 - kapak), kenar = Math.min(y, k.boy - y); if (kenar < q + egim) k.nokta(i, j, kenar > q + egim - k.hh * 1.2 ? "=" : " ", k.renk(250, 0.6)); } }
      }
    },
  });
  const ver = k.durum((yeni) => {
    const ilk = !d;
    d = yeni; alindi = performance.now();
    evre = d.wake ? "sabah" : d.bed ? "gece" : d.next === "wake" ? "gece" : "aksam";
    kok.style.setProperty("--ton", { aksam: 262, gece: 228, sabah: 34 }[evre]);
    yat.hidden = d.bed || d.wake || d.next === "wake"; kalk.hidden = Boolean(d.wake) || !yat.hidden; kalk2.hidden = yat.hidden;
    ana.hidden = Boolean(d.wake); kose.hidden = !d.bed && !d.wake;
    kalite.hidden = etken.hidden = !d.wake;
    const az = !d.bed && !d.wake ? d.why?.[0] : null;
    neden.hidden = !az; neden.textContent = az ? `${az.name}: −${-az.minutes} dk` : "";
    if (d.wake) {
      kalite.replaceChildren(...d.options.quality.map((q, i) => { const b = dugme("cip", q); b.style.setProperty("--ton", HAVA[i]); b.style.setProperty("--hat", `hsl(${HAVA[i]} 50% 52%)`); b.classList.toggle("secili", d.quality === q); b.setAttribute("aria-pressed", String(d.quality === q)); b.dataset.delik = 1;
        b.addEventListener("click", () => k.vur(() => bas(b, "quality", { value: q }), { h: HAVA[i], bekle: 260, oldu: () => { const r = b.getBoundingClientRect(), o = kok.getBoundingClientRect(); k.dalga(r.x - o.x + r.width / 2, r.y - o.y, { h: HAVA[i], guc: 0.9 }); if (i === 3) { simsek = 1; k.sars(9); } if (i === 0) k.patlat(k.en / 2, ufuk() * 0.6, { kac: 46, guc: 0.7, h: 48, harf: "*+.°" }); } })); return b; }));
      etken.replaceChildren(...d.options.factors.map((f) => { const b = dugme("cip", f), v = d.factors.includes(f); b.classList.toggle("secili", v); b.setAttribute("aria-pressed", String(v)); b.dataset.delik = 1; b.addEventListener("click", () => bas(b, "factor", { value: f })); return b; }));
    }
    if (ilk) { gun = { aksam: 0.2, gece: 0, sabah: 0.4 }[evre]; ayY = evre === "sabah" ? 0 : 0.2; }
  });
  return { kok, ver };
}
