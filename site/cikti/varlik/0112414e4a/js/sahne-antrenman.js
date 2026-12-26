// Training: a figure that does the day's work: lifts, walks uphill, or sits and breathes. "Bugün yaptım" is its last big one.
// "Antrenmanı gör" opens the day beside it: every exercise with its sets, and the week's days turn pages.
import { GUNLER, RAMPA, TAU, dugme, el, kapat, sinirla, tuval, yakla, yumusak } from "./sahne-kit.js";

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
  const kok = el("div", "sahne antren"), ad = el("div", "ink iri tek"), alt = el("div", "soz tek kucukyazi"), yazi = el("div", "", ad, alt), yap = dugme("", "Bugün yaptım"), geri = dugme("cip", "geri al"), kose = el("div", "kose", geri);
  const gor = dugme("", "Antrenmanı gör"), dbas = el("div", "ink iri tek"), dalt = el("div", "soz kucukyazi"), liste = el("div", "hareketler"), detay = el("div", "antrdetay", el("div", "antrbas", dbas, dalt), liste);
  kok.style.setProperty("--ton", 16);
  yazi.style.textAlign = "center";
  let d = null, faz = 0, hiz = 1, guc = 0, gosterilen = 0, acik = false;
  const gunler = GUNLER.map((g, i) => { const b = dugme("", g[0]); b.addEventListener("click", () => { if (acik) goster(i); else if (i <= d.weekday && !d.week[i].done && d.week[i].name) isaretle(b, d.weekday - i); }); b.addEventListener("pointerenter", () => { if (!acik) goster(i); }); b.addEventListener("pointerleave", () => { if (!acik) goster(d.weekday); }); return b; });
  const hafta = el("div", "hafta", ...gunler);
  yap.addEventListener("click", () => isaretle(yap, 0));
  geri.addEventListener("click", () => k.vur(() => bas(geri, "undo"), { h: 16 }));
  gor.addEventListener("click", () => ac(!acik));
  detay.hidden = true;
  const devam = () => liste.classList.toggle("devam", liste.scrollHeight - liste.clientHeight - liste.scrollTop > 4);   // more below the edge
  liste.addEventListener("scroll", devam);
  kok.append(kose, detay, yazi, hafta, el("div", "dizi", gor, yap));
  for (const e of [detay, yazi]) e.dataset.delik = 0;
  for (const e of [yap, gor, geri, ...gunler]) e.dataset.delik = 1;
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
  const isaretle = (b, ago) => k.vur(() => bas(b, "done", ago ? { ago } : {}), { h: 16, bekle: 620, oldu: () => { ac(false); guc = 1; const z = zemin(); k.dalga(k.en / 2, z, { h: 28, guc: 1.3, basik: 0.22 }); k.patlat(k.en / 2, z - 10, { kac: 80, guc: 0.9, h: 20, yukari: 220, ag: 520 }); k.sars(13); } });
  const zemin = () => (acik ? hafta : yazi).offsetTop - 14;
  const sahnesi = () => (acik ? Math.min(220, k.en * 0.36) : k.en);   // how wide the figure's place is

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
  const k = tuval(kok, {
    hucre: 6.4, fps: 30,
    hareketli: () => guc > 0.05,
    dur() { faz = 0.6; },
    adim(dt) {
      guc = Math.max(0, guc - dt * 0.6);
      hiz = yakla(hiz, 1 + (k.sarj ? 2.2 : 0) + guc * 2.4, 5, dt);
      faz += dt * hiz;
      if (d && (k.sarj || guc > 0.2) && Math.random() < dt * 24) k.parca({ x: sahnesi() / 2 + (Math.random() - 0.5) * 40, y: zemin() - 110, vx: (Math.random() - 0.5) * 160, vy: -60 - Math.random() * 60, ag: 420, omur: 0.8, boy: 8, g: "'", h: 200 });
    },
    ciz() {
      if (!d) return;
      const Z = zemin(), t = tur(d.week[gosterilen]), O = Math.min(Z * { dinlen: 1.35, yuru: 0.98, kaldir: 0.83 }[t], 250, acik ? sahnesi() * 0.86 : 250), mx = sahnesi() / 2, K = kemikler(), yapildi = d.week[gosterilen].done;
      for (let n = 0; n < 4; n++) for (let x = (n * 7) % 13; x < sahnesi(); x += 9 + n * 4) k.koy(n ? "·" : "-", x, Z + n * k.hh, k.renk(16, 0.3 - n * 0.06, 25));
      if (t === "dinlen") for (let i = 0; i < 3; i++) { const u = ((faz * 0.16 + i / 3) % 1), r = 30 + u * 90; for (let n = 0; n < 60; n++) { const a = n / 60 * TAU; k.koy("·", mx + Math.cos(a) * r, Z - O * 0.3 + Math.sin(a) * r * 0.75, k.renk(262, (1 - u) * 0.42, 40)); } }
      const i0 = Math.floor((mx - O * 0.62) / k.hw), i1 = Math.ceil((mx + O * 0.62) / k.hw), j0 = Math.max(0, Math.floor((Z - O * 1.05) / k.hh)), j1 = Math.floor(Z / k.hh);
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
        const x = ((i + 0.5) * k.hw - mx) / O, y = (Z - (j + 0.5) * k.hh) / O;
        let en = 1, nx = 0, ny = 0, tur_ = 0;
        for (const [ax, ay, bx, by, r, c] of K) {
          const vx = bx - ax, vy = by - ay, u = sinirla(((x - ax) * vx + (y - ay) * vy) / (vx * vx + vy * vy || 1e-6)), qx = x - ax - vx * u, qy = y - ay - vy * u, R = Math.max(r, k.hw * 0.5 / O), q = Math.hypot(qx, qy) / R;
          if (q < en) { en = q; nx = qx / R; ny = qy / R; tur_ = c; }
        }
        if (en >= 1) continue;
        const v = sinirla(0.16 + (nx * -0.5 + ny * 0.55 + Math.sqrt(1 - en * en) * 0.68) * 0.85) * (tur_ === 3 ? 0.55 : 1);
        k.nokta(i, j, tur_ === 1 ? "=" : RAMPA[sinirla(Math.round(v * 9), 2, 9)], k.renk(tur_ === 1 ? 210 : tur_ === 2 ? 48 : yapildi ? 146 : 16, 0.2 + v * 0.8, tur_ === 1 ? 20 : 75));
      }
      if (acik) return;
      const n = d.week.filter((g) => g.done).length;
      k.rakam(n, 5, 5, k.renk(16, 1, 60)); k.yaz(`/ ${d.week.filter((g) => g.name && tur(g) !== "dinlen").length} bu hafta`, 6, 5 + 6 * k.hh, 11, k.renk(16, 0.8, 25));
    },
  });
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
