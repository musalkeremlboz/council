// Reading: the book itself, open where it was left. Pages read lie on the left, the rest on the right; writing a new page number
// leafs there.
import { dugme, el, eserli, gunAy, kapat, karma, kutu, tohum, tuval, yakla, yanDugme, yumusak, zemin } from "./sahne-kit.js";

export function sahne({ bas, soyle }) {
  const kok = el("div", "sahne"), eser = eserli(kok, 34), secim = el("div", "dizi"), sayfa = kutu("kaldığın sayfa", "numeric"), yaz = dugme("dar", "kaydet");
  const artilar = [5, 10, 25].map((n) => { const b = dugme("cip", `+${n}`, `${n} sayfa daha`); b.addEventListener("click", () => git(Math.min(kitap().pages, kitap().page + n), b)); return b; });
  for (const b of [sayfa, yaz, ...artilar]) b.dataset.delik = 1;
  const cumle = kutu("beğendiğin cümle"), sakla = dugme("dar", "yaz", "cümleyi yaz"), alinti = el("div", "dizi", cumle, sakla);
  cumle.maxLength = 500; cumle.dataset.delik = sakla.dataset.delik = 1; alinti.hidden = true;
  const artir = el("div", "dizi", ...artilar), gir = el("div", "dizi", sayfa, yaz), sira = [secim, artir, gir, alinti];
  kok.append(...sira);
  let yaziyor = false;
  const yan = el("div", "", yanDugme("Cümle", (v) => { yaziyor = v; goster(); k.yenile(); if (v) cumle.focus(); }));
  const goster = () => { const x = kitap(); artir.hidden = gir.hidden = yaziyor; alinti.hidden = !x || !yaziyor; yan.hidden = !x; };
  const alintila = async () => { const t = cumle.value.trim(); if (!t) return soyle("Cümleyi yaz.", true); if (await k.vur(() => bas(sakla, "quote", { book: kitap().id, text: t }), { h: 34, bekle: 240, oldu: () => k.patlat(k.en / 2, merkez().y - 20, { kac: 30, guc: 0.45, h: 44, harf: "\"'~" }) })) cumle.value = ""; };
  sakla.addEventListener("click", alintila);
  cumle.addEventListener("keydown", (e) => { if (e.key === "Enter" && !sakla.disabled) alintila(); });
  let d = null, sec = "", sayi = 0, pay = 0;
  const yaprak = [];   // leaves in the air: { t, yon, gec }
  const kitap = () => d?.books.find((b) => b.id === sec);

  function git(n, b) {
    const x = kitap(), once = x.page;
    if (!Number.isInteger(n) || n < 0 || n > x.pages) { soyle(`0 ile ${x.pages} arasında yaz.`, true); return Promise.resolve(false); }
    return k.vur(() => bas(b, "page", { book: x.id, page: n }), { h: 34, bekle: 200, oldu: () => {
      const kac = Math.min(14, Math.ceil(Math.abs(n - once) / 2));
      for (let i = 0; i < kac; i++) yaprak.push({ t: -i * 0.085, yon: n >= once ? 1 : -1, hiz: 1.5 + karma(i, 3) * 0.5 });
      if (n === x.pages) setTimeout(() => { k.patlat(k.en / 2, merkez().y - 30, { kac: 120, guc: 1.1, h: 44, harf: "*+.°@", yukari: 120, ag: 160 }); k.dalga(k.en / 2, merkez().y, { h: 44, guc: 1.5 }); k.sars(8); }, kac * 85 + 500);
    } });
  }
  const elle = () => (/^\s*\d{1,5}\s*$/.test(sayfa.value) ? git(Number(sayfa.value), yaz).then((o) => { if (o) sayfa.value = ""; }) : soyle("Kutuya sayfa numarasını yaz.", true));
  yaz.addEventListener("click", elle);
  sayfa.addEventListener("keydown", (e) => { if (e.key === "Enter") elle(); });
  const merkez = () => {
    const Y = zemin(kok, ...sira);
    if (!kitap()) { const s = Math.min(k.en * 0.42, Y * 0.98); return { x: k.en / 2 + 4, y: Y / 2 + s * 0.055, s }; }
    return { x: k.en / 2 + 8, y: Y * 0.66, s: Math.min(k.en * 0.36, Y * 0.92) };
  };

  const k = tuval(kok, {
    hucre: 6.4, fps: 22,
    hareketli: () => yaprak.length,
    dur() { yaprak.length = 0; const x = kitap(); if (x) { sayi = x.page; pay = x.pages ? x.page / x.pages : 0; } },
    tikla(x) { const b = kitap(); if (b && !yaprak.length) yaprak.push({ t: 0, yon: x > k.en / 2 ? 1 : -1, hiz: 1, bak: true }); },
    adim(dt) {
      const x = kitap();
      if (!x) return;
      sayi = Math.abs(sayi - x.page) < 0.5 ? x.page : yakla(sayi, x.page, 4, dt);
      pay = yakla(pay, x.pages ? x.page / x.pages : 0, 3, dt);
      for (let i = yaprak.length - 1; i >= 0; i--) if ((yaprak[i].t += dt * yaprak[i].hiz) >= 1) yaprak.splice(i, 1);
      if (!yaprak.length && Math.random() < dt * 0.09) yaprak.push({ t: 0, yon: 1, hiz: 0.8, bak: true });   // a breath of wind
    },
    ciz() {
      if (!d) return;
      const x = kitap() || { name: "", page: 0, pages: 0, bos: true };   // no book: its pages are blank
      const { x: mx, y: my, s } = merkez(), T = tohum(x.name) | 0, DZ = 0.64;
      const P = (u, y, z) => [mx + u * s + z * s * -0.1, my + z * s * 0.5 - y * s * 0.86];
      const adimU = k.hw / s * 0.8, adimV = k.hh / (s * 0.5) * 0.8, sol = 0.02 + 0.13 * pay, sag = 0.02 + 0.13 * (1 - pay);
      for (let u = -1.04; u <= 1.04; u += adimU) for (let v = -DZ - 0.05; v <= DZ + 0.05; v += adimV) k.koy("=", ...P(u, 0, v), k.renk(16, 0.36 + (Math.abs(u) > 0.99 || Math.abs(v) > DZ ? 0.25 : 0), 60));
      const yuzey = (yon, u) => (yon < 0 ? sol : sag) * Math.min(1, 0.35 + Math.pow(u, 0.4) * 0.75) + Math.sin(u * Math.PI) * 0.035;
      for (const yon of [-1, 1]) {
        const kal = yon < 0 ? sol : sag;
        for (let y = 0; y < kal; y += k.hh / s * 0.55) for (let u = 0.02; u < 1; u += adimU) k.koy(Math.round(y * s / 2) % 2 ? "-" : "=", ...P(yon * u, y, DZ), k.renk(38, 0.42 + (Math.round(y * s / 2) % 2) * 0.16, 30));
        for (let y = 0; y < kal; y += k.hh / s * 0.5) for (let v = -DZ; v < DZ; v += adimV) k.koy("|", ...P(yon, y, v), k.renk(38, 0.45, 30));
        satirlar((u, v) => P(yon * u, yuzey(yon, u), v), yon, T + Math.floor(x.page / 2) * 2 + (yon > 0 ? 1 : 0), 1);
      }
      for (const q of [...yaprak].sort((a, b) => Math.abs(b.t - 0.5) - Math.abs(a.t - 0.5))) {
        if (q.t <= 0) continue;
        const t = q.bak ? Math.sin(q.t * Math.PI) * 0.34 : yumusak(q.t), aci = q.yon > 0 ? t * Math.PI : (1 - t) * Math.PI, kiv = Math.sin(aci) * 0.85 * q.yon, isik = 0.62 + 0.38 * Math.cos(aci * 2);
        satirlar((u, v) => { const a = aci + kiv * (u - 0.35) * -0.9, X = Math.cos(a) * u, Y = Math.sin(a) * u; return P(X, Math.max(yuzey(X < 0 ? -1 : 1, Math.abs(X)), Y + 0.03), v); }, aci > Math.PI / 2 ? -1 : 1, T + 77 + Math.round(q.hiz * 90), isik);
      }
      function satirlar(yer, yon, no, isik) {   // a page: paper, its border, and lines of words
        for (let u = 0.02; u <= 1; u += adimU) for (let v = -DZ; v <= DZ; v += adimV) {
          const [X, Y] = yer(u, v), n = Math.floor((v + DZ) / (2 * DZ) * 15), ic = u > 0.13 && u < 0.88 && n > 0 && n < 14, kenar = u > 0.97 || Math.abs(v) > DZ * 0.97, golge = 1 - 0.45 * Math.exp(-u * 9);
          const kelime = !x.bos && ic && n % 2 === 1 && karma(Math.floor(u * 26), n, no) > 0.2 && !(n === 13 && u > 0.55);
          k.koy(kelime ? "≈~=-"[Math.floor(karma(Math.floor(u * 26), n, no + 5) * 4)] : kenar ? ":" : ".", X, Y, k.renk(kelime ? 30 : 40, (kelime ? 0.86 : kenar ? 0.5 : 0.2) * golge * isik, kelime ? 25 : 30));
        }
      }
      if (x.bos) return;
      k.sil(0, 5 + 5.8 * k.hh, 156, (x.end ? 3.6 : 1.4) * k.hh);
      k.rakam(Math.round(sayi), 5, 5, k.renk(38, 1, 60), { bos: true });
      k.yaz(x.pages ? `/ ${x.pages} sayfa · %${Math.round(x.page / x.pages * 100)}` : "sayfa sayısı yazılı değil", 6, 5 + 6.5 * k.hh, 11, k.renk(38, 0.8, 25));
      if (x.end) k.yaz(`Bu hızla ${gunAy(x.end)}`, 6, 5 + 8.6 * k.hh, 11, k.renk(38, 0.7, 25));
    },
  });
  const ver = k.durum((yeni) => {
    const ilk = !d;
    d = yeni;
    if (!kitap()) sec = d.books[0]?.id || "";
    const x = kitap();
    if (ilk && x) { sayi = x.page; pay = x.pages ? x.page / x.pages : 0; }
    eser.yaz(x?.name || "", "Okuduğun kitap yok", x?.cover);
    secim.hidden = d.books.length < 2;
    secim.replaceChildren(...d.books.map((b) => { const t = dugme("cip tek", b.name); t.dataset.delik = 1; t.classList.toggle("secili", b.id === sec); t.setAttribute("aria-pressed", String(b.id === sec)); t.addEventListener("click", () => { sec = b.id; yaprak.length = 0; ver(d); }); return t; }));
    for (const b of [...artilar, sayfa, yaz]) b.hidden = !x?.pages;
    if (x) for (const b of artilar) kapat(b, x.page >= x.pages);
    goster();
  });
  return { kok: eser.dis, yan, ver };
}
