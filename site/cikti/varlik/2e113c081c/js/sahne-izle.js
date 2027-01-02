// Watching. Two views: what goes on, a row each with its cover, where it was left and one tick for the next episode; and what
// waits to be begun. A film is seen in one sitting: it only waits, until it is seen.
import { bar, degistiyse, dugme, el, etiket, gunAy, kapakResmi, on, cizim, puanSor, sekmeler, simge } from "./sahne-kit.js";

const filmMi = (s) => !s.counts?.length && /film/i.test(s.kind);

export function sahne({ bas }) {
  let d = null, sekme = "simdi";
  const ust = sekmeler([["simdi", "Devam"], ["sira", "Sırada"]], (x) => { sekme = x; ver(d); });
  const diziler = el("ul", "liste diziler"), sira = el("ul", "liste raflist"), bosYazi = el("div", "eserad"), soru = el("div", "puansor"), yil = el("div", "alt yilson");
  const kok = on("pembe", cizim("izle"), bosYazi);
  kok.classList.add("sahne", "tam", "izlem", "rafli"); kok.append(diziler, sira, yil, soru);

  function dizi(s) {
    const film = filmMi(s), n = s.counts[(s.season || 1) - 1] || 0, i = s.episode || 0, toplam = s.counts.reduce((a, b) => a + b, 0), izlenen = toplam && toplam - (s.left ?? 0);
    const sonraki = n && i >= n ? `S${(s.season || 1) + 1} B1` : `S${s.season || 1} B${i + 1}`, son = s.left === 0 && toplam > 0;
    const b = dugme("izledim", simge("tik"), `${s.name}: ${film ? "izledim" : son ? "bitti" : `${sonraki} izlendi`}`);
    b.addEventListener("click", () => bas(b, "next", { show: s.id }));
    const alt = film ? [s.kind, s.minutes && `${s.minutes} dk`] : son ? ["Hepsi izlendi"] : [sonraki, s.called || (s.minutes && `${s.minutes} dk`)];
    return el("li", "satir dizi", kapakResmi(s.name, s.cover, "afis"), el("div", "isyazi", el("span", "isad", s.name), el("span", "soluk", alt.filter(Boolean).join(", ")), !film && toplam ? bar(izlenen / toplam) : null,
      !film && (s.next || s.left) ? el("span", "soluk ufak_", ...(s.next ? [etiket(`Yeni bölüm ${gunAy(s.next.date)}`, 6)] : [`${s.left} bölüm kaldı`])) : null), b);
  }
  function siradaki(x) {
    const b = dugme("bitir ana_", x.film ? "İzledim" : "Başla", `${x.name}: ${x.film ? "izledim" : "izlemeye başla"}`);
    b.addEventListener("click", () => x.film ? bas(b, "watched", { show: x.id }) : bas(b, "start", { show: x.id }).then((o) => { if (o) { sekme = "simdi"; ver(d); } }));
    return el("li", "satir rafsat", kapakResmi(x.name, x.cover, "minik afis"), el("div", "isyazi", el("span", "isad", x.name), el("span", "soluk", [x.kind, x.minutes && `${x.minutes} dk`].filter(Boolean).join(", "))), el("div", "isyan", b));
  }
  function ver(yeni) {
    d = yeni;
    ust.kok.hidden = !d.soon; if (!d.soon) sekme = "simdi";
    ust.ver(sekme, { sira: d.waiting }); kok.dataset.sekme = sekme;
    const simdi = sekme === "simdi", bos = simdi && !d.shows.length;
    kok.classList.toggle("bosken", bos); bosYazi.textContent = "İzlediğin bir şey yok"; bosYazi.parentElement.hidden = !bos; kok.classList.toggle("tekli", d.shows.length === 1);
    diziler.hidden = !simdi || bos; sira.hidden = simdi;
    degistiyse(diziler, d.shows, () => d.shows.map(dizi));
    if (d.soon) degistiyse(sira, d.soon, () => (d.soon.length ? d.soon.map(siradaki) : [el("li", "bosyazi", "Sırada bir şey yok")]));
    yil.hidden = simdi || !d.finished; yil.textContent = d.finished ? `Bu yıl ${d.finished} tane bitirdin` : "";
    puanSor(soru, d, bas);
  }
  return { kok, yan: ust.kok, ver };
}
