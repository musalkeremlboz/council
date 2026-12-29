// Watching: the series' page made small; the season is a row of episodes, filled up to where it was left.
import { alan, bar, dugme, el, eserli, etiket, gunAy, kapat } from "./sahne-kit.js";

export function sahne({ bas }) {
  let d = null, sec = "";
  const eser = eserli("film", 7), ileri = dugme("mavi", "+1 bölüm"), dizi = () => d?.shows.find((s) => s.id === sec), film = (s) => !s.counts.length && /film/i.test(s.kind);
  ileri.addEventListener("click", () => bas(ileri, "next", { show: dizi().id }));
  eser.tuslar.append(ileri);
  function bolumler(s) {
    const n = s.counts[(s.season || 1) - 1] || 0, i = s.episode || 0;
    if (!n || n > 26) return n ? bar(i / n) : null;
    return el("div", "bolumler", ...Array.from({ length: n }, (_, j) => { const b = el("i", j < i ? "on" : ""); b.title = `${j + 1}. bölüm`; return b; }));
  }
  function ver(yeni) {
    d = yeni;
    if (!dizi()) sec = d.shows[0]?.id || "";
    const s = dizi();
    eser.yaz(s?.name || "", "İzlediğin bir şey yok", s?.cover);
    eser.sec(d.shows, sec, (id) => { sec = id; ver(d); });
    kapat(ileri, !s);
    if (!s) return;
    ileri.textContent = film(s) ? "İzledim" : "+1 bölüm";
    eser.alanlar.replaceChildren(s.next ? alan("takvim", "Yeni bölüm", gunAy(s.next.date)) : alan("secim", "Tür", etiket(s.kind || "Dizi"), s.minutes ? el("span", "soluk", `${s.minutes} dk`) : null),
      ...(film(s) ? [] : [alan("cubuk", "Kaldığım", `${s.season || 1}. sezon ${s.episode || 0}. bölüm`, s.left ? el("span", "soluk", `${s.left} kaldı`) : null)]), bolumler(s) || "");
  }
  return { kok: eser.kok, ver };
}
