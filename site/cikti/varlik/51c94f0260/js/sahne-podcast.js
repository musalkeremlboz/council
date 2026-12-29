// Listening: the episode with its podcast's cover, and what comes next under it.
import { bar, buyuk, dugme, el, eserli, kapat, simge } from "./sahne-kit.js";

export function sahne({ bas }) {
  let d = null;
  const eser = eserli("yesil", "podcast"), n = buyuk(), ileri = dugme("dg acik", "+10 dk"), bitti = dugme("dg", "Dinledim"), sira = el("div", "siradaki"), simdi = () => d?.now[0];
  ileri.addEventListener("click", () => { const s = simdi(), by = s.minutes ? Math.min(10, s.minutes - s.minute) : 10; if (by > 0) bas(ileri, "forward", { episode: s.id, by }); });
  bitti.addEventListener("click", () => bas(bitti, "heard", { episode: simdi().id }));
  eser.tuslar.append(bitti, ileri);
  eser.kok.append(sira);
  return {
    kok: eser.kok,
    ver(yeni) {
      d = yeni;
      const s = simdi();
      eser.yaz(s?.name || "", "Kulaklıkta bir şey yok", s?.cover); eser.secenek([], "", null);
      if (s) { n.yaz(s.minute, s.minutes ? `/ ${s.minutes} dk` : "dk"); eser.durum.replaceChildren(n.kok, ...(s.minutes ? [bar(s.minute / s.minutes)] : [])); } else eser.durum.replaceChildren();
      kapat(ileri, !s || (s.minutes && s.minute >= s.minutes)); kapat(bitti, !s); eser.tuslar.hidden = !s;
      sira.hidden = !d.queue.length;
      sira.replaceChildren(...d.queue.slice(0, 2).map((x) => { const b = dugme("satir", "", `${x.name}, başla`); b.append(simge("oynat"), el("span", "tek", x.name), el("span", "soluk", x.minutes ? `${x.minutes} dk` : "")); b.addEventListener("click", () => bas(b, "start", { episode: x.id })); return b; }));
    },
  };
}
