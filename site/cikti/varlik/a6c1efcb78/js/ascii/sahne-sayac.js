// The timer: an hourglass whose sand runs down with the time. For meditation it breathes, in and out.
import { TAU, bloklar, dugme, el, saatDk, sahnecik, secenek, sinirla } from "./sahne-kit.js";

const IC = [11, 9, 7, 5, 3];   // the glass, row by row from its rim to its neck
const KUM = IC.reduce((t, n) => t + n, 0);

export function sahne({ bas }) {
  const kok = el("div", "sahne sayacli"), fig = el("div", "fig sayacfig"), n = el("pre", "rakamlar ink"), alt = el("div", "soz kucukyazi");
  const neler = el("div", "dizi orta sarar"), sure = el("div", "dizi orta sarar"), basla = dugme("", "Başla"), birak = dugme("", "Bırak"), bitti = dugme("", "Bitti");
  kok.style.setProperty("--ton", 268);
  n.setAttribute("role", "timer");
  kok.append(el("div", "ust", fig, el("div", "ustyazi", n, alt)), neler, sure, el("div", "dizi alt_", basla, birak, bitti));
  let d = null, alindi = 0, saat = 0, sec = "", dakika = 10, bitiyor = false;
  const kalan = () => Math.max(0, d.running.left - (performance.now() - alindi) / 1000 * (d.speed || 1));
  const pay = () => (d?.running ? sinirla(1 - kalan() / (d.running.minutes * 60)) : d?.habits.find((x) => x.id === sec)?.done ? 1 : 0);

  const k = sahnecik(kok, fig, [17, 13], (k, x0, y, an) => {
    if (!d) return;
    const x = x0 + 2 * k.hw, akiyor = Boolean(d.running), p = pay(), S = k.saat, cam = k.renk(268, 0.75, 45), kum = k.renk(40, 0.85, 80);
    const nefes = akiyor && d.habits.find((h) => h.id === d.running.id)?.breath;
    if (akiyor && an > 1) { const i = Math.floor(S * 9); k.koy(".", x + (6.5 + (i % 3 - 1) * 0.4) * k.hw, y + 6.5 * k.hh, kum); }
    if (an < 0.5 && !k.durgun()) {   // turned over
      const c = an < 0.17 ? "/" : an < 0.34 ? "-" : "\\", e = an < 0.17 ? -1 : an < 0.34 ? 0 : 1;
      for (let i = -5; i <= 5; i++) k.koy(c, x + (6.5 + i) * k.hw, y + (6.5 + e * i * 0.8) * k.hh, cam);
      return;
    }
    k.resim(["=============", ...IC.map((m, j) => `${" ".repeat(j)}\\${" ".repeat(m)}/`), "     > <     ", ...[...IC].reverse().map((m, j) => `${" ".repeat(4 - j)}/${" ".repeat(m)}\\`), "============="], x, y, cam);
    let ust = Math.round(KUM * (1 - p)), alt_ = KUM - ust;
    const sira = (m) => Array.from({ length: m }, (_, i) => (i % 2 ? (m + i) >> 1 : (m - 1 - i) >> 1));   // from the middle out
    for (let j = 4; j >= 0 && ust > 0; j--) for (const i of sira(IC[j])) if (ust-- > 0) k.koy(":", x + (j + 1 + i + 0.5) * k.hw, y + (j + 1.5) * k.hh, kum);
    for (let j = 0; j < 5 && alt_ > 0; j++) for (const i of sira(IC[j])) if (alt_-- > 0) k.koy(":", x + (j + 1 + i + 0.5) * k.hw, y + (11.5 - j) * k.hh, kum);
    if (akiyor && p < 1) for (let j = 6; j < 12; j++) if ((j + Math.floor(S * 9)) % 2) k.koy("'", x + 6.5 * k.hw, y + (j + 0.5) * k.hh, kum);
    if (nefes) {   // the breath: eight seconds in and out
      const a = 0.5 - Math.cos(S * TAU / 8) * 0.5, u = 6.6 + a * 1.6;
      for (let j = 3; j <= 9; j++) { k.koy(j === 3 || j === 9 ? "." : "(", x + (6.5 - u) * k.hw, y + (j + 0.5) * k.hh, k.renk(200, 0.35 + a * 0.6, 70)); k.koy(j === 3 || j === 9 ? "." : ")", x + (6.5 + u) * k.hw, y + (j + 0.5) * k.hh, k.renk(200, 0.35 + a * 0.6, 70)); }
    }
  }, { sure: 1.2 });
  // While it runs the sand keeps falling; a resting panel is not drawn at all.
  const tik = () => {
    const r = d.running, s = r ? Math.ceil(kalan()) : dakika * 60, yazi = saatDk(s);
    if (n.getAttribute("aria-label") !== yazi) { n.textContent = bloklar(yazi); n.setAttribute("aria-label", yazi); }
    k.calis();
    if (r && kalan() <= 0 && !bitiyor) { bitiyor = true; bas(bitti, "finish").then(() => { bitiyor = false; }); }
  };
  basla.addEventListener("click", () => k.vur(() => bas(basla, "start", { habit: sec, minutes: dakika }), { h: 268, bekle: 200, oldu: k.oyna }));
  birak.addEventListener("click", () => bas(birak, "stop"));
  bitti.addEventListener("click", () => k.vur(() => bas(bitti, "finish"), { h: 40, bekle: 300, oldu: () => { const r = fig.getBoundingClientRect(), o = kok.getBoundingClientRect(); k.patlat(r.x - o.x + r.width / 2, r.y - o.y + r.height / 2, { kac: 50, guc: 0.6, h: 40, harf: "*+.°" }); k.oyna(); } }));
  function ciz() {
    const r = d.running, h = d.habits.find((x) => x.id === sec);
    kok.classList.toggle("suruyor", Boolean(r));
    alt.textContent = r ? r.name : h?.done ? `${h.name} bugün tamam` : d.today ? `Bugün ${d.today} dakika` : "";
    neler.hidden = sure.hidden = basla.hidden = Boolean(r); birak.hidden = bitti.hidden = !r;
    basla.hidden ||= !d.habits.length;
    neler.replaceChildren(...d.habits.map((x) => secenek(x.name, x.id === sec, () => { sec = x.id; ciz(); k.oyna(); })));
    sure.replaceChildren(...d.minutes.map((m) => secenek(`${m} dk`, m === dakika, () => { dakika = m; ciz(); })));
    tik(); clearInterval(saat);
    if (r) saat = setInterval(() => { if (!document.hidden || kalan() <= 0) tik(); }, 110);
  }
  const ver = k.durum((yeni) => {
    d = yeni; alindi = performance.now();
    if (!d.habits.some((x) => x.id === sec)) sec = (d.habits.find((x) => !x.done) || d.habits[0])?.id || "";
    ciz();
  });
  return { kok, ver };
}
