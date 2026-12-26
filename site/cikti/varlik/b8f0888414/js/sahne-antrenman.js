// Training: a knight in the yard that does the day's work: lifts, walks uphill, or sits and breathes. "Bugün yaptım" is the
// last big one. "Antrenmanı gör" opens the day beside the knight: every exercise with its sets, and the week's days turn pages.
import { GUNLER, TAU, dokular, dugme, el, kapat, karma, sinirla, yakla, yumusak } from "./sahne-kit.js";
import { PAL, alev, bulutSeridi, gokyuzu, isikli, piksel, sayac, sicaklik, tugla, ustu } from "./piksel.js";


const tur = (g) => (/dinlen|rest/i.test(`${g.name} ${g.program}`) || !g.name ? "dinlen" : /yürü|koş|walk|run|bisiklet/i.test(`${g.name} ${g.program}`) ? "yuru" : "kaldir");
/** What the day is called: of two programs that take turns, the one whose turn it is. */
const isim = (g) => (g.part && g.part !== g.program ? g.part : g.name);
const kilo = new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 2 });
const olcu = (m) => (m.sets && m.reps ? `${m.sets} × ${m.reps}` : m.reps || (m.sets ? `${m.sets} set` : ""));
const kol = (ax, ay, bx, by, l1, l2, yon) => {   // where the joint between two bones lies
  const dx = bx - ax, dy = by - ay, u = sinirla(Math.hypot(dx, dy), 0.01, (l1 + l2) * 0.999), a = Math.acos(sinirla((l1 * l1 + u * u - l2 * l2) / (2 * l1 * u), -1, 1)), e = Math.atan2(dy, dx) + a * yon;
  return [ax + Math.cos(e) * l1, ay + Math.sin(e) * l1];
};

