// The exam: one question of the day's lesson at a time. The chosen answer says at once whether it is right and why; what was
// answered wrong comes back by itself some days later. On the cover the days that are left, below how ready each lesson is.
import { bar, buyuk, cizim, dugme, el, on, soz } from "./sahne-kit.js";

const HARF = "ABCDE";
export function sahne({ bas }) {
  const n = buyuk(), ders = el("div", "alt guclu iki_"), konu = el("div", "alt tek"), resimler = { dur: cizim("sinav", "dur"), dogru: cizim("sinav-dogru", "dogru"), yanlis: cizim("sinav-yanlis", "yanlis"), bitti: cizim("sinav-bitti", "bitti") };
  const resim = el("div", "fig dortlu", ...Object.values(resimler)), ilerle = el("div", "ilerle"), soru = el("p", "soru"), cevaplar = el("div", "cevaplar"), neden = el("div", "neden"), dersler = el("div", "dersler"), alan = el("div", "sorualan", ilerle, soru, cevaplar, neden);
  const kok = el("div", "sahne genis sinavli", on("mavi", resim, n.kok, ders, konu), el("div", "govde", alan, dersler));
  let simdi = "";
  function ver(d) {
    const s = d.question, c = d.answered, l = d.lessons.find((x) => x.id === d.lesson), hal = !s ? "bitti" : !c ? "dur" : c.choice === c.answer ? "dogru" : "yanlis";
    n.yaz(d.days, "gün kaldı"); ders.textContent = l?.name || ""; konu.textContent = s ? s.topic : "";
    resim.dataset.hal = hal; kok.dataset.hal = hal;
    ilerle.replaceChildren(bar(d.done / d.goal), el("b", "", `${d.done} / ${d.goal}`), el("span", "soluk", `${d.right} doğru`));
    if (s) {
      soru.textContent = s.text;
      cevaplar.replaceChildren(...s.options.map((yazi, i) => {
        const b = dugme(`cevap${c ? (i === c.answer ? " dogru" : i === c.choice ? " yanlis" : " sonuk") : ""}`, el("i", "harf", HARF[i]), ""); b.append(el("span", "", yazi));
        if (c) b.dataset.kapali = "1"; b.disabled = Boolean(c);
        b.addEventListener("click", () => bas(b, "answer", { question: s.id, choice: i }));
        return b;
      }));
      const devam = c && dugme("dg", d.done >= d.goal ? "Bitir" : "Sonraki");
      devam?.addEventListener("click", () => bas(devam, "next"));
      neden.replaceChildren(...(c ? [el("p", "", el("b", "", hal === "dogru" ? "Doğru. " : `Doğrusu ${HARF[c.answer]}. `), c.why, hal === "yanlis" && el("span", "soluk", ` ${d.again} gün sonra yeniden sorulacak.`)), devam] : []));
    } else {
      soru.textContent = soz(`Bugünlük bitti: ${d.goal} soruda ${d.right} doğru`);
      cevaplar.replaceChildren(...(d.weak.length ? [el("div", "soluk", "Tekrar edilecek konular"), ...d.weak.map((k) => el("div", "zayif", k))] : []));
      const daha = dugme("dg", "10 soru daha"); daha.addEventListener("click", () => bas(daha, "more")); neden.replaceChildren(daha);
    }
    if (simdi !== `${s?.id} ${hal}`) { simdi = `${s?.id} ${hal}`; alan.scrollTop = 0; }
    dersler.replaceChildren(...d.lessons.map((x) => { const b = dugme(`ders${x.id === d.lesson ? " on" : ""}`, el("span", "tek", x.short)); b.append(bar(x.ready)); b.title = `${x.name}: yüzde ${Math.round(x.ready * 100)} hazır`; b.setAttribute("aria-pressed", String(x.id === d.lesson)); b.addEventListener("click", () => bas(b, "lesson", { lesson: x.id })); return b; }));
  }
  return { kok, ver };
}
