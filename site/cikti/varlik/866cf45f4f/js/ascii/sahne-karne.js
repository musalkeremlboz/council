// The week beside the one before it: a chart of paired columns, and a row for each thing with both as bars. It gives no grade.
import { cubukYazi, el, gunAy, sahnecik, sinirla } from "./sahne-kit.js";

const BOY = 6;

export function sahne() {
  const kok = el("div", "sahne karneli"), fig = el("div", "fig karnefig"), n = el("div", "sayi ink"), alt = el("div", "soz kucukyazi"), liste = el("div", "sirali");
  kok.style.setProperty("--ton", 164);
  kok.append(el("div", "ust", fig, el("div", "ustyazi", n, alt)), liste);
  let d = null, once = "";
  const k = sahnecik(kok, fig, [22, BOY + 1], (k, x, y, an) => {
    if (!d) return;
    d.rows.slice(0, 7).forEach((r, i) => {   // this week solid, the one before dotted
      const enc = Math.max(r.now, r.before, 1e-9);
      [[r.now, "#", k.renk(164, 1, 70)], [r.before, ":", k.renk(268, 0.55, 30)]].forEach(([v, c, renk], s) => {
        const boy = Math.round(sinirla(v / enc) * BOY * sinirla(an / 1.1 - i * 0.06));
        for (let j = 0; j < boy; j++) k.koy(c, x + (i * 3 + s + 0.5) * k.hw, y + (BOY - j - 0.5) * k.hh, renk);
      });
    });
    k.satir("-".repeat(21), x, y + BOY * k.hh, k.renk(164, 0.6, 30));
  }, { sure: 1.6 });
  function ver(d_) {
    d = d_;
    n.textContent = `${gunAy(d.from)} – ${gunAy(d.to)}`; alt.textContent = "Altta geçen hafta";
    liste.replaceChildren(...d.rows.map((x) => {
      const enc = Math.max(x.now, x.before, 1e-9), cubuk = (v, c, s) => { const e = el("i", s, cubukYazi(v / enc, 14, c)); e.setAttribute("aria-hidden", "true"); return e; };
      return el("div", "karnesat", el("span", "ad ink", x.name), cubuk(x.now, "#", "bu"), el("b", "ink", x.text), cubuk(x.before, ":", "gecen"), el("span", "soz", x.old));
    }));
    const yeni = `${d.from} ${d.rows.map((r) => r.now)}`;
    if (once !== yeni) { once = yeni; k.oyna(); }
  }
  return { kok, ver: k.durum(ver) };
}
