// A line to one of the owner's agents, and what it answers. The panel for the shelves (sahne-raf.js) says what to put on them; the
// one beside what waits for the owner (sahne-sor.js) asks about it. What an agent writes is shown as words, never as anything else.
import { dugme, el, gunAy, kutu, secenek } from "./sahne-kit.js";
import { degistiyse, oynak } from "./raflar.js";
import { KANAL } from "../sohbet.js";

export function sohbet({ bas }, { ton, ipucu, ornek, sinif }) {
  let d = null, is = "";
  const metin = kutu(ipucu), yolla = dugme("dar", "Gönder"), geri = dugme("cip dar geri", "geri al"), isler = el("div", "secimler sorulan"), konusma = el("div", "konusma"), kapali = el("div", "soluk kapali"), ornekler = el("div", "secimler ornekler"), sil = dugme("", "Temizle");
  metin.maxLength = 500;
  const gonder = async () => { const t = metin.value.trim(); if (t.length < 2) return metin.focus(); if (await bas(yolla, "send", { text: t, ...(is ? { task: is } : {}) })) metin.value = ""; };
  yolla.addEventListener("click", gonder); metin.addEventListener("keydown", (k) => { if (k.key === "Enter" && !yolla.disabled) { k.preventDefault(); gonder(); } });
  sil.addEventListener("click", () => bas(sil, "clear"));
  geri.addEventListener("click", () => bas(geri, "undo"));
  const kok = el("div", `sahne duz sohbetli ${sinif}`, isler, el("div", "dizi", metin, yolla, geri), kapali, el("div", "akis", ornekler, konusma));
  kok.style.setProperty("--ton", ton);
  try { new BroadcastChannel(KANAL).onmessage = (k) => { if (d?.tasks?.some((t) => t.id === k.data)) { is = k.data; ver(d); metin.focus(); } }; } catch { /* the row above can be touched instead */ }
  function satir(x) {
    const bekler = x.status === "working";
    const cevap = bekler ? el("div", "cevapsoz yaziyor", "yazıyor", oynak([".  ", ".. ", "...", "   "], "nokta", 320)) : el("div", `cevapsoz${x.status === "done" ? "" : " olmadi"}`, x.answer);
    if (bekler) { cevap.setAttribute("role", "status"); cevap.setAttribute("aria-label", "Yazıyor"); }
    return el("article", "soz_", el("div", "sorusoz", el("span", "ink", x.text), el("small", "soluk", [x.about, x.date === d.today ? x.time : gunAy(x.date)].filter(Boolean).join(", "))), cevap);
  }
  function ver(yeni) {
    d = yeni;
    const l = [...d.talk].reverse();
    if (is && !d.tasks?.some((t) => t.id === is)) is = "";
    isler.hidden = !d.tasks?.length;
    const kay = isler.scrollLeft;
    if (d.tasks) isler.replaceChildren(...d.tasks.map((t) => secenek(t.name, t.id === is, () => { is = is === t.id ? "" : t.id; ver(d); metin.focus({ preventScroll: true }); })));
    isler.scrollLeft = kay;
    metin.placeholder = is ? "Ne sormak istersin?" : ipucu; metin.disabled = !d.ready; yolla.dataset.kapali = d.ready ? "" : "1"; yolla.disabled = !d.ready;
    geri.hidden = !d.undo;
    kapali.hidden = d.ready; kapali.textContent = d.ready ? "" : `${d.agent} şu an mesaj almıyor`;
    const hazir = ornek(is); ornekler.hidden = !d.ready || (l.length > 0 && !is) || !hazir.length;
    ornekler.replaceChildren(...hazir.map((o) => { const b = dugme("cip", o); b.addEventListener("click", () => { metin.value = o; if (is) gonder(); else metin.focus(); }); return b; }));
    sil.hidden = !l.some((x) => x.status !== "working"); konusma.hidden = !l.length;
    degistiyse(konusma, l, () => l.map(satir));
  }
  return { kok, yan: el("div", "sekmeler", sil), ver };
}
