// The calendar: every day is that night's moon, as it will really stand. The chosen day's moon is the big one over the hills;
// what falls on a day is written under it.
import { AYLAR, GUNLER, TAU, dokular, dugme, el, gunParca, gurultu, kapat, karma, kutu, sinirla, yakla } from "./sahne-kit.js";
import { B as PX, PAL, R, ayCiz, bay, gokyuzu, piksel, rampa } from "./piksel.js";


const TUR = { task: ["iş", 268], pay: ["ödeme", 4], workout: ["antrenman", 146], birthday: ["doğum günü", 336], show: ["yeni bölüm", 188] };
const GUN = 86400000, GUNDUZ = R("1c1830", "3a3158", "85602c", "c48c2c", "ecbc4c");   // the small moons on a light page
/** The moon's age as a share of its month: 0 new, 0.5 full (mean month from the new moon of 6 January 2000, 18:14 UTC). */
export const evre = (utc) => { const x = (utc + GUN / 2 - Date.UTC(2000, 0, 6, 18, 14)) / GUN / 29.530588853; return x - Math.floor(x); };
export const evreAdi = (e) => ["yeni ay", "hilal", "ilk dördün", "şişkin ay", "dolunay", "şişkin ay", "son dördün", "hilal"][Math.floor(((e + 1 / 16) % 1) * 8)];

