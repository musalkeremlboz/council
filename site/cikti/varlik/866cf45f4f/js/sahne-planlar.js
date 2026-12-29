// Plans: the open one on the cover and its parts under it as stops of a road; the others are a touch away. There is no counter and
// no share done here on purpose: it shows where the road goes, not how far anyone is.
import { cizim, dugme, el, on, secenek } from "./sahne-kit.js";

export function sahne() {
  let acik = null, okunan = -1;
  const ad = el("div", "eserad"), alt = el("div", "alt"), secim = el("div", "secimler plansec"), yol = el("ol", "duraklar"), kok = el("div", "sahne planli", on("mavi", cizim("planlar"), ad, alt), secim, yol);
  function ver(d) {
    const p = d.plans.find((x) => x.id === acik) || d.plans[0];
    acik = p?.id || null;
    kok.classList.toggle("bosken", !p); ad.textContent = p?.name || "Yazılı plan yok"; alt.textContent = p?.area || "";
    secim.hidden = d.plans.length < 2;
    secim.replaceChildren(...d.plans.map((x) => { const b = secenek(x.name, x.id === acik, () => { acik = x.id; okunan = -1; ver(d); yol.scrollTop = 0; }); b.classList.add("tek"); return b; }));
    yol.replaceChildren(...(p ? p.stops.map((s, i) => {   // a stop that has words opens with them
      const yazi = p.texts?.[i];
      if (!yazi) return el("li", "", s);
      const b = dugme("durakad", s), li = el("li", okunan === i ? "acik" : "", b);
      b.setAttribute("aria-expanded", String(okunan === i));
      b.addEventListener("click", () => { okunan = okunan === i ? -1 : i; ver(d); });
      if (okunan === i) li.append(el("div", "durakyazi", ...yazi.split("\n").map((x) => el("p", "", x))));
      return li;
    }) : []));
  }
  return { kok, ver };
}
