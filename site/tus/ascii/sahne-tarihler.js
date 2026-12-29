// Dates on their way: comets falling towards us. How near a comet is says how few days are left; the chosen one shows its count.
import { RAMPA, ara, dokular, dugme, el, gunAy, gunYazi, karma, kutu, sinirla, tuval, yakla } from "./sahne-kit.js";

export function sahne({ bas, soyle }) {
  const kok = el("div", "sahne"), ad = el("div", "ink iri tek"), alt = el("div", "soz tek kucukyazi"), secim = el("div", "dizi"), yazi = el("div", "", ad, alt), adimlar = el("div", "ortu");
  kok.style.setProperty("--ton", 186);
  yazi.style.textAlign = "center"; yazi.dataset.delik = 0;
  adimlar.hidden = true; adimlar.dataset.delik = 0;
  kok.append(adimlar, yazi, secim);
  // what has to be ready until the chosen day; it opens when the chosen one is touched again
  let acik = false;
  const yeni = kutu("hazırlık ekle");   // one box for all days: a look in between keeps what was typed
  yeni.maxLength = 80;
  adimlar.addEventListener("click", (e) => e.stopPropagation());
  function hazirlik(t) {
    adimlar.hidden = !acik || !t?.steps;
    if (adimlar.hidden) return adimlar.replaceChildren();
    const ekle = dugme("dar", "ekle"), yazarken = document.activeElement === yeni;
    if (yeni.dataset.gun !== t.id) { yeni.dataset.gun = t.id; yeni.value = ""; }
    const ekleme = async () => { const n = yeni.value.trim(); if (!n) return soyle("Hazırlığın adını yaz.", true); if (await bas(ekle, "plan", { item: t.id, text: n })) yeni.value = ""; };
    ekle.addEventListener("click", ekleme); yeni.onkeydown = (e) => { if (e.key === "Enter" && !ekle.disabled) ekleme(); };
    adimlar.replaceChildren(...t.steps.map((a, i) => {
      const tik = dugme("yalin adim", el("span", "", a.done ? "[x]" : "[ ]"), a.text), sil = dugme("cip dar", "sil", `${a.text}: sil`);
      tik.append(el("span", a.done ? "bitti" : "", a.text));
      tik.setAttribute("aria-pressed", String(a.done));
      tik.addEventListener("click", () => bas(tik, "step", { item: t.id, step: i }));
      sil.addEventListener("click", () => bas(sil, "unplan", { item: t.id, step: i }));
      return el("div", "adimsat", tik, sil);
    }), el("div", "dizi", yeni, ekle));
    if (yazarken) yeni.focus({ preventScroll: true });
  }
  let d = null, sec = 0, sayi = 0, titrek = 0;
  const kuyruk = new Map();
  const uzak = (gun) => sinirla(Math.log(1 + Math.max(0, gun)) / Math.log(400));   // 0 here, 1 more than a year away

  function secil(i) {
    if (!d.dates[i]) return;
    sec = i; titrek = 0.5;
    const t = d.dates[i], c = kuyruk.get(t.id);
    ad.textContent = t.name;
    alt.textContent = [gunAy(t.date), t.area, t.note, t.steps?.length ? `hazırlık ${t.steps.filter((a) => a.done).length}/${t.steps.length}` : ""].filter(Boolean).join(" · ");
    hazirlik(t);
    [...secim.children].forEach((b, j) => { b.classList.toggle("secili", j === i); b.setAttribute("aria-pressed", String(j === i)); });
    if (c?.x) k.dalga(c.x, c.y, { h: c.h, guc: 0.45, basik: 1, omur: 0.7 });
    k.calis();
  }
  const k = tuval(kok, {
    hucre: 7.6,
    dur() { sayi = d?.dates[sec]?.days ?? 0; },
    tikla(x, y) { let en = 1e9, i = -1; d.dates.forEach((t, j) => { const c = kuyruk.get(t.id), u = Math.hypot(c.x - x, c.y - y); if (u < en) { en = u; i = j; } }); if (en < 60) secil(i); },
    adim(dt) {
      const t = d?.dates[sec];
      if (!t) return;
      sayi = yakla(sayi, Math.abs(t.days), 6, dt); titrek = Math.max(0, titrek - dt);
      const alan = yazi.offsetTop - 6;
      if (acik) return;
      d.dates.forEach((t, i) => {
        const c = kuyruk.get(t.id), u = uzak(t.days), a = -0.32 - 0.62 * ((i * 0.41 + 0.13) % 1), L = Math.hypot(k.en, alan) * ara(0.3, 0.93, u);
        c.hx = -6 + Math.cos(a) * L * 0.98; c.hy = alan + 16 + Math.sin(a) * L * 0.82 + Math.sin(k.saat * 0.7 + i) * 2;
        c.x = yakla(c.x ?? k.en + 90, sinirla(c.hx, 34, k.en - 16), 2, dt); c.y = yakla(c.y ?? -40, sinirla(c.hy, 14, alan - 10), 2, dt);
        c.r = yakla(c.r ?? 2, (i === sec ? 12 : 6) * (1.35 - u * 0.5), 5, dt);
      });
    },
    ciz() {
      if (!d) return;
      const S = k.saat, alan = yazi.offsetTop - 4;
      for (let i = 0; i < 46; i++) k.koy(".·+"[i % 3], karma(i, 1) * k.en, karma(i, 2) * alan, k.renk(215, 0.16 + karma(i, 3) * 0.3, 25));
      const R = 62, gx = 2, gy = alan + 26;   // our own corner
      for (let y = Math.floor((gy - R) / k.hh); y * k.hh < alan; y++) for (let x = 0; x <= (gx + R) / k.hw; x++) {
        const nx = ((x + 0.5) * k.hw - gx) / R, ny = ((y + 0.5) * k.hh - gy) / R, q = nx * nx + ny * ny;
        if (q > 1) { if (q < 1.13) k.nokta(x, y, "·", k.renk(200, 0.35)); continue; }
        const nz = Math.sqrt(1 - q), n = dokular(nx * 2 + S * 0.05, ny * 2, nz * 2), v = sinirla(0.12 + (nx * 0.6 - ny * 0.45 + nz * 0.4) * (0.6 + n * 0.7));
        k.nokta(x, y, RAMPA[sinirla(Math.round(v * 9), 1, 8)], k.renk(n > 0.52 ? 140 : 205, 0.15 + v * 0.75, 60));
      }
      [...d.dates.keys()].sort((a, b) => (a === sec) - (b === sec)).forEach((i) => {
        const c = kuyruk.get(d.dates[i].id);
        if (!c?.x) return;
        const secili = i === sec, dx = c.x - gx, dy = c.y - gy, L = Math.hypot(dx, dy), ux = dx / L, uy = dy / L, uzun = (secili ? 170 : 74) * (1.3 - uzak(d.dates[i].days) * 0.5);
        for (let n = 0; n < uzun * 0.95; n++) {
          const u = (karma(n, 4) + S * (0.5 + karma(n, 5) * 0.5)) % 1, yan = (karma(n, 6) - 0.5) * 2 * (c.r * (0.8 + u * 1.5)) * (0.4 + 0.6 * karma(n, 8)) + Math.sin(u * 9 - S * 4 + n) * u * 3;
          k.koy("@%#*+=-:. "[Math.floor(u * 9.99)], c.x + ux * u * uzun - uy * yan, c.y + uy * u * uzun + ux * yan, k.renk(ara(c.h, c.h + 50, u), (1 - u) * (secili ? 1 : 0.62), 70));
        }
        for (let y = -c.r; y <= c.r; y += k.hh) for (let x = -c.r; x <= c.r; x += k.hw) if (x * x + y * y <= c.r * c.r * 1.05) k.koy(x * -ux + y * -uy > c.r * 0.2 ? "@" : "#", c.x + x, c.y + y, k.renk(c.h, secili ? 1 : 0.75, 55));
      });
      const t = d.dates[sec];
      if (acik) return;
      if (t) { const w = k.rakam(titrek ? Math.floor(Math.random() * 10 ** String(Math.abs(t.days)).length) : Math.round(sayi), 5, 5, k.renk(186, 1, 60), { bos: true }); k.yaz(t.days < 0 ? "gün geçti" : "gün", 5 + (w + 1.5) * k.hw, 5 + 4.6 * k.hh, 12, k.renk(186, 0.85, 35)); }
      else k.yaz("yaklaşan tarih yok", k.en / 2, k.boy / 2, 13, k.renk(186, 0.85), "center");
    },
  });
  const ver = k.durum((yeni) => {
    const once = d?.dates[sec]?.id;
    d = yeni;
    d.dates.forEach((t, i) => { if (!kuyruk.has(t.id)) kuyruk.set(t.id, {}); kuyruk.get(t.id).h = [28, 186, 268, 330, 140][i % 5]; });
    secim.replaceChildren(...d.dates.slice(0, 5).map((t, i) => { const b = dugme("cip", t.days < 0 ? "geçti" : gunYazi(t.days), `${t.name}, ${gunYazi(t.days)}`); b.dataset.delik = 1; b.addEventListener("click", () => { acik = i === sec ? !acik : acik; secil(i); k.yenile(); }); return b; }));
    secim.hidden = d.dates.length < 2 && !d.dates[0]?.steps; yazi.hidden = !d.dates.length;
    secil(Math.max(0, d.dates.findIndex((t) => t.id === once)));
  });
  return { kok, ver };
}
