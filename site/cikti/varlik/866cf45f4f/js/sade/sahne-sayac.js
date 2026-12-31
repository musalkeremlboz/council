// The timer: it runs for a habit and ticks it when the time is over. A large clock inside a ring that closes with the time; for
// meditation the ring breathes.
import { dugme, el, saatDk, secenek, svg, yay } from "./sahne-kit.js";

export function sahne({ bas }) {
  let d = null, alindi = 0, saat = 0, sec = "", dakika = 10, bitiyor = false;
  const n = el("b"), alt = el("span", "tek"), yayi = svg("path", { class: "dolan" }), nefes = svg("circle", { class: "nefes", r: 42 }), halka = svg("svg", { viewBox: "-60 -60 120 120", class: "cember", "aria-hidden": "true" }, nefes, svg("circle", { class: "yol", r: 52 }), yayi);
  const neler = el("div", "secimler boy"), sure = el("div", "secimler boy"), basla = dugme("mavi", "Başla"), birak = dugme("duz", "Bırak"), bitti = dugme("mavi", "Bitti"), bugun = el("span", "soluk");
  const kok = el("div", "sahne sayacli", el("div", "cemberli", el("div", "kadran", halka, el("p", "", n, alt))), neler, sure, el("div", "tuslar", basla, birak, bitti)), yan = el("div", "", bugun);
  const kalan = () => Math.max(0, d.running.left - (performance.now() - alindi) / 1000 * (d.speed || 1));
  basla.addEventListener("click", () => bas(basla, "start", { habit: sec, minutes: dakika }));
  birak.addEventListener("click", () => bas(birak, "stop"));
  bitti.addEventListener("click", () => bas(bitti, "finish"));
  function ciz() {
    const r = d.running, h = d.habits.find((x) => x.id === sec);
    kok.classList.toggle("suruyor", Boolean(r)); kok.classList.toggle("nefesli", Boolean(r) && Boolean(d.habits.find((x) => x.id === r.id)?.breath));
    if (r) {
      const k = kalan(), p = 1 - k / (r.minutes * 60);
      n.textContent = saatDk(Math.ceil(k)); alt.textContent = r.name; yayi.setAttribute("d", p > 0.002 ? yay(52, 0, Math.min(p, 0.9999)) : "");
      if (k <= 0 && !bitiyor) { bitiyor = true; bas(bitti, "finish").then(() => { bitiyor = false; }); }
    } else { n.textContent = saatDk(dakika * 60); alt.textContent = h?.done ? `${h.name} bugün tamam` : h?.name || ""; yayi.setAttribute("d", h?.done ? yay(52, 0, 0.9999) : ""); }
  }
  return {
    kok, yan,
    ver(yeni) {
      d = yeni; alindi = performance.now();
      if (!d.habits.some((x) => x.id === sec)) sec = (d.habits.find((x) => !x.done) || d.habits[0])?.id || "";
      const r = d.running;
      neler.hidden = sure.hidden = basla.hidden = Boolean(r); birak.hidden = bitti.hidden = !r;
      bugun.textContent = d.today ? `Bugün ${d.today} dk` : "";
      neler.replaceChildren(...d.habits.map((x) => secenek(x.name, x.id === sec, () => { sec = x.id; this.ver(d); })));
      sure.replaceChildren(...d.minutes.map((m) => secenek(`${m} dk`, m === dakika, () => { dakika = m; this.ver(d); })));
      ciz(); clearInterval(saat);
      if (r) saat = setInterval(() => { if (!document.hidden || kalan() <= 0) ciz(); }, 250);
    },
  };
}
