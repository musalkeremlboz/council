// Watching: the series with its cover; the season is a row of episodes, filled up to where it was left.
import { bar, dugme, el, eserli, gunAy, kapat } from "./sahne-kit.js";

export function sahne({ bas }) {
  let d = null, sec = "";
  const eser = eserli("pembe", "izle"), ileri = dugme("dg", "+1 bölüm"), dizi = () => d?.shows.find((s) => s.id === sec), film = (s) => !s.counts.length && /film/i.test(s.kind);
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
    eser.secenek(d.shows.map((x) => x.id), sec, (id) => { sec = id; ver(d); });
    kapat(ileri, !s); eser.tuslar.hidden = !s;
    if (!s) return eser.durum.replaceChildren();
    ileri.textContent = film(s) ? "İzledim" : "+1 bölüm";
    eser.durum.replaceChildren(...(film(s) ? [el("div", "alt guclu", s.kind)] : [el("div", "alt guclu", `${s.season || 1}. sezon ${s.episode || 0}. bölüm`), el("div", "alt", s.next ? `Yeni bölüm ${gunAy(s.next.date)}` : s.left ? `${s.left} bölüm kaldı` : s.minutes ? `Bölümü ${s.minutes} dk` : "")]), ...[bolumler(s)].filter(Boolean));
  }
  return { kok: eser.kok, ver };
}
