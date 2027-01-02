// Debts: a chain whose links break as they are paid, what is left in all, and how much of each is behind. Paid ones stay in the
// list as long as the others do.
import { cubukYazi, el, gunYazi, say, sahnecik, sinirla } from "./sahne-kit.js";

const HALKA = 6, SAGLAM = [".---.", "|   |", "'---'"], KIRIK = [".- -.", "  x  ", "'- -'"];

export function sahne() {
  const kok = el("div", "sahne borclu"), fig = el("div", "fig borcfig"), n = el("div", "sayi ink"), alt = el("div", "soz kucukyazi"), liste = el("div", "sirali");
  kok.style.setProperty("--ton", 140);
  kok.append(fig, el("div", "baslikyazi", n, alt), liste);
  let d = null, once = -1;
  const odenen = () => { const ilk = d.debts.reduce((t, b) => t + b.first, 0); return ilk ? sinirla(1 - d.debts.reduce((t, b) => t + b.left, 0) / ilk) : 1; };
  const k = sahnecik(kok, fig, [HALKA * 6 - 1, 5], (k, x, y, an) => {
    if (!d) return;
    const kirik = Math.floor(odenen() * HALKA + 0.001);
    for (let i = 0; i < HALKA; i++) {   // the broken ones are on the left, and hang a little low
      const koptu = i < kirik, t = sinirla(an / 0.5 - i * 0.35), bekle = koptu && t >= 1, sek = bekle ? k.hh * (i % 2 ? 1.6 : 0.7) : 0, titrek = koptu && t > 0 && t < 1 ? Math.sin(an * 60) * 2 : 0;
      k.resim(bekle ? KIRIK : SAGLAM, x + i * 6 * k.hw + titrek, y + k.hh * 0.4 + sek, k.renk(bekle ? 140 : 24, bekle ? 0.95 : 0.75, bekle ? 70 : 30));
      if (i && !koptu) k.satir("=", x + (i * 6 - 1) * k.hw, y + k.hh * 1.4, k.renk(24, 0.75, 30));
      if (bekle) k.satir("'", x + (i * 6 + 2) * k.hw, y + sek + k.hh * (3.6 + (i % 2) * 0.4), k.renk(44, 0.8, 80));
    }
  }, { sure: 2.6, fps: 20 });
  function ver(d_) {
    d = d_;
    const kay = liste.scrollTop;
    n.textContent = `${say(d.total)} TL kaldı`; alt.textContent = d.gone > 0 ? `Bir ayda ${say(d.gone)} TL azaldı` : "";
    liste.replaceChildren(...d.debts.map((b) => {
      const pay = b.first ? 1 - b.left / b.first : 1, cubuk = el("i", "", cubukYazi(pay, 16));
      cubuk.setAttribute("aria-hidden", "true");
      return el("div", `borcsat${b.left ? "" : " bitti"}`, el("div", "ust_", el("span", "ink tek", `${b.left ? "" : "[x] "}${b.name}`), el("b", "ink", b.left ? say(b.left) : "Bitti")), el("div", "alt_", cubuk, el("span", "soz", `yüzde ${Math.floor(pay * 100)}`)),
        b.left > 0 && b.next !== null && el("div", "soz kucukyazi", `${say(b.next)} TL${b.days === null ? "" : `, ${gunYazi(b.days).toLocaleLowerCase("tr")}`}`));
    }));
    liste.scrollTop = kay;
    if (once !== d.total) { once = d.total; k.oyna(); }
  }
  return { kok, ver: k.durum(ver) };
}
