// What the page around a panel (tus.js) takes from its look: this is the one of the looks that share the scenes beside it.
import { EK, cizim, dugme, el, sekmeler, simge } from "./sahne-kit.js";
export { cizim, dugme, el, sekmeler, simge };

/** A look's own ways of drawing the shared parts (its ek.js). */
export const ekle = (m) => { Object.assign(EK, m.EK); m.kur?.(); };

/** A panel that has nothing to show yet, and why. */
export const uyari = (resim, yazi, alt, ...ek) => el("div", "bos uyari", cizim(resim), el("b", "", yazi), alt && el("span", "", alt), ...ek);

let dokunulan = null;   // where the last press or the cursor was
for (const ne of ["click", "focusin"]) addEventListener(ne, (e) => { const r = e.target.getBoundingClientRect?.(); if (r?.height && r.height < 200) dokunulan = r.bottom; }, true);
const UZUN = 700;   // a frame this tall is not seen whole: its foot may be far below what was pressed

/** The line about what was done goes as low in the panel as it covers nothing that can be pressed; in a tall one, beside what was pressed. */
export function yerles(haber) {
  haber.classList.remove("yerde");
  const { offsetWidth: en, offsetHeight: boy } = haber, sol = (innerWidth - en) / 2 - 3, dolu = [...document.querySelectorAll("header button, main button:not(.kapak), main input, main select")].filter((e) => e.offsetHeight).map((e) => e.getBoundingClientRect());
  const bos = (alt) => !dolu.some((r) => r.left < sol + en + 6 && r.right > sol && r.top < innerHeight - alt + 3 && r.bottom > innerHeight - alt - boy - 3);
  if (innerHeight > UZUN && dokunulan !== null) {
    for (let y = innerHeight - dokunulan - boy - 10; y > 8; y -= 4) if (bos(y)) { haber.style.bottom = `${y}px`; return; }
  }
  let alt = 8;
  while (alt < innerHeight - boy - 34 && !bos(alt)) alt += 4;
  const yok = alt >= innerHeight - boy - 34;
  haber.style.bottom = yok ? "" : `${alt}px`; haber.classList.toggle("yerde", yok);   // no such place: it gets a row of its own under the panel
}