export function sahne({ bas }) {
  const kok = el("div", "sahne takvimli"), baslik = el("div", "ink iri tek"), alt = el("div", "soz kucukyazi tek"), olaylar = el("div"), ay = el("div", "ink iri tek"), once = dugme("cip", "‹", "önceki ay"), sonra = dugme("cip", "›", "sonraki ay"), izgara = el("div", "ayizgara");
  const sol = el("div", "aysol", baslik, alt, olaylar);
  // the day that was touched: something new for it, and whether it is free of work
  const yeni = kutu("Yeni iş"), ekle = dugme("dar", "Ekle"), izin = dugme("dar", "İzinliyim"), gunsatir = el("div", "dizi gunsatir", yeni, ekle, izin);
  let acik = false;
  const eklet = async () => { const name = yeni.value.trim(); if (name && await bas(ekle, "add", { name, date: sec })) yeni.value = ""; else yeni.focus(); };
  ekle.addEventListener("click", eklet); yeni.maxLength = 80; gunsatir.hidden = true;
  yeni.addEventListener("keydown", (e) => { if (e.key === "Enter") eklet(); });
  izin.addEventListener("click", () => bas(izin, "off", { date: sec, on: !d.off.includes(sec) }));
  const sag = el("div", "aysag", el("div", "aybas", once, ay, sonra), izgara, gunsatir);
  kok.append(sol, sag);
  let d = null, kay = 0, sec = "", E = 0, hedefE = 0, B = [2026, 0, 1], gunler = [];
  const iso = (u) => new Date(u).toISOString().slice(0, 10), utc = (s) => Date.UTC(...gunParca(s));
  once.addEventListener("click", () => { kay--; kurAy(); });
  sonra.addEventListener("click", () => { kay++; kurAy(); });

  function secil(g) {
    sec = g;
    const u = utc(g), e = evre(u), [, a, gun] = gunParca(g), fark = Math.round((u - utc(d.today)) / GUN);
    hedefE = e;
    baslik.textContent = `${gun} ${AYLAR[a]} ${GUNLER[(new Date(u).getUTCDay() + 6) % 7]}`;
    alt.textContent = `${fark === 0 ? "Bugün" : fark === 1 ? "Yarın" : fark > 0 ? `${fark} gün sonra` : `${-fark} gün önce`} · ${evreAdi(e)}`;
    const o = d.events.filter((x) => x.date === g), izinli = d.off?.includes(g);
    gunsatir.hidden = !acik || !d.off; kok.classList.toggle("gunacik", !gunsatir.hidden); izin.classList.toggle("secili", Boolean(izinli)); izin.setAttribute("aria-pressed", String(Boolean(izinli)));
    const bosluk = gunler.length ? (new Date(utc(gunler[0].g)).getUTCDay() + 6) % 7 : 0, hafta = Math.floor((gunler.findIndex((x) => x.g === g) + bosluk) / 7);
    gunler.forEach((x, i) => x.b.classList.toggle("buhafta", Math.floor((i + bosluk) / 7) === hafta));   // a narrow box keeps only this week while the day is open
    olaylar.replaceChildren(...o.slice(0, 4).map((x) => { const i = el("i", "nokta"), s = el("div", "olay", i, el("span", "tek", x.name)); i.style.background = `hsl(${TUR[x.kind]?.[1] ?? 268} 65% 58%)`; s.title = TUR[x.kind]?.[0] || ""; return s; }));
    if (izinli) olaylar.append(el("div", "soz kucukyazi", "İzinli"));
    if (o.length > 4) olaylar.append(el("div", "soz kucukyazi", `ve ${o.length - 4} tane daha`));
    for (const b of gunler) { b.b.classList.toggle("secili", b.g === g); b.b.setAttribute("aria-pressed", String(b.g === g)); }
    k.yenile(); kucuk.yenile(); requestAnimationFrame(kucuk.yenile);
  }
  function kurAy() {
    kay = sinirla(kay, 0, 3);
    const ilk = Date.UTC(B[0], B[1] + kay, 1), t = new Date(ilk), bos = (t.getUTCDay() + 6) % 7, son = new Date(Date.UTC(B[0], B[1] + kay + 1, 0)).getUTCDate();
    ay.textContent = `${AYLAR[t.getUTCMonth()]} ${t.getUTCFullYear()}`;
    kapat(once, kay <= 0); kapat(sonra, kay >= 3);
    gunler = Array.from({ length: son }, (_, i) => {
      const g = iso(ilk + i * GUN), o = d.events.filter((x) => x.date === g), b = dugme(`${g === d.today ? "bugun" : ""}${o.length ? " var" : ""}${d.off?.includes(g) ? " izin" : ""}`, String(i + 1), `${i + 1} ${AYLAR[t.getUTCMonth()]}${o.length ? `: ${o.map((x) => x.name).join(", ")}` : ""}`);
      if (!i) b.style.gridColumn = bos + 1;
      b.addEventListener("click", () => { acik = g === sec ? !acik : true; secil(g); });
      return { g, b, e: evre(ilk + i * GUN), tur: [...new Set(o.map((x) => x.kind))].slice(0, 3) };
    });
    izgara.replaceChildren(...GUNLER.map((g) => el("span", "", g[0])), ...gunler.map((x) => x.b));
    secil(gunler.some((x) => x.g === sec) ? sec : kay ? gunler[0].g : d.today);
  }
  const kucuk = piksel(kok, {   // the small moons, one behind each day
    yer: () => ({ x: izgara.offsetLeft + sag.offsetLeft, y: izgara.offsetTop + sag.offsetTop, en: izgara.offsetWidth, boy: izgara.offsetHeight }), fps: 2, kenar: 0,
    ciz(p) {
      if (!d) return;
      const o = izgara.getBoundingClientRect(), sayi = document.createRange();
      const gorunen = gunler.filter((g) => g.b.offsetWidth), yer = Math.min(...gorunen.map((g) => { sayi.selectNodeContents(g.b); return sayi.getBoundingClientRect().x - g.b.getBoundingClientRect().x; })) / PX;   // free room left of the widest number
      for (const g of gorunen) {
        const q = g.b.getBoundingClientRect(), x = Math.round((q.x - o.x) / PX), y = Math.round((q.y - o.y) / PX), w = q.width / PX, h = q.height / PX, r = Math.max(2.5, Math.min(h * 0.36, w * 0.24, 6.5, (yer - 4) / 2)), secili = g.g === sec;
        ayCiz(p, x + r + 2, y + h / 2, r, g.e, k.acik() ? GUNDUZ : PAL.ay, secili ? 1 : g.g < d.today ? 0.45 : 0.86, false);
        g.tur.forEach((t, i) => p.kare(x + w - 4 - i * 4, y + h - 4, 3, 3, rampa(TUR[t]?.[1] ?? 268, 80), 0.68));
      }
    },
  });
  const k = piksel(kok, {
    yer: () => ({ x: 0, y: 0, en: sol.offsetWidth, boy: baslik.offsetTop + sol.offsetTop - 6 }), fps: 12,
    hareketli: () => Math.abs(hedefE - E) > 0.002,
    dur() { E = hedefE; },
    adim(dt) { E = yakla(E, hedefE, 4, dt); },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, G = k.acik() ? PAL.aksam : PAL.gece, r = Math.min(W * 0.33, H * 0.36), mx = W / 2, my = H * 0.42, su = Math.round(H * 0.9), dolu = 0.5 - 0.5 * Math.cos(E * TAU);
      k.arka("gece", (a) => gokyuzu(a, H, 0, { r: G, alttan: 0.3 }));
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const u = Math.hypot(x - mx, y - my) - r; if (u > 0 && u < r * 0.9 && bay(x, y) < (1 - u / (r * 0.9)) ** 1.5 * 0.85 * dolu) p.t(x, y, G, 0.42 + 0.3 * (1 - u / r)); }
      ayCiz(p, mx, my, r, E, PAL.ay, 1, true);
      for (let i = 0; i < 14; i++) { const x = karma(i, 41) * W, y = karma(i, 42) * H * 0.7; if (Math.hypot(x - mx, y - my) > r + 3 && Math.sin(t * (1 + karma(i, 43)) + i) > -0.2) p.t(x, y, G, 0.95); }
      for (let x = 0; x < W; x++) { const a = su - dokular(x * 0.05 + 2, 4) * H * 0.2, b = H - 3 - gurultu(x * 0.13, 7) * H * 0.09; for (let y = Math.floor(a); y < H; y++) p.t(x, y, PAL.tas, y > b ? 0.05 + (y - b < 1 ? 0.12 : 0) : 0.12 + (y - a < 1.2 ? 0.14 + dolu * 0.2 : 0)); }
      const kx = Math.round(W * 0.7), ky = Math.round(su - H * 0.08); for (const [x, w, h, s] of [[-7, 5, 13, 5], [-2, 7, 8, 0], [5, 5, 17, 6]]) { p.kare(kx + x, ky - h, w, h + 12, PAL.tas, (i) => 0.06 + (i === 0 ? 0.12 : 0)); for (let j = 0; j < s; j++) { const g = w / 2 * (1 - j / s); for (let i = -g; i <= g; i++) p.t(kx + x + w / 2 + i, ky - h - j, PAL.tas, 0.08 + (i < 0 ? 0.08 : 0)); } } p.kare(kx + 1, ky - 4, 2, 2, PAL.ates, 0.72); p.kare(kx + 7, ky - 11, 1, 2, PAL.ates, 0.72);
    },
  });
  const ver = k.durum((yeni) => { const yeniGun = d && d.today !== yeni.today; d = yeni; B = gunParca(d.today); if (!sec || yeniGun) { sec = d.today; kay = 0; } kurAy(); });
  return { kok, ver };
}
