// The calendar: every day is that night's moon, as it will really stand. The chosen day's moon is the big one; what falls on a
// day is written beside it.
import { AYLAR, GUNLER, RAMPA, TAU, dokular, dugme, el, gunParca, kapat, kutu, sinirla, tuval, yakla } from "./sahne-kit.js";

const TUR = { task: ["iş", 268], pay: ["ödeme", 4], workout: ["antrenman", 146], birthday: ["doğum günü", 336], show: ["yeni bölüm", 200] };
const GUN = 86400000;
/** The moon's age as a share of its month: 0 new, 0.5 full (mean month from the new moon of 6 January 2000, 18:14 UTC). */
export const evre = (utc) => { const x = (utc + GUN / 2 - Date.UTC(2000, 0, 6, 18, 14)) / GUN / 29.530588853; return x - Math.floor(x); };
export const evreAdi = (e) => ["yeni ay", "hilal", "ilk dördün", "şişkin ay", "dolunay", "şişkin ay", "son dördün", "hilal"][Math.floor(((e + 1 / 16) % 1) * 8)];

export function sahne({ bas }) {
  const kok = el("div", "sahne takvimli"), baslik = el("div", "ink iri tek"), alt = el("div", "soz kucukyazi tek"), olaylar = el("div"), ay = el("div", "ink iri tek"), once = dugme("cip", "‹", "önceki ay"), sonra = dugme("cip", "›", "sonraki ay"), izgara = el("div", "ayizgara");
  const sol = el("div", "aysol", baslik, alt, olaylar);
  for (const e of [baslik, alt, olaylar, once, sonra]) e.dataset.delik = 0;
  // the day that was touched again: something new for it, and whether it is free of work
  const yeni = kutu("yeni iş"), ekle = dugme("dar", "ekle"), izin = dugme("dar", "İzinliyim"), satir = el("div", "dizi gunsatir", yeni, ekle, izin);
  let acik = false;
  satir.hidden = true; yeni.maxLength = 80;
  for (const e of [yeni, ekle, izin]) e.dataset.delik = 0;
  const eklet = async () => { const name = yeni.value.trim(); if (name && await bas(ekle, "add", { name, date: sec })) yeni.value = ""; else yeni.focus(); };
  ekle.addEventListener("click", eklet);
  yeni.addEventListener("keydown", (e) => { if (e.key === "Enter" && !ekle.disabled) eklet(); });
  izin.addEventListener("click", () => bas(izin, "off", { date: sec, on: !d.off.includes(sec) }));
  kok.append(sol, el("div", "aysag", el("div", "aybas", once, ay, sonra), izgara, satir));
  let d = null, kay = 0, sec = "", E = 0, hedefE = 0, B = [2026, 0, 1], gunler = [], yer = 0;
  const iso = (u) => new Date(u).toISOString().slice(0, 10), utc = (s) => Date.UTC(...gunParca(s));
  once.addEventListener("click", () => { kay--; kurAy(); });
  sonra.addEventListener("click", () => { kay++; kurAy(); });

  function secil(g) {
    sec = g;
    const u = utc(g), e = evre(u), [, a, gun] = gunParca(g), fark = Math.round((u - utc(d.today)) / GUN);
    hedefE = e;
    baslik.textContent = `${gun} ${AYLAR[a]} ${GUNLER[(new Date(u).getUTCDay() + 6) % 7]}`;
    alt.textContent = `${fark === 0 ? "bugün" : fark === 1 ? "yarın" : fark > 0 ? `${fark} gün sonra` : `${-fark} gün önce`} · ${evreAdi(e)}`;
    const o = d.events.filter((x) => x.date === g);
    olaylar.replaceChildren(...o.slice(0, 4).map((x) => { const i = el("i", "", "@"), s = el("div", "olay", i, el("span", "tek", x.name)); i.style.color = `hsl(${TUR[x.kind]?.[1] ?? 268} 65% 58%)`; s.title = TUR[x.kind]?.[0] || ""; return s; }));
    if (o.length > 4) olaylar.append(el("div", "soz kucukyazi", `ve ${o.length - 4} tane daha`));
    const izinli = Boolean(d.off?.includes(g));
    if (izinli) olaylar.append(el("div", "soz kucukyazi", "İzinli"));
    satir.hidden = !acik || !d.off; kok.classList.toggle("gunacik", !satir.hidden);
   
    izin.classList.toggle("secili", izinli); izin.setAttribute("aria-pressed", String(izinli));
    const no = gunler.findIndex((x) => x.g === g), bos_ = gunler.length ? (new Date(utc(gunler[0].g)).getUTCDay() + 6) % 7 : 0;
    gunler.forEach((x, i) => x.b.classList.toggle("buhafta", Math.floor((i + bos_) / 7) === Math.floor((no + bos_) / 7)));   // a narrow box keeps only this week while the day is open
    for (const b of gunler) { b.b.classList.toggle("secili", b.g === g); b.b.setAttribute("aria-pressed", String(b.g === g)); }
    k?.yenile();
  }
  function kurAy() {
    kay = sinirla(kay, 0, 3);
    const ilk = Date.UTC(B[0], B[1] + kay, 1), t = new Date(ilk), bos = (t.getUTCDay() + 6) % 7, son = new Date(Date.UTC(B[0], B[1] + kay + 1, 0)).getUTCDate();
    ay.textContent = `${AYLAR[t.getUTCMonth()]} ${t.getUTCFullYear()}`;
    kapat(once, kay <= 0); kapat(sonra, kay >= 3);
    gunler = Array.from({ length: son }, (_, i) => {
      const g = iso(ilk + i * GUN), o = d.events.filter((x) => x.date === g), b = dugme(`${g === d.today ? "bugun" : ""}${o.length ? " var" : ""}`, String(i + 1), `${i + 1} ${AYLAR[t.getUTCMonth()]}${o.length ? `: ${o.map((x) => x.name).join(", ")}` : ""}`);
      if (!i) b.style.gridColumn = bos + 1;
      b.classList.toggle("izin", Boolean(d.off?.includes(g)));
      b.addEventListener("click", () => { acik = g === sec ? !acik : true; secil(g); });
      return { g, b, e: evre(ilk + i * GUN), tur: [...new Set(o.map((x) => x.kind))].slice(0, 3) };
    });
    izgara.replaceChildren(...GUNLER.map((g) => el("span", "", g[0])), ...gunler.map((x) => x.b));
    secil(gunler.some((x) => x.g === sec) ? sec : kay ? gunler[0].g : d.today);
  }
  /** One moon: which side is lit follows from its age; the dark side stays just visible. */
  function ayCiz(x, y, r, e, v, ayrinti) {
    const a = e * TAU, lx = Math.sin(a), lz = -Math.cos(a);
    for (let j = Math.floor((y - r) / k.hh); j <= (y + r) / k.hh; j++) for (let i = Math.floor((x - r) / k.hw); i <= (x + r) / k.hw; i++) {
      const nx = ((i + 0.5) * k.hw - x) / r, ny = ((j + 0.5) * k.hh - y) / r, q = nx * nx + ny * ny;
      if (q > 1) continue;
      const nz = Math.sqrt(1 - q), l = nx * lx + nz * lz;
      if (!ayrinti) { k.nokta(i, j, l > 0.04 ? (l > 0.5 ? "#" : "=") : "·", k.renk(48, l > 0.04 ? v : v * 0.26, l > 0.04 ? 55 : 15)); continue; }
      const n = dokular(nx * 1.7 + 9, ny * 1.7 + 4, nz * 1.7), m = dokular(nx * 5 + 2, ny * 5, nz * 5 + 7), w = l > 0 ? sinirla(0.18 + Math.pow(l, 0.6) * (0.35 + n * 0.75) + (m - 0.5) * 0.5) : 0.09 + n * 0.08;
      k.nokta(i, j, RAMPA[sinirla(Math.round(w * 9), 1, 9)], k.renk(l > 0 ? 46 : 230, w * v, l > 0 ? 42 : 20));
    }
  }
  const k = tuval(kok, {
    hucre: () => (kok.offsetWidth < 520 ? 5.6 : 6.4), fps: 12,
    hareketli: () => Math.abs(hedefE - E) > 0.002,
    dur() { E = hedefE; },
    olc() {   // the free room left of the widest day number
      const sayi = document.createRange();
      yer = Math.min(...gunler.map((g) => { sayi.selectNodeContents(g.b); return sayi.getBoundingClientRect().x - g.b.getBoundingClientRect().x; }));
    },
    adim(dt) { E = yakla(E, hedefE, 4, dt); },
    ciz() {
      if (!d) return;
      const o = kok.getBoundingClientRect(), dar = k.en < 520;
      if (!dar) { const w = sol.offsetWidth, y1 = baslik.offsetTop, r = Math.min(w * 0.42, y1 * 0.47); ayCiz(w / 2, y1 * 0.5, r, E, 1, true); for (let i = 0; i < 40; i++) { const x = (i * 97.3) % w, y = (i * 53.7) % y1; if (Math.hypot(x - w / 2, y - y1 / 2) > r + 8) k.koy(i % 3 ? "·" : "+", x, y, k.renk(230, 0.3, 20)); } }
      for (const g of gunler) {
        const q = g.b.getBoundingClientRect(), x = q.x - o.x, y = q.y - o.y, sol_ = dar ? 1 : 6, r = Math.max(5, Math.min(q.height * 0.4, q.width * 0.27, 13, (yer - sol_ - k.hw * 1.5) / 2)), secili = g.g === sec;
        ayCiz(x + r + sol_, y + q.height / 2, r, g.e, secili ? 1 : g.g < d.today ? 0.4 : 0.78, false);
        g.tur.forEach((t, i) => k.koy("@", x + q.width - 6 - i * k.hw * 1.6, y + q.height - k.hh * 0.6, k.renk(TUR[t]?.[1] ?? 268, 0.75 + 0.25 * Math.sin(k.saat * 2.2 + i), 85)));
      }
    },
  });
  const ver = k.durum((yeni) => { const yeniGun = d && d.today !== yeni.today; d = yeni; B = gunParca(d.today); if (!sec || yeniGun) { sec = d.today; kay = 0; } kurAy(); });
  return { kok, ver };
}
