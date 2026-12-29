// Listening: the episode's page made small, and what comes next under it.
import { alan, bar, dugme, el, eserli, kapat, simge } from "./sahne-kit.js";

export function sahne({ bas }) {
  let d = null;
  const eser = eserli("kulaklik", 4), ileri = dugme("duz", "+10 dk"), bitti = dugme("mavi", "Dinledim"), sira = el("div", "siradaki"), simdi = () => d?.now[0];
  ileri.addEventListener("click", () => { const s = simdi(), by = s.minutes ? Math.min(10, s.minutes - s.minute) : 10; if (by > 0) bas(ileri, "forward", { episode: s.id, by }); });
  bitti.addEventListener("click", () => bas(bitti, "heard", { episode: simdi().id }));
  eser.tuslar.append(ileri, bitti);
  eser.kok.append(sira);
  return {
    kok: eser.kok,
    ver(yeni) {
      d = yeni;
      const s = simdi();
      eser.yaz(s?.name || "", "Kulaklıkta bir şey yok", s?.cover);
      if (s) eser.alanlar.replaceChildren(alan("saatc", "Dakika", `${s.minute}${s.minutes ? ` / ${s.minutes}` : ""}`, s.minutes ? bar(s.minute / s.minutes) : null));
      kapat(ileri, !s || (s.minutes && s.minute >= s.minutes)); kapat(bitti, !s);
      sira.hidden = !d.queue.length;
      sira.replaceChildren(...d.queue.slice(0, 2).map((x) => { const b = dugme("satir", "", `${x.name}, başla`); b.append(simge("oynat"), el("span", "tek", x.name), el("span", "soluk", x.minutes ? `${x.minutes} dk` : "")); b.addEventListener("click", () => bas(b, "start", { episode: x.id })); return b; }));
    },
  };
}