export function sahne({ bas }) {
  const kok = el("div", "sahne antren"), ad = el("div", "ink iri tek"), alt = el("div", "soz tek kucukyazi"), yazi = el("div", "", ad, alt), yap = dugme("", "Bugün yaptım"), geri = dugme("cip", "geri al"), kose = el("div", "kose", geri), sayi = sayac();
  const gor = dugme("", "Antrenmanı gör"), dbas = el("div", "ink iri tek"), dalt = el("div", "soz kucukyazi"), liste = el("div", "hareketler"), detay = el("div", "antrdetay", el("div", "antrbas", dbas, dalt), liste);
  kok.style.setProperty("--ton", 8);
  yazi.style.textAlign = "center";
  let d = null, faz = 0, hiz = 1, guc = 0, gosterilen = 0, acik = false;
  const gunler = GUNLER.map((g, i) => { const b = dugme("", g[0]); b.addEventListener("click", () => { if (acik) goster(i); else if (i <= d.weekday && !d.week[i].done && d.week[i].name) isaretle(b, d.weekday - i); }); b.addEventListener("pointerenter", () => { if (!acik) goster(i); }); b.addEventListener("pointerleave", () => { if (!acik) goster(d.weekday); }); return b; });
  yap.addEventListener("click", () => isaretle(yap, 0));
  geri.addEventListener("click", () => k.vur(() => bas(geri, "undo")));
  gor.addEventListener("click", () => ac(!acik));
  detay.hidden = true;
  const devam = () => liste.classList.toggle("devam", liste.scrollHeight - liste.clientHeight - liste.scrollTop > 4);   // more below the edge
  liste.addEventListener("scroll", devam);
  kok.append(sayi.kutu, kose, detay, yazi, el("div", "hafta", ...gunler), el("div", "dizi", gor, yap));
  function goster(i) {
    if (!d) return;
    gosterilen = i;
    const g = d.week[i], ne = [i === d.weekday ? "bugün" : GUNLER[i], g.minutes ? `${g.minutes} dk` : "", g.done ? "yapıldı" : ""].filter(Boolean).join(" · ");
    ad.textContent = dbas.textContent = isim(g) || "Boş gün"; alt.textContent = dalt.textContent = ne;
    liste.replaceChildren(...(g.note ? [el("div", "antrnot", g.note)] : []), ...(g.moves ?? []).map((m) => el("div", "hareket",
      el("span", "tek", m.name), el("b", "", olcu(m)),
      el("div", "soz", m.muscle ? el("span", "kas", m.muscle) : null, m.kilos.length ? el("span", "", `${m.kilos.map((x) => kilo.format(x)).join(" / ")} kg`) : null, m.note ? el("span", "", m.note) : null))));
    liste.scrollTop = 0; devam();
    gunler.forEach((b, j) => b.classList.toggle("bakilan", acik && j === i));
    k.calis();
  }
  /** Which days can be pressed: with the day open all of them turn the page, else the past ones that are not done. */
  const gunleriAyarla = () => d.week.forEach((g, i) => { kapat(gunler[i], !acik && (i > d.weekday || g.done || !g.name)); gunler[i].style.opacity = !acik && i > d.weekday ? 0.55 : 1; });
  function ac(yeni) {
    if (!d || acik === yeni) return;
    acik = yeni; detay.hidden = !acik; yazi.hidden = acik; kok.classList.toggle("acik", acik);
    gor.textContent = acik ? "Kapat" : "Antrenmanı gör"; gor.setAttribute("aria-expanded", String(acik));
    gunleriAyarla(); goster(d.weekday); k.yenile();
  }
  const isaretle = (b, ago) => k.vur(() => bas(b, "done", ago ? { ago } : {}), { bekle: 620, oldu: () => { ac(false); guc = 1; const z = zemin(); k.dalga(k.W / 2, z, { guc: 1.1, basik: 0.2 }); k.patlat(k.W / 2, z - 4, { kac: 80, guc: 0.7, r: PAL.tahta, yukari: 90, ag: 230 }); k.sars(9); } });
  const zemin = () => Math.round(k.H * 0.86);

  /** The figure as bones [x0, y0, x1, y1, radius, ink] in heights of a person, feet at 0, up is positive. */
  function kemikler() {
    const t = tur(d.week[gosterilen]), S = faz, K = [];
    if (t === "kaldir") {
      const f = (S * 0.42) % 1, c = f < 0.5 ? yumusak(Math.sin(f * TAU) * 1.02) : 0, it = f >= 0.5 ? yumusak(Math.sin((f - 0.5) * TAU) * 1.15) : 0, kalca = 0.5 - 0.2 * c, omuz = kalca + 0.31, bar = omuz + 0.03 + 0.34 * it;
      for (const s of [-1, 1]) {
        const [dx, dy] = kol(s * 0.06, kalca, s * 0.15, 0.02, 0.27, 0.27, s), [ex, ey] = kol(s * 0.115, omuz, s * 0.21, bar, 0.17, 0.2, -s);
        K.push([s * 0.06, kalca, dx, dy, 0.05, 0], [dx, dy, s * 0.15, 0.02, 0.038, 0], [s * 0.14, 0.012, s * 0.2, 0.012, 0.025, 0], [s * 0.115, omuz, ex, ey, 0.038, 0], [ex, ey, s * 0.21, bar, 0.032, 0]);
      }
      K.push([0, kalca, 0, omuz - 0.02, 0.075, 0], [-0.09, omuz - 0.02, 0.09, omuz - 0.02, 0.045, 0], [0, omuz + 0.13, 0, omuz + 0.15, 0.062, 0]);
      const eg = 0.02 * Math.sin(S * 9) * (0.4 + it), agirlik = 1 + Math.min(3, d.week.filter((g) => g.done).length);
      K.push([-0.5, bar - eg, 0, bar + eg * 0.4, 0.012, 1], [0, bar + eg * 0.4, 0.5, bar - eg, 0.012, 1]);
      for (const s of [-1, 1]) for (let n = 0; n < agirlik; n++) { const x = s * (0.37 + n * 0.04), r = 0.12 - n * 0.016; K.push([x, bar - eg - r, x, bar - eg + r, 0.017, 2]); }
    } else if (t === "yuru") {
      const f = S * 4.6, e = 0.16, y0 = (x) => 0.05 + x * e, kalca = 0.53 + Math.abs(Math.sin(f)) * 0.018, on = 0.05, ox = on + 0.05, omuz = kalca + 0.3;
      for (const s of [0, Math.PI]) {
        const q = f + s, ax = Math.sin(q) * 0.2, ay = y0(ax) + Math.max(0, Math.cos(q)) * 0.09, [dx, dy] = kol(0, kalca, ax, ay, 0.27, 0.27, 1), b = -Math.sin(q) * 0.75, ex = ox + Math.sin(b) * 0.16, ey = omuz - Math.cos(b) * 0.16;
        const r = s ? 0 : 3;
        K.push([0, kalca, dx, dy, 0.05, r], [dx, dy, ax, ay, 0.036, r], [ax, ay - 0.01, ax + 0.075, ay - 0.004, 0.022, r], [ox, omuz, ex, ey, 0.034, r], [ex, ey, ex + Math.cos(b * 0.7) * 0.14, ey + 0.07 + Math.sin(b) * 0.06, 0.03, r]);
      }
      K.push([0, kalca, ox, omuz, 0.07, 0], [ox + 0.03, omuz + 0.13, ox + 0.035, omuz + 0.145, 0.062, 0], [-0.42, y0(-0.42) - 0.045, 0.42, y0(0.42) - 0.045, 0.022, 1], [0.42, y0(0.42) - 0.04, 0.47, 0.62, 0.016, 1], [0.36, 0.63, 0.47, 0.62, 0.02, 1]);
      for (let n = 0; n < 5; n++) { const x = 0.4 - ((n / 5 + f * 0.07) % 1) * 0.8; K.push([x, y0(x) - 0.03, x - 0.05, y0(x - 0.05) - 0.03, 0.01, 2]); }
    } else {
      const n = Math.sin(S * TAU / 8) * 0.5 + 0.5, y = 0.1, omuz = 0.42 + n * 0.02;
      for (const s of [-1, 1]) K.push([s * 0.07, y, s * 0.27, y - 0.03, 0.052, 0], [s * 0.27, y - 0.03, -s * 0.04, y - 0.06, 0.04, 0], [s * (0.11 + n * 0.008), omuz, s * 0.2, omuz - 0.17, 0.036, 0], [s * 0.2, omuz - 0.17, s * 0.2, y + 0.04, 0.03, 0]);
      K.push([0, y + 0.02, 0, omuz - 0.02, 0.075 + n * 0.008, 0], [-0.09, omuz - 0.01, 0.09, omuz - 0.01, 0.043, 0], [0, omuz + 0.13, 0, omuz + 0.145, 0.062, 0]);
    }
    return K;
  }
  const k = piksel(kok, {
    yer: () => { const y = ustu(kok, acik ? kok.querySelector(".hafta") : yazi)(); return acik ? { ...y, en: Math.min(220, kok.clientWidth * 0.36) } : y; }, fps: 15,
    hareketli: () => guc > 0.05,
    dur() { faz = 0.6; },
    adim(dt) {
      guc = Math.max(0, guc - dt * 0.6); hiz = yakla(hiz, 1 + (k.sarj ? 2.2 : 0) + guc * 2.4, 5, dt); faz += dt * hiz;
      if (d && (k.sarj || guc > 0.2) && Math.random() < dt * 24) k.parca({ x: k.W / 2 + (Math.random() - 0.5) * 16, y: k.H * 0.34, vx: (Math.random() - 0.5) * 80, vy: -30 - Math.random() * 30, ag: 210, omur: 0.8, r: PAL.su, v: 0.9 });
    },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, yer = zemin(), q = Math.floor(t * 6) % 3, sur = Math.round(H * 0.3), G = k.acik() ? PAL.aksam : PAL.gece, M = [[Math.round(W * 0.13), Math.round(H * 0.46)], [Math.round(W * 0.87), Math.round(H * 0.46)]], bulut = k.sakla("bulut", () => bulutSeridi(W, sur + 8, 0.5, 3));
      k.arka(`avlu ${q}`, (a) => {
        gokyuzu(a, sur + 8, 0, { r: G, ay: [W * 0.7, H * 0.13, 6], bulut });
        const I = M.map((m) => [m[0], m[1] - 6, 0.85 + q * 0.07, 420]), amb = k.acik() ? 0.8 : 0.44;
        for (let y = sur; y < H; y++) for (let x = 0; x < W; x++) { if (y < sur + 5 && Math.floor(x / 7) % 2) continue; const s = sicaklik(I, x, y); if (y < yer) isikli(a, x, y, tugla(x, y) + (y < sur + 6 ? 0.16 : 0), amb, s); else isikli(a, x, y, 0.4 + 0.2 * dokular(x * 0.12, y * 0.4, 5) + (karma(x, y, 6) > 0.96 ? 0.2 : 0), amb, s); }
        for (const [x0, v] of [[0.27, 0], [0.31, 1], [0.35, 2]]) { const x = Math.round(W * x0), boy = [30, 25, 28][v]; a.kare(x, yer - boy, 2, boy, PAL.tahta, (i) => 0.55 - i * 0.2); if (v === 1) for (let y = 0; y < 8; y++) a.kare(x - 4 + Math.abs(y - 4) * 0.5, yer - boy + y, 5, 1, PAL.celik, 0.72 - y * 0.05); else for (let y = 0; y < 7; y++) a.kare(x + 1 - y / 3.5, yer - boy - 7 + y, Math.max(1, y / 1.8), 1, PAL.celik, 0.85); }
        a.kare(W * 0.24, yer - 13, W * 0.14, 2, PAL.tahta, 0.5);
      });
      for (const m of M) { p.kare(m[0] - 1, m[1], 3, 9, PAL.tahta, 0.45); p.kare(m[0] - 2, m[1] - 1, 5, 2, PAL.celik, 0.4); alev(p, m[0], m[1] - 2, 12, t, m[0]); }
      const S = Math.min(H * 0.74, W * 0.62), cx = W / 2, K = kemikler().sort((a, b) => (b[5] === 3) - (a[5] === 3));
      for (let i = -S * 0.34; i <= S * 0.34; i++) for (let j = 0; j < 3; j++) if (karma(i | 0, j) > 0.25 + Math.abs(i) / S) p.t(cx + i, yer + 1 + j, PAL.tas, 0.04);
      for (const [x0, y0, x1, y1, r, tur] of K) {
        const a = [cx + x0 * S, yer - y0 * S], b = [cx + x1 * S, yer - y1 * S], R = Math.max(0.9, r * S * (r < 0.03 ? 1 : r >= 0.07 ? 1.12 : 1.34));
        if (Math.abs(r - 0.062) < 0.001) { kask(p, b[0], (a[1] + b[1]) / 2 + 1, r * S * 1.42, t); continue; }
        const govde = r >= 0.07, m = tur === 1 ? PAL.tahta : tur === 2 ? PAL.tas : govde ? PAL.kan : PAL.celik, v = tur === 3 ? 0.5 : 1, L = Math.max(1, Math.hypot(b[0] - a[0], b[1] - a[1])), nx = -(b[1] - a[1]) / L, ny = (b[0] - a[0]) / L;
        const X0 = Math.min(a[0], b[0]) - R - 1, X1 = Math.max(a[0], b[0]) + R + 1, Y0 = Math.min(a[1], b[1]) - R - 1, Y1 = Math.max(a[1], b[1]) + R + 1;
        for (let y = Math.floor(Y0); y <= Y1; y++) for (let x = Math.floor(X0); x <= X1; x++) {
          const u = sinirla(((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / (L * L)), dx = x - a[0] - (b[0] - a[0]) * u, dy = y - a[1] - (b[1] - a[1]) * u, e = Math.hypot(dx, dy) / R; if (e > 1) continue;
          const nz = Math.sqrt(1 - e * e), l = 0.18 + 0.8 * Math.max(0, (dx / R) * -0.42 + (dy / R) * -0.55 + nz * 0.62), hal = govde ? (Math.abs(u - 0.12) < 0.07 ? 0.3 : 0) : tur === 0 || tur === 3 ? (u < 0.12 || u > 0.9 ? 0.14 : 0) : 0; p.t(x, y, govde && Math.abs(u - 0.12) < 0.07 ? PAL.altin : m, (l + hal) * v + (tur === 2 ? 0.16 : 0));
        }
      }
      const n = d.week.filter((g) => g.done).length; sayi.yaz(n, `/ ${d.week.filter((g) => g.name && tur(g) !== "dinlen").length} bu hafta`);
    },
  });
  function kask(p, x, y, r, t) {   // a great helm with a red plume
    for (let i = 0; i < 9; i++) for (let j = 0; j < 2 + (i < 5 ? 1 : 0); j++) p.t(x - 1 - i * 0.75 + Math.sin(t * 5 + i * 0.6) * 0.6, y - r * 1.25 - 1 + i * i * 0.09 + j - (i < 3 ? 2 - i : 0) * 0.8, PAL.kan, 0.72 - i * 0.035 - j * 0.1);
    p.top(x, y, r * 1.18, PAL.celik, { rx: r, amb: 0.2, guc: 0.8, v: (l, nx, ny) => (Math.abs(ny + 0.02) < 0.13 && Math.abs(nx) < 0.78 ? 0 : Math.abs(nx) < 0.1 ? 0.9 : ny > 0.25 && Math.abs(nx) > 0.2 && (Math.round(nx * 9) + Math.round(ny * 9)) % 3 === 0 ? 0.1 : l) });
  }
  const ver = k.durum((yeni) => {
    d = yeni;
    geri.hidden = kose.hidden = !d.undo;
    d.week.forEach((g, i) => { const b = gunler[i]; b.classList.toggle("dolu", g.done); b.classList.toggle("bugun", i === d.weekday); b.setAttribute("aria-label", `${GUNLER[i]}: ${isim(g) || "boş"}${g.done ? ", yapıldı" : ""}`); });
    gunleriAyarla();
    const b = d.week[d.weekday];
    yap.textContent = b.done ? "Tamam" : "Bugün yaptım";
    kapat(yap, b.done || !b.name);
    goster(acik ? gosterilen : d.weekday);
  });
  return { kok, ver };
}
