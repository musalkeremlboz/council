// Which look all the frames have: a small picture of each, one touch to change them all (tema.js). It is itself the same in
// every look, so that the way back is always where it was.
import { TEMALAR, tema } from "./tema.js";

export function sahne({ bas }) {
  const kok = document.createElement("div"), tuslar = new Map();
  let d = {};
  kok.className = "temalar";
  for (const [no, { ad }] of Object.entries(TEMALAR)) {
    const b = document.createElement("button"), resim = document.createElement("span"), yazi = document.createElement("span");
    b.type = "button"; resim.className = "temaresim"; yazi.className = "temaad"; yazi.textContent = ad;
    resim.style.backgroundImage = `url("${new URL(`../resim/tema/${no}.webp`, import.meta.url).href}")`;
    b.append(resim, yazi); b.addEventListener("click", () => { if (no !== (d.theme || tema())) bas(b, "set", { value: no }); });
    kok.append(b); tuslar.set(no, b);
  }
  return { kok, ver(yeni) { d = yeni || {}; for (const [no, b] of tuslar) b.setAttribute("aria-pressed", String(no === (d.theme || tema()))); } };
}
