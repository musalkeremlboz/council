// Listening: the episode with its podcast's cover, and what comes next under it.
import { bar, buyuk, dugme, el, eserli, kapat, kutu, simge, yanDugme, yazmaSatiri } from "./sahne-kit.js";

export function sahne({ bas, soyle }) {
  let d = null, ekliyor = false;
  const ad = kutu("Bölümün adı"), sure = kutu("dk", "numeric"), yeni = yazmaSatiri([ad, sure], "Ekle", (b) => {
    const m = sure.value.trim();
    return !ad.value.trim() ? soyle("Bölümün adını yaz.", true) : m && !/^\d{1,3}$/.test(m) ? soyle("Dakikayı sayı yaz.", true) : bas(b, "add", { name: ad.value.trim(), ...(Number(m) ? { minutes: Number(m) } : {}) });
  });
  const yan = el("div", "", yanDugme("Ekle", (v) => { ekliyor = v; yeni.hidden = !v; sira.hidden = v || !d?.queue.length; if (v) ad.focus(); }));
  ad.maxLength = 80; yeni.hidden = true;
  const eser = eserli("yesil", "podcast"), n = buyuk(), ileri = dugme("dg acik", "+10 dk"), bitti = dugme("dg", "Dinledim"), sira = el("div", "siradaki"), simdi = () => d?.now[0];
  ileri.addEventListener("click", () => { const s = simdi(), by = s.minutes ? Math.min(10, s.minutes - s.minute) : 10; if (by > 0) bas(ileri, "forward", { episode: s.id, by }); });
  bitti.addEventListener("click", () => bas(bitti, "heard", { episode: simdi().id }));
  eser.tuslar.append(bitti, ileri);
  eser.kok.append(sira, yeni);
  return {
    kok: eser.kok, yan,
    ver(yeni) {
      d = yeni;
      const s = simdi();
      eser.yaz(s?.name || "", "Kulaklıkta bir şey yok", s?.cover); eser.secenek([], "", null);
      if (s) { n.yaz(s.minute, s.minutes ? `/ ${s.minutes} dk` : "dk"); eser.durum.replaceChildren(n.kok, ...(s.minutes ? [bar(s.minute / s.minutes)] : [])); } else eser.durum.replaceChildren();
      kapat(ileri, !s || (s.minutes && s.minute >= s.minutes)); kapat(bitti, !s); eser.tuslar.hidden = !s;
      sira.hidden = ekliyor || !d.queue.length;
      sira.replaceChildren(...d.queue.slice(0, 2).map((x) => { const b = dugme("satir", "", `${x.name}, başla`); b.append(simge("oynat"), el("span", "tek", x.name), el("span", "soluk", x.minutes ? `${x.minutes} dk` : "")); b.addEventListener("click", () => bas(b, "start", { episode: x.id })); return b; }));
    },
  };
}
