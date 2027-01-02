// What the page around a panel (tus.js) takes from its look: this is the one of the looks that share the scenes beside it.
import { EK, cizim, dugme, el, sekmeler, simge } from "./sahne-kit.js";
export { cizim, dugme, el, sekmeler, simge };

/** A look's own ways of drawing the shared parts (its ek.js). */
export const ekle = (m) => { Object.assign(EK, m.EK); m.kur?.(); };

/** A panel that has nothing to show yet, and why. */
export const uyari = (resim, yazi, alt, ...ek) => el("div", "bos uyari", cizim(resim), el("b", "", yazi), alt && el("span", "", alt), ...ek);

/** The line about what was done goes as low in the panel as it covers nothing that can be pressed. */
export function yerles(haber) {
  haber.classList.remove("yerde");
  const { offsetWidth: en, offsetHeight: boy } = haber, sol = (innerWidth - en) / 2 - 3, dolu = [...document.querySelectorAll("header button, main button:not(.kapak), main input, main select")].filter((e) => e.offsetHeight).map((e) => e.getBoundingClientRect());
  let alt = 8;
  while (alt < innerHeight - boy - 34 && dolu.some((r) => r.left < sol + en + 6 && r.right > sol && r.top < innerHeight - alt + 3 && r.bottom > innerHeight - alt - boy - 3)) alt += 4;
  const yok = alt >= innerHeight - boy - 34;
  haber.style.bottom = yok ? "" : `${alt}px`; haber.classList.toggle("yerde", yok);   // no such place: it gets a row of its own under the panel
}
