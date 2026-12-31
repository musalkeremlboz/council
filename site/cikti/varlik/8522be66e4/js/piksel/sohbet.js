// A line to one of the owner's agents, and what it answers, beside a scribe's desk whose quill runs while the agent writes.
// sahne-raf.js says what to put on the shelves, sahne-sor.js asks about what waits for the owner. What an agent writes is shown
// as words, never as anything else.
import { degistiyse, dugme, el, gunAy, gurultu, kapat, kutu, secenek } from "./sahne-kit.js";
import { PAL, mum, oda, piksel } from "./piksel.js";
import { KANAL } from "../sohbet.js";

/** The desk: a candle, a sheet and a quill; `yaziyor()` says whether somebody is writing on it. */
export function masa(ton, yaziyor = () => false) {
  const kok = el("div", "masa");
  const k = piksel(kok, {
    yer: () => ({ x: 0, y: 0, en: kok.clientWidth, boy: kok.clientHeight }), fps: 12, kenar: 8, hareketli: yaziyor,
    ciz(p, t) {
      const { W, H } = k, yer = H - Math.max(8, Math.round(H * 0.18)), mx = Math.round(W * 0.2), q = Math.floor(t * 6) % 3, yazar = yaziyor();
      k.arka(`duvar ${q}`, (r) => oda(r, yer, [[mx, yer - 24, 0.8 + q * 0.06, 420]], k.acik() ? 0.8 : 0.4, (x, y) => (y >= yer ? (y - yer < 3 ? 0.9 - (y - yer) * 0.16 : 0.42 + gurultu(x * 0.1, y * 0.9) * 0.3) : undefined)));
      mum(p, mx, yer - Math.min(20, yer - 10), yer, t, ton, true, 7);
      const x0 = Math.round(W * 0.36), en = Math.round(W * 0.48), boy = Math.min(Math.round(H * 0.6), 40), y0 = yer - boy + 3, satir = Math.max(1, Math.floor((boy - 7) / 4)), uc = yazar ? (t * 0.9) % satir : satir - 1;
      p.kare(x0, y0, en, boy, PAL.kagit, (i, j) => 0.86 - (i < 2 || i > en - 3 ? 0.18 : 0) - j / boy * 0.12);
      for (let s = 0; s < satir; s++) { const dolu = yazar ? (s < Math.floor(uc) ? 1 : s === Math.floor(uc) ? uc % 1 : 0) : s === satir - 1 ? 0.55 : 1; for (let i = 0; i < (en - 8) * dolu; i++) if (gurultu(i * 0.45, s * 7 + ton) > 0.36) p.t(x0 + 4 + i, y0 + 5 + s * 4, PAL.kagit, 0.2); }
      const tx = yazar ? x0 + 4 + (en - 8) * (uc % 1) : x0 + en + 3, ty = yazar ? y0 + 5 + Math.floor(uc) * 4 - Math.abs(Math.sin(t * 14)) : yer - 2;
      for (let i = 0; i < 15; i++) { const X = tx + i * 0.6, Y = ty - i; p.t(X, Y, PAL.celik, 0.9); if (i > 5) for (let a = 1; a <= Math.min(3, (15 - i) / 2); a++) { p.t(X - a, Y, PAL.kagit, 0.95); p.t(X + a, Y + 1, PAL.kagit, 0.7); } }
      if (!yazar) p.kare(x0 + en + 1, yer - 4, 6, 4, PAL.tas, 0.7);   // the ink pot
    },
  });
  return { kok, ciz: () => k.calis() };
}

export function sohbet({ bas }, { ton, ipucu, ornek, sinif }) {
  let d = null, is = "";
  const metin = kutu(ipucu), yolla = dugme("dar", "Gönder"), isler = el("div", "dizi akan sorulan"), konusma = el("div", "konusma"), kapali = el("div", "soz"), ornekler = el("div", "dizi akan ornekler"), sil = dugme("hayalet", "Temizle");
  metin.maxLength = 500;
  const gonder = async () => { const t = metin.value.trim(); if (t.length < 2) return metin.focus(); if (await bas(yolla, "send", { text: t, ...(is ? { task: is } : {}) })) metin.value = ""; };
  yolla.addEventListener("click", gonder); metin.addEventListener("keydown", (e) => { if (e.key === "Enter" && !yolla.disabled) { e.preventDefault(); gonder(); } });
  sil.addEventListener("click", () => bas(sil, "clear"));
  const yazici = masa(ton, () => Boolean(d?.busy));
  const kok = el("div", `sahne sohbetli ${sinif}`, yazici.kok, el("div", "govde", isler, el("div", "dizi yazmasatiri", metin, yolla), kapali, ornekler, konusma));
  kok.style.setProperty("--ton", ton);
  try { new BroadcastChannel(KANAL).onmessage = (e) => { if (d?.tasks?.some((t) => t.id === e.data)) { is = e.data; ver(d); metin.focus(); } }; } catch { /* the row above can be touched instead */ }
  function satir(x) {
    const cevap = x.status === "working" ? el("div", "cevabi yaziyor", el("i"), el("i"), el("i")) : el("div", `cevabi${x.status === "done" ? "" : " olmadi"}`, x.answer);
    if (x.status === "working") { cevap.setAttribute("role", "img"); cevap.setAttribute("aria-label", "Yazıyor"); }
    return el("article", "soylesi", el("div", "sorusu", el("span", "", x.text), el("small", "", [x.about, x.date === d.today ? x.time : gunAy(x.date)].filter(Boolean).join(", "))), cevap);
  }
  function ver(yeni) {
    d = yeni;
    const l = [...d.talk].reverse();
    if (is && !d.tasks?.some((t) => t.id === is)) is = "";
    isler.hidden = !d.tasks?.length;
    if (d.tasks) isler.replaceChildren(...d.tasks.map((t) => secenek("cip", t.name, t.id === is, () => { is = is === t.id ? "" : t.id; ver(d); metin.focus({ preventScroll: true }); })));
    metin.placeholder = is ? "Ne sormak istersin?" : ipucu; metin.disabled = !d.ready; kapat(yolla, !d.ready);
    kapali.hidden = d.ready; kapali.textContent = d.ready ? "" : `${d.agent} şu an mesaj almıyor`;
    const hazir = ornek(is); ornekler.hidden = !d.ready || (l.length > 0 && !is) || !hazir.length;
    ornekler.replaceChildren(...hazir.map((o) => { const b = dugme("cip", o); b.addEventListener("click", () => { metin.value = o; if (is) gonder(); else metin.focus(); }); return b; }));
    sil.hidden = !l.some((x) => x.status !== "working"); konusma.hidden = !l.length;
    degistiyse(konusma, l, () => l.map(satir));
    yazici.ciz();
  }
  return { kok, yan: el("div", "", sil), ver };
}
