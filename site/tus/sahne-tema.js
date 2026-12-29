// Which look all the frames have: a small picture of each, one touch to change them all (tema.js). It is itself the same in
// every look, so that the way back is always where it was. The last tile turns the row into the choice for the night: a look
// touched then is the one from evening to morning, and touched again it is not any more.
import { TEMALAR, tema } from "./tema.js";

export function sahne({ bas }) {
  const kok = document.createElement("div"), tuslar = new Map(), AY = "M15.500 12.200A6.700 6.700 0 0 1 7.800 4.500a6.700 6.700 0 1 0 7.700 7.700Z";
  let d = {}, gecede = false;
  kok.className = "temalar";
  function kare(ad, is) {
    const b = document.createElement("button"), resim = document.createElement("span"), yazi = document.createElement("span");
    b.type = "button"; resim.className = "temaresim"; yazi.className = "temaad"; yazi.textContent = ad;
    b.append(resim, yazi); b.addEventListener("click", is); kok.append(b);
    return b;
  }
  const ay = () => { const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"), p = document.createElementNS("http://www.w3.org/2000/svg", "path"); s.setAttribute("viewBox", "0 0 20 20"); s.setAttribute("aria-hidden", "true"); p.setAttribute("d", AY); s.append(p); return s; };
  for (const [no, { ad }] of Object.entries(TEMALAR)) {
    const b = kare(ad, () => {
      if (gecede) bas(b, "night", { value: d.night === no ? "" : no });
      else if (no !== (d.day || tema())) bas(b, "set", { value: no });
    });
    b.firstChild.style.backgroundImage = `url("${new URL(`../resim/tema/${no}.webp`, import.meta.url).href}")`;
    b.firstChild.append(ay());
    tuslar.set(no, b);
  }
  const gece = kare("Gece", () => { gecede = !gecede; goster(); });
  gece.className = "gecetus"; gece.firstChild.append(ay());
  function goster() {
    kok.classList.toggle("gecede", gecede);
    gece.setAttribute("aria-pressed", String(gecede));
    gece.lastChild.textContent = gecede || d.night ? `Gece ${(d.from || "20:00").replace(":", ".")}` : "Gece";
    for (const [no, b] of tuslar) { b.setAttribute("aria-pressed", String(no === (gecede ? d.night : d.day || tema()))); b.classList.toggle("gecelik", no === d.night); }
  }
  return { kok, ver(yeni) { d = yeni || {}; goster(); } };
}
