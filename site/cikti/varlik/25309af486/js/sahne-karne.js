// The week beside the one before it: two bars for each thing, filled by the other panels. It gives no grade.
import { buyuk, cizim, el, gunAy, on, sinirla } from "./sahne-kit.js";

export function sahne() {
  const n = buyuk(), alt = el("div", "alt"), liste = el("div", "satirlar"), kok = el("div", "sahne karneli", on("sari", cizim("karne"), n.kok, alt), liste);
  n.kok.classList.add("soz");
  return {
    kok,
    ver(d) {
      n.yaz(`${gunAy(d.from)} – ${gunAy(d.to)}`); alt.textContent = "Altta geçen hafta";
      liste.replaceChildren(...d.rows.map((x, i) => {
        const enc = Math.max(x.now, x.before, 1e-9), b = (v, s) => { const c = el("i", s); c.style.setProperty("--d", `${(sinirla(v / enc) * 100).toFixed(1)}%`); return c; };
        return el("div", `satir karnesat e${1 + (i * 3) % 8}`, el("span", "ad tek", x.name), el("span", "ciftbar", b(x.now, "bu"), b(x.before, "gecen")), el("span", "karnesayi", el("b", "", x.text), el("span", "soluk", x.old)));
      }));
    },
  };
}
