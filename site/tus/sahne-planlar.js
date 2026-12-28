// Plans: toggles, each opening on the plan's parts in their order. There is no counter and no share done here on purpose: it
// shows where the road goes, not how far anyone is.
import { bos, dugme, el, etiket, simge } from "./sahne-kit.js";

export function sahne() {
  let acik = null;
  const liste = el("div", "planlar"), kok = el("div", "sahne", liste);
  function ver(d) {
    if (acik === null || (acik && !d.plans.some((p) => p.id === acik))) acik = d.plans[0]?.id || "";
    liste.replaceChildren(...d.plans.flatMap((p) => {
      const on = p.id === acik, b = dugme(`ac${on ? " acik" : ""}`, simge("ok"));
      b.append(el("span", "isad tek", p.name), ...(p.area ? [etiket(p.area)] : []));
      b.setAttribute("aria-expanded", String(on));
      b.addEventListener("click", () => { acik = on ? "" : p.id; ver(d); });
      return on ? [b, el("ol", "duraklar", ...p.stops.map((s) => el("li", "", s)))] : [b];
    }));
    if (!d.plans.length) liste.append(bos("harita", "Yazılı plan yok"));
  }
  return { kok, ver };
}
