// One sentence a day, written into the journal: a notebook the pen writes in as the words are typed. Under it days gone by.
import { dugme, el, gunAy, sahnecik } from "./sahne-kit.js";

export function sahne({ bas, soyle }) {
  const kok = el("div", "sahne gunluklu"), fig = el("div", "fig gunlukfig"), n = el("div", "sayi ink"), kutu = el("textarea", "cumle"), yaz = dugme("dar", "Kaydet"), eski = el("div", "eskiler");
  kutu.placeholder = "Tek cümle yeter"; kutu.setAttribute("aria-label", "Bugünün cümlesi"); kutu.maxLength = 400; kutu.rows = 2;
  kok.style.setProperty("--ton", 232);
  kok.append(el("div", "ust", fig, el("div", "ustyazi", n)), el("div", "dizi yazma", kutu, yaz), eski);
  let d = null, son = null;
  const k = sahnecik(kok, fig, [23, 8], (k, x, y, an) => {
    if (!d) return;
    k.resim([" .------------------. ", " o                  | ", " o                  | ", " o                  | ", " o                  | ", " o                  | ", " o                  | ", " '------------------' "], x, y, k.renk(232, 0.75, 40));
    const uzun = kutu.value.length, ciz_ = Math.min(39, d.today && an < 2 ? Math.floor(an * 38) : uzun);
    let ux = 0, uy = 0;
    for (let i = 0; i < ciz_; i++) {
      ux = i % 13; uy = Math.floor(i / 13);
      if (i % 5 !== 4) k.koy("~", x + (3 + ux + 0.5) * k.hw, y + (uy + 4.5) * k.hh, k.renk(268, 0.9, 55));
    }
    const px = ciz_ ? ux + 1 : 0, sal = an < 2 && d.today ? Math.sin(an * 30) * 2 : 0, pX = x + (3 + px + 0.5) * k.hw + sal, pY = y + (uy + 4.5) * k.hh;
    for (let i = 0; i < 4; i++) k.koy(i === 0 ? "," : i === 3 ? "@" : "/", pX + i * k.hw, pY - i * k.hh, k.renk(i === 0 ? 268 : 44, 1, 80));
  }, { sure: 2.2 });
  const degisti = () => { yaz.textContent = son && kutu.value.trim() !== son ? "Değiştir" : "Kaydet"; };
  const kaydet = async () => { const y = kutu.value.trim(); if (!y) return soyle("Kutuya bir cümle yaz.", true); await k.vur(() => bas(yaz, "write", { text: y }), { h: 232, bekle: 200, oldu: () => { k.oyna(); k.sars(4); } }); };
  yaz.addEventListener("click", kaydet);
  kutu.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); kaydet(); } });
  kutu.addEventListener("input", () => { degisti(); k.calis(); });
  function ver(d_) {
    d = d_;
    n.textContent = d.today ? "Bugün yazıldı" : "Bugünden ne kaldı?";
    if (son !== d.today) { son = d.today; kutu.value = d.today; degisti(); }
    eski.replaceChildren(...d.old.map((x) => el("div", "eski", el("div", "soz kucukyazi", x.label || gunAy(x.date)), el("p", "ink", x.text))));
  }
  return { kok, ver: k.durum(ver) };
}
