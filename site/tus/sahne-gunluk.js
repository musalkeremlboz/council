// One sentence a day, written into the journal; under it a day that has gone by.
import { buyuk, cizim, dugme, el, gunAy, on } from "./sahne-kit.js";

export function sahne({ bas, soyle }) {
  let son = null;
  const n = buyuk(), kutu = el("textarea", "cumle"), yaz = dugme("dg", "Kaydet"), eski = el("div", "eskiler");
  kutu.placeholder = "Tek cümle yeter"; kutu.setAttribute("aria-label", "Bugünün cümlesi"); kutu.maxLength = 400; kutu.rows = 2;
  const kaydet = async () => { const y = kutu.value.trim(); if (!y) return soyle("Kutuya bir cümle yaz.", true); await bas(yaz, "write", { text: y }); };
  yaz.addEventListener("click", kaydet);
  kutu.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); kaydet(); } });
  kutu.addEventListener("input", () => { yaz.textContent = son && kutu.value.trim() !== son ? "Değiştir" : "Kaydet"; });
  const kok = on("gece", cizim("gunluk"), el("div", "ortasi", el("div", "sol", n.kok)), el("div", "yazma", kutu, yaz), eski);
  kok.classList.add("sahne", "tam", "gunluklu"); n.kok.classList.add("soz");
  return {
    kok,
    ver(d) {
      n.yaz(d.today ? "Bugün yazıldı" : "Bugünden ne kaldı?");
      if (son !== d.today) { son = d.today; kutu.value = d.today; }
      eski.replaceChildren(...d.old.map((x) => el("div", "eski", el("span", "soluk", x.label || gunAy(x.date)), el("p", "", x.text))));
    },
  };
}
