// The exam: one question of the day's lesson at a time, large on the page. The chosen answer says at once whether it is right and
// why, in a callout; what was answered wrong comes back by itself some days later. How ready each lesson is stands beside it.
import { bar, dugme, el } from "./sahne-kit.js";

const HARF = "ABCDE";
export function sahne({ bas }) {
  const kalan = el("span", "soluk"), ders = el("b"), konu = el("span", "et e0"), sayi = el("span", "sayi"), dogru = el("span", "soluk"), cubuk = el("div", "sinavcubuk");
  const soru = el("p", "soru"), cevaplar = el("div", "cevaplar"), neden = el("div", "neden"), alan = el("div", "sorualan", soru, cevaplar, neden), dersler = el("div", "dersler");
  const kok = el("div", "sahne sinavli", el("div", "sinavbas", ders, konu), el("div", "sinavilerle", cubuk, sayi, dogru), el("div", "govde", alan, dersler)), yan = el("div", "", kalan);
  let simdi = "";
  function ver(d) {
    const s = d.question, c = d.answered, l = d.lessons.find((x) => x.id === d.lesson), hal = !s ? "bitti" : !c ? "dur" : c.choice === c.answer ? "dogru" : "yanlis";
    kalan.textContent = `${d.days} gün kaldı`; ders.textContent = l?.name || "Genel tekrar"; konu.textContent = s?.topic || ""; konu.hidden = !s;
    cubuk.replaceChildren(bar(d.done / d.goal)); sayi.textContent = `${d.done} / ${d.goal}`; dogru.textContent = `${d.right} doğru`;
    if (s) {
      soru.textContent = s.text;
      cevaplar.replaceChildren(...s.options.map((yazi, i) => {
        const b = dugme(`cevap${c ? (i === c.answer ? " dogru" : i === c.choice ? " yanlis" : " sonuk") : ""}`, el("i", "harf", HARF[i]));
        b.append(el("span", "", yazi)); b.disabled = Boolean(c); b.dataset.kapali = c ? "1" : "";
        b.addEventListener("click", () => bas(b, "answer", { question: s.id, choice: i }));
        return b;
      }));
      const devam = c && dugme("mavi", d.done >= d.goal ? "Bitir" : "Sonraki");
      devam?.addEventListener("click", () => bas(devam, "next"));
      neden.replaceChildren(...(c ? [el("p", "", el("b", "", hal === "dogru" ? "Doğru. " : `Doğrusu ${HARF[c.answer]}. `), c.why, hal === "yanlis" && el("span", "soluk", ` ${d.again} gün sonra yeniden sorulacak.`)), devam] : []));
    } else {
      soru.textContent = `Bugünlük bitti: ${d.goal} soruda ${d.right} doğru`;
      cevaplar.replaceChildren(...(d.weak.length ? [el("div", "soluk", "Tekrar edilecek konular"), ...d.weak.map((k) => el("div", "zayif", k))] : []));
      const daha = dugme("duz", "10 soru daha"); daha.addEventListener("click", () => bas(daha, "more")); neden.replaceChildren(daha);
    }
    neden.classList.toggle("bitti", !s);
    if (simdi !== `${s?.id} ${hal}`) { simdi = `${s?.id} ${hal}`; alan.scrollTop = 0; }
    dersler.replaceChildren(...d.lessons.map((x) => { const b = dugme(`ders${x.id === d.lesson ? " on" : ""}`, el("span", "tek", x.short)); b.append(bar(x.ready)); b.title = `${x.name}: yüzde ${Math.round(x.ready * 100)} hazır`; b.setAttribute("aria-label", b.title); b.setAttribute("aria-pressed", String(x.id === d.lesson)); b.addEventListener("click", () => bas(b, "lesson", { lesson: x.id })); return b; }));
  }
  return { kok, yan, ver };
}
