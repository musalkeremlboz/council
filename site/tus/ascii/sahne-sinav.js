// The exam: one question of the day's lesson at a time, under an open book. Right puts a tick on its page, wrong a cross, and
// when the day is done the cap goes up.
import { cubukYazi, dugme, el, sahnecik, secenek } from "./sahne-kit.js";

const HARF = "ABCDE";
const UST = [".--------. .--------.", "| ~~~~~~ | | ~~~~~~ |", "| ~~~~   | | ~~~~~  |", "| ~~~~~~ | | ~~~    |", "| ~~~~~  | | ~~~~~~ |", "'-------. V .-------'", "         '-'         "];
const IZ = { dogru: ["        ", "     // ", " \\\\ //  ", "  \\V/   "], yanlis: [" \\    / ", "  \\  /  ", "  /  \\  ", " /    \\ "] };
const KEP = ["        _.-^-._      ", "    _.-'       '-._  ", "   <_             _> ", "     '-._     _.-'|  ", "       | '-.-'    |  ", "       |_________|#  "];

export function sahne({ bas }) {
  const kok = el("div", "sahne sinavli"), fig = el("div", "fig sinavfig"), gun = el("div", "sayi ink"), ders = el("div", "ink"), konu = el("div", "soz kucukyazi"), ust = el("div", "ust", fig, el("div", "ustyazi", gun, ders, konu));
  const ilerle = el("div", "ilerle kucukyazi"), soru = el("p", "soru ink"), cevaplar = el("div", "cevaplar"), neden = el("div", "neden"), alan = el("div", "alan_", ilerle, soru, cevaplar, neden), dersler = el("div", "dersler");
  kok.style.setProperty("--ton", 214);
  kok.append(ust, alan, dersler);
  let d = null, hal = "dur", simdi = "";

  const k = sahnecik(kok, fig, [21, 7], (k, x, y, an) => {
    if (!d) return;
    const h = hal === "dogru" ? 140 : hal === "yanlis" ? 4 : 214, murekkep = k.renk(214, 0.7, 40), say = Math.floor(an * 20);
    if (hal === "bitti") {
      const zipla = an < 1.4 ? Math.abs(Math.sin(an * 4.5)) * (1.4 - an) * 14 : 0;
      k.resim(KEP, x, y + 4 - zipla, (c) => k.renk(c === "#" ? 44 : 268, 0.9, 70));
      return;
    }
    k.resim(UST, x, y, murekkep);
    const sag = x + 12 * k.hw, y1 = y + k.hh;
    if (IZ[hal]) {   // the mark is drawn stroke by stroke over the lines of the right page
      let n = say;
      IZ[hal].forEach((satir, j) => [...satir].forEach((c, i) => { k.koy(" ", sag + (i + 0.5) * k.hw, y1 + (j + 0.5) * k.hh, murekkep); if (c !== " " && n-- > 0) k.koy(c, sag + (i + 0.5) * k.hw, y1 + (j + 0.5) * k.hh, k.renk(h, 1, 80)); }));
    } else if (an < 0.7) {   // a leaf goes over
      const i = Math.round((1 - an / 0.7) * 17) + 1;
      for (let j = 1; j < 5; j++) k.koy(an < 0.35 ? "\\" : "/", x + (i + 0.5) * k.hw, y + (j + 0.5) * k.hh, k.renk(214, 1, 80));
    }
  });

  function ver(d_) {
    d = d_;
    const s = d.question, c = d.answered, l = d.lessons.find((x) => x.id === d.lesson);
    hal = !s ? "bitti" : !c ? "dur" : c.choice === c.answer ? "dogru" : "yanlis";
    gun.textContent = `${d.days} gün kaldı`; ders.textContent = l?.name || ""; konu.textContent = s ? s.topic : "";
    ilerle.replaceChildren(el("span", "ink", cubukYazi(d.done / d.goal)), el("span", "ink", `${d.done} / ${d.goal}`), el("span", "soz", `${d.right} doğru`));
    if (s) {
      soru.textContent = s.text;
      cevaplar.replaceChildren(...s.options.map((yazi, i) => {
        const im = c && i === c.answer ? "dogru" : c && i === c.choice ? "yanlis" : c ? "sonuk" : "";
        const b = dugme(`cevap ${im}`, el("i", "", im === "dogru" ? "+" : im === "yanlis" ? "x" : HARF[i]), `${HARF[i]}: ${yazi}${im === "dogru" ? ", doğru cevap" : im === "yanlis" ? ", yanlış" : ""}`);
        b.append(el("span", "", yazi));
        if (c) b.dataset.kapali = "1";
        b.disabled = Boolean(c);
        b.addEventListener("click", () => bas(b, "answer", { question: s.id, choice: i }));
        return b;
      }));
      const devam = c && dugme("cip", d.done >= d.goal ? "Bitir" : "Sonraki");
      devam?.addEventListener("click", () => bas(devam, "next"));
      neden.replaceChildren(...(c ? [el("p", "", el("b", hal, hal === "dogru" ? "Doğru. " : `Doğrusu ${HARF[c.answer]}. `), c.why, hal === "yanlis" && el("span", "soz", ` ${d.again} gün sonra yeniden sorulacak.`)), devam] : []));
    } else {
      soru.textContent = `Bugünlük bitti: ${d.goal} soruda ${d.right} doğru`;
      cevaplar.replaceChildren(...(d.weak.length ? [el("div", "soz", "Tekrar edilecek konular"), ...d.weak.map((z) => el("div", "zayif", `- ${z}`))] : []));
      const daha = dugme("cip", "10 soru daha");
      daha.addEventListener("click", () => bas(daha, "more"));
      neden.replaceChildren(daha);
    }
    const yeni = `${s?.id} ${hal}`;
    if (simdi !== yeni) { simdi = yeni; alan.scrollTop = 0; k.oyna(); if (hal === "dogru") setTimeout(() => { const r = fig.getBoundingClientRect(), o = kok.getBoundingClientRect(); k.patlat(r.x - o.x + r.width / 2, r.y - o.y + r.height / 2, { kac: 36, guc: 0.45, h: 140, harf: "*+.°" }); }, 250); if (hal === "yanlis") k.sars(8); }
    dersler.replaceChildren(...d.lessons.map((x) => {
      const b = secenek(x.short, x.id === d.lesson, (t) => bas(t, "lesson", { lesson: x.id }), `${x.name}: yüzde ${Math.round(x.ready * 100)} hazır`);
      b.classList.add("ders"); b.replaceChildren(el("span", "tek", x.short), el("i", "", cubukYazi(x.ready, 5))); b.title = x.name;
      return b;
    }));
  }
  return { kok, ver: k.durum(ver) };
}
