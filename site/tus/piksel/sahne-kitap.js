// Reading: a great book open on its stand between candles. Pages read lie on the left, the rest on the right; writing a new
// page number leafs there. With no book the pages are blank.
import { dugme, el, eserli, gunAy, gurultu, kapat, karma, kutu, tohum, yakla, yanDugme, yazmaSatiri, yumusak } from "./sahne-kit.js";
import { PAL, mum, oda, piksel, sayac, ustu } from "./piksel.js";

export function sahne({ bas, soyle }) {
  const kok = el("div", "sahne"), eser = eserli(kok, 34), sayfa = kutu("Kaldığın sayfa", "numeric"), yaz = dugme("dar", "Kaydet"), sayac_ = sayac();
  const artilar = [5, 10, 25].map((n) => { const b = dugme("cip", `+${n}`, `${n} sayfa daha`); b.addEventListener("click", () => git(Math.min(kitap().pages, kitap().page + n), b)); return b; });
  const sira = [el("div", "dizi", ...artilar), el("div", "dizi", sayfa, yaz)];
  const bitis = el("div", "soz tek kucukyazi"), cumle = kutu("Beğendiğin cümle"), alinti = yazmaSatiri([cumle], "Yaz", (b) => (cumle.value.trim() ? bas(b, "quote", { book: kitap().id, text: cumle.value.trim() }) : soyle("Cümleyi yaz.", true)));
  let yaziyor = false;
  const yan = yanDugme("Cümle", (v) => { yaziyor = v; ver(d); if (v) cumle.focus(); });
  cumle.maxLength = 500;
  kok.append(sayac_.kutu, bitis, ...sira, alinti);
  let d = null, sec = "", sayi = 0, pay = 0;
  const yaprak = [];   // leaves in the air: { t, yon, hiz }
  const kitap = () => d?.books.find((b) => b.id === sec);

  function git(n, b) {
    const x = kitap(), once = x.page;
    if (!Number.isInteger(n) || n < 0 || n > x.pages) { soyle(`0 ile ${x.pages} arasında yaz.`, true); return Promise.resolve(false); }
    return k.vur(() => bas(b, "page", { book: x.id, page: n }), { bekle: 200, oldu: () => {
      const kac = Math.min(12, Math.ceil(Math.abs(n - once) / 2));
      for (let i = 0; i < kac; i++) yaprak.push({ t: -i * 0.11, yon: n >= once ? 1 : -1, hiz: 1.7 + karma(i, 3) * 0.5 });
      if (n === x.pages) setTimeout(() => { k.patlat(k.W / 2, k.H * 0.45, { kac: 130, guc: 1, yukari: 60, ag: 70 }); k.dalga(k.W / 2, k.H * 0.5, { guc: 1.2 }); k.sars(6); }, kac * 110 + 400);
    } });
  }
  const elle = () => (/^\s*\d{1,5}\s*$/.test(sayfa.value) ? git(Number(sayfa.value), yaz).then((o) => { if (o) sayfa.value = ""; }) : soyle("Kutuya sayfa numarasını yaz.", true));
  yaz.addEventListener("click", elle);
  sayfa.addEventListener("keydown", (e) => { if (e.key === "Enter") elle(); });

  const olcu = () => { const { W, H } = k, h = Math.round(Math.min(H * 0.6, W * 0.3)), w = Math.round(h * 1.02); return { cx: Math.round(W * (kitap() && W < 240 ? 0.57 : 0.5)), ust: Math.round((H - h) * 0.42), h, w }; };
  /** One page: paper bent towards the spine, lines of words, a red letter where it begins. `en` narrows a leaf in the air. */
  function sayfaCiz(p, cx, ust, w, h, yon, no, bos, isik, en = 1, kalk = 0) {
    const n = Math.max(1, Math.round(w * en));
    for (let i = 0; i < n; i++) {
      const u = (i + 0.5) / n, bel = Math.sin(Math.min(1, u * 1.15) * Math.PI) * 3.4 * en + kalk * u, golge = 1 - 0.55 * Math.exp(-u * 7) - (u > 0.94 ? 0.12 : 0);
      for (let j = 0; j < h; j++) {
        const v = j / h, y = ust + j - bel, x = yon > 0 ? cx + i : cx - 1 - i, X = yon > 0 ? u : 1 - u, sut = X > 0.12 && X < 0.88 && v > 0.1 && v < 0.9, s = Math.floor((v - 0.1) * h / 4), ic = Math.floor((v - 0.1) * h) % 4;
        let m = 0.86 * golge * isik + gurultu(x * 0.2, j * 0.2) * 0.06;
        if (!bos && sut && no >= 0) { const bas = no % 5 === 0 && X < 0.32 && s < 2 && v < 0.1 + 9 / h; if (bas) { p.t(x, y, PAL.kan, 0.62 * isik + (karma(i, j) > 0.7 ? 0.2 : 0)); continue; } if (ic < 2 && !(no % 5 === 0 && X < 0.36 && s < 3) && karma(Math.floor(X * w / 2.4), s, no) > 0.24 && !(s % 6 === 5 && X > 0.5)) m = 0.3 * isik + ic * 0.08; }
        p.t(x, y, PAL.kagit, m);
      }
    }
  }
  const k = piksel(kok, {
    yer: eser.yer(ustu(kok, bitis, ...sira, alinti)), fps: 14,
    hareketli: () => yaprak.length,
    dur() { yaprak.length = 0; const x = kitap(); if (x) { sayi = x.page; pay = x.pages ? x.page / x.pages : 0; } },
    tikla(x) { const b = kitap(); if (b && !yaprak.length) yaprak.push({ t: 0, yon: x > k.W / 2 ? 1 : -1, hiz: 1, bak: true }); },
    adim(dt) {
      const x = kitap(); if (!x) return;
      sayi = Math.abs(sayi - x.page) < 0.5 ? x.page : yakla(sayi, x.page, 4, dt); pay = yakla(pay, x.pages ? x.page / x.pages : 0, 3, dt);
      for (let i = yaprak.length - 1; i >= 0; i--) if ((yaprak[i].t += dt * yaprak[i].hiz) >= 1) yaprak.splice(i, 1);
      if (!yaprak.length && Math.random() < dt * 0.09) yaprak.push({ t: 0, yon: 1, hiz: 0.8, bak: true });   // a breath of wind
    },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, x = kitap(), bos = !x, { cx, ust, h, w } = olcu(), alt = ust + h, T = x ? Math.floor(tohum(x.name)) : 0, masa = Math.min(H - 6, alt + 9), q = Math.floor(t * 7) % 3, S = [-1, 1].flatMap((y) => [[cx + y * (w + 17), 0], [cx + y * (w + 30), 1], [cx + y * (w + 58), 2], [cx + y * (w + 86), 1]]).filter((m) => m[0] > 6 && m[0] < W - 6).map(([X, i]) => [X, masa - [34, 20, 27][i], i]);
      k.arka(`oda ${q}`, (r) => {
        const I = S.map(([a, b]) => [a, b - 5, 0.8 + q * 0.06, 420]);
        oda(r, masa, I, k.acik() ? 0.8 : 0.42, (a, b) => {
          if (b >= masa) return b - masa < 3 ? 0.9 - (b - masa) * 0.16 : 0.42 + gurultu(a * 0.1, b * 0.9) * 0.3;
          const dx = Math.abs(((a - cx + 1000 * 47 + 23) % 47) - 23), g = Math.floor(b / 17), i = b % 17;   // shelves of books behind
          if (Math.abs(a - cx) < 8) return 0.2; if (dx > 21) return 0.5 - (dx - 21) * 0.1; if (i < 2) return 0.55 - i * 0.2;
          const kt = Math.floor(a / 4), boy = 5 + karma(kt, g) * 5; return i < 16 - 8 - boy + 8 ? 0.06 : 0.16 + karma(kt, g, 2) * 0.3 + (a % 4 === 0 ? -0.1 : 0) + (i % 5 === 0 ? 0.08 : 0);
        });
        for (let j = 0; j < 9; j++) for (let i = -w - 5 + j; i <= w + 4 - j; i++) r.t(cx + i, alt + j - 1, PAL.tahta, 0.62 - j * 0.05 - Math.abs(i) / w * 0.12);   // the stand
      });
      for (const [a, b, i] of S) mum(p, a, b, masa, t, a, true, 7 + (i === 0));
      const isik = 0.93 + gurultu(t * 6, 4) * 0.09, sol = Math.round(1 + 6 * pay), sag = Math.round(1 + 6 * (1 - pay));
      for (let j = -3; j < h + 5; j++) for (let i = -w - 4; i <= w + 3; i++) if (j > h || Math.abs(i + 0.5) > w || Math.abs(i) < 2) p.t(cx + i, ust + j, PAL.kan, 0.3 + (Math.abs(i + 0.5) > w + 2 ? 0.14 : 0));   // the binding
      for (const [yon, n] of [[-1, sol], [1, sag]]) for (let g = n; g > 0; g--) for (let i = 0; i < w; i++) { const X = yon > 0 ? cx + i : cx - 1 - i, u = i / w, bel = Math.sin(Math.min(1, u * 1.15) * Math.PI) * 3.4; p.t(X, alt + g * 0.7 - bel + 0.5, PAL.kagit, g % 2 ? 0.62 : 0.4); if (i === w - 1) for (let j = 0; j < h; j++) p.t(X + yon * Math.ceil(g / 3), ust + j, PAL.kagit, j % 2 ? 0.6 : 0.42); }
      const no = x ? Math.floor(x.page / 2) * 2 + T : 0; sayfaCiz(p, cx, ust, w, h, -1, no, bos, isik); sayfaCiz(p, cx, ust, w, h, 1, no + 1, bos, isik);
      if (x) for (let j = -2; j < h + 9; j++) p.kare(cx - 2 + Math.round(Math.sin(j * 0.15 + (j > h ? t : 0)) * 0.8), ust + j, 2, 1, PAL.kan, 0.68 - (j % 7 === 0 ? 0.15 : 0));   // the ribbon
      for (const y of [...yaprak].sort((a, b) => Math.abs(b.t - 0.5) - Math.abs(a.t - 0.5))) {
        if (y.t <= 0) continue;
        const a = (y.bak ? Math.sin(y.t * Math.PI) * 0.3 : yumusak(y.t)) * Math.PI, c = Math.cos(a) * y.yon; sayfaCiz(p, cx, ust, w, h, c > 0 ? 1 : -1, y.bak ? no + 1 : T + 3 + Math.round(y.hiz * 90), bos, isik * (0.72 + 0.28 * Math.abs(c)), Math.max(0.04, Math.abs(c)), Math.sin(a) * h * 0.2);
      }
      for (let i = 0; i < 9; i++) { const u = (t * (0.03 + karma(i, 1) * 0.04) + karma(i, 2)) % 1; p.t(cx + (karma(i, 3) - 0.5) * w * 3 + Math.sin(t * 0.7 + i) * 5, alt - u * (alt + 4), PAL.sicak, 0.55 + 0.4 * Math.sin(t + i * 2)); }   // dust in the light
      if (x) sayac_.yaz(Math.round(sayi), x.pages ? `/ ${x.pages}${W < 200 ? "\n" : " · "}%${Math.round(x.page / x.pages * 100)}` : "sayfa");
    },
  });
  const ver = k.durum((yeni) => {
    const ilk = !d; d = yeni;
    if (!kitap()) sec = d.books[0]?.id || "";
    const x = kitap();
    if (ilk && x) { sayi = x.page; pay = x.pages ? x.page / x.pages : 0; }
    eser.yaz(x?.name || "", "Okuduğun kitap yok", x?.cover); eser.secenek(d.books.map((b) => b.id), sec, (id) => { sec = id; yaprak.length = 0; ver(d); }); sayac_.kutu.hidden = !x;
    for (const b of [...artilar, sayfa, yaz]) b.hidden = !x?.pages;
    if (x) for (const b of artilar) kapat(b, x.page >= x.pages);
    for (const s of sira) s.hidden = yaziyor || !x?.pages;
    alinti.hidden = !x || !yaziyor; yan.hidden = !x;
    bitis.hidden = !x?.end; bitis.textContent = x?.end ? `Bu hızla ${gunAy(x.end)}` : "";
  });
  eser.bagla(k);
  return { kok: eser.dis, yan, ver };
}
