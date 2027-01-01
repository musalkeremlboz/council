// Reading. Now: a great book open on its stand between candles, pages read on the left and the rest on the right; a new page
// number leafs there, and a clock runs while one reads. Waiting: the books in the owner's order. The year: a shelf that fills
// towards its goal, and the pages of the week.
import { KISA_GUN, bolme, bosSatir, degistiyse, dugme, el, eserli, gunAy, gurultu, haftaGunu, kapakResmi, kapat, karma, kutu, puanSor, satir, say, secenek, sekmeler, tohum, yakla, yazmaSatiri, yumusak } from "./sahne-kit.js";
import { PAL, mum, oda, piksel, rampa, sayac, ustu } from "./piksel.js";

const iki = (x) => String(x).padStart(2, "0"), saatli = (sn) => (sn >= 3600 ? `${Math.floor(sn / 3600)}:${iki(Math.floor(sn / 60) % 60)}:${iki(Math.floor(sn) % 60)}` : `${Math.floor(sn / 60)}:${iki(Math.floor(sn) % 60)}`);
const sure = (dk) => { const d = dk < 60 ? Math.max(5, Math.round(dk / 5) * 5) : Math.round(dk / 10) * 10, s = Math.floor(d / 60); return s ? `${s} sa${d % 60 && s < 10 ? ` ${d % 60} dk` : ""}` : `${d} dk`; };
const CILT = [8, 205, 140, 275, 35, 178, 330];

export function sahne({ bas, soyle }) {
  let d = null, sec = "", sekme = "simdi", yaziyor = false, kalkiyor = false, hedefte = false, sayi = 0, pay = 0, alindi = 0, saat = 0;
  const yaprak = [];   // leaves in the air: { t, yon, hiz }
  const kitap = () => d?.books.find((b) => b.id === sec), okunan = () => d.sitting && d.books.find((b) => b.id === d.sitting.id);
  const ust = sekmeler([["simdi", "Şimdi"], ["sira", "Sırada"], ["yil", "Bu yıl"]], (x) => { sekme = x; ver(d); });

  // the book of now
  const kok = el("div", "sahne"), yazar = el("div", "soz tek"), eser = eserli(kok, 34, yazar), sayac_ = sayac(), kalan = el("div", "soz kucukyazi");
  const basla = dugme("", "Okumaya başla"), oku = dugme("", "Oku"), bitir = dugme("", "Bitir"), bitti = dugme("", "Bitirdim"), arti = dugme("", "+10", "10 sayfa okudum");
  const sayfa = kutu("Sayfa", "numeric"), yaz = dugme("dar", "Kaydet"), cumleac = dugme("dar", "Cümle", "Beğendiğin cümleyi yaz"), tuslar = el("div", "dizi akan", basla, oku, bitir, bitti, arti, sayfa, yaz, cumleac);
  const cumle = kutu("Beğendiğin cümle"), alinti = yazmaSatiri([cumle], "Yaz", async (b) => {
    if (!cumle.value.trim()) return soyle("Cümleyi yaz.", true);
    const o = await bas(b, "quote", { book: kitap().id, text: cumle.value.trim() }); if (o) { yaziyor = false; cumle.value = ""; ver(d); } return o;
  });
  const vazgec = dugme("dar", "×", "Vazgeç"); alinti.append(vazgec);
  cumle.maxLength = 500;
  kok.append(sayac_.kutu, kalan, tuslar, alinti);

  function git(n, b) {
    const x = kitap(), once = x.page;
    if (!Number.isInteger(n) || n < 0 || n > x.pages) { soyle(`0 ile ${x.pages} arasında yaz.`, true); return Promise.resolve(false); }
    return k.vur(() => bas(b, "page", { book: x.id, page: n }), { bekle: 200, oldu: () => {
      const kac = Math.min(12, Math.ceil(Math.abs(n - once) / 2));
      for (let i = 0; i < kac; i++) yaprak.push({ t: -i * 0.11, yon: n >= once ? 1 : -1, hiz: 1.7 + karma(i, 3) * 0.5 });
      if (n === x.pages) setTimeout(() => { k.patlat(k.W / 2, k.H * 0.45, { kac: 130, guc: 1, yukari: 60, ag: 70 }); k.dalga(k.W / 2, k.H * 0.5, { guc: 1.2 }); k.sars(6); }, kac * 110 + 400);
    } });
  }
  async function kaydet() {
    const m = /^\s*\d{1,5}\s*$/.test(sayfa.value) ? Number(sayfa.value) : null, x = okunan() || kitap();
    if (m === null) return soyle("Kutuya sayfa numarasını yaz.", true);
    if (!kalkiyor) { if (await git(m, yaz)) sayfa.value = ""; return; }
    if (m > x.pages) return soyle(`0 ile ${x.pages} arasında yaz.`, true);
    if (await bas(yaz, "rise", { page: m })) { sayfa.value = ""; kalkiyor = false; ver(d); }
  }
  oku.addEventListener("click", () => bas(oku, "sit", { book: kitap().id }));
  basla.addEventListener("click", () => bas(basla, "start", { book: d.queue[0].id }));
  arti.addEventListener("click", () => git(Math.min(kitap().pages, kitap().page + 10), arti));
  bitir.addEventListener("click", () => { kalkiyor = true; ver(d); sayfa.focus({ preventScroll: true }); });
  bitti.addEventListener("click", () => bas(bitti, "finish", { book: kitap().id }));
  yaz.addEventListener("click", kaydet);
  sayfa.addEventListener("keydown", (e) => { if (e.key === "Enter") kaydet(); });
  sayfa.addEventListener("input", () => tusla());
  cumleac.addEventListener("click", () => { yaziyor = true; ver(d); cumle.focus(); });
  vazgec.addEventListener("click", () => { yaziyor = false; ver(d); });

  const yuzde = (x) => `/ ${x.pages}${k.H && k.H < 56 ? "" : `\n%${Math.floor(x.page / x.pages * 100)}`}`;   // a low picture has room for two lines
  const olcu = () => { const { W, H } = k, h = Math.round(Math.min(H * 0.6, W * 0.3)), w = Math.round(h * 1.02); return { cx: Math.round(W * (kitap() && W < 240 ? 0.57 : 0.5)), ust: Math.round((H - h) * 0.42), h, w }; };
  /** One page: paper bent towards the spine, lines of words, a red letter where it begins. `en` narrows a leaf in the air. */
  function sayfaCiz(p, cx, ust, w, h, yon, no, bos, isik, en = 1, kalk = 0) {
    const n = Math.max(1, Math.round(w * en));
    for (let i = 0; i < n; i++) {
      const u = (i + 0.5) / n, bel = Math.sin(Math.min(1, u * 1.15) * Math.PI) * 3.4 * en + kalk * u, golge = 1 - 0.55 * Math.exp(-u * 7) - (u > 0.94 ? 0.12 : 0);
      for (let j = 0; j < h; j++) {
        const v = j / h, y = ust + j - bel, x = yon > 0 ? cx + i : cx - 1 - i, X = yon > 0 ? u : 1 - u, sut = X > 0.12 && X < 0.88 && v > 0.1 && v < 0.9, s = Math.floor((v - 0.1) * h / 4), ic = Math.floor((v - 0.1) * h) % 4;
        let m = 0.86 * golge * isik + gurultu(x * 0.2, j * 0.2) * 0.06;
        if (!bos && sut && no >= 0) { const bas_ = no % 5 === 0 && X < 0.32 && s < 2 && v < 0.1 + 9 / h; if (bas_) { p.t(x, y, PAL.kan, 0.62 * isik + (karma(i, j) > 0.7 ? 0.2 : 0)); continue; } if (ic < 2 && !(no % 5 === 0 && X < 0.36 && s < 3) && karma(Math.floor(X * w / 2.4), s, no) > 0.24 && !(s % 6 === 5 && X > 0.5)) m = 0.3 * isik + ic * 0.08; }
        p.t(x, y, PAL.kagit, m);
      }
    }
  }
  const k = piksel(kok, {
    yer: eser.yer(ustu(kok, kalan, tuslar, alinti)), fps: 14,
    hareketli: () => yaprak.length,
    dur() { yaprak.length = 0; const x = kitap(); if (x) { sayi = x.page; pay = x.pages ? x.page / x.pages : 0; } },
    tikla(x) { const b = kitap(); if (b && !yaprak.length) yaprak.push({ t: 0, yon: x > k.W / 2 ? 1 : -1, hiz: 1, bak: true }); },
    adim(dt) {
      const x = kitap(); if (!x) return;
      sayi = Math.abs(sayi - x.page) < 0.5 ? x.page : yakla(sayi, x.page, 4, dt); pay = yakla(pay, x.pages ? x.page / x.pages : 0, 3, dt);
      for (let i = yaprak.length - 1; i >= 0; i--) if ((yaprak[i].t += dt * yaprak[i].hiz) >= 1) yaprak.splice(i, 1);
      if (!yaprak.length && Math.random() < dt * (d.sitting ? 0.25 : 0.09)) yaprak.push({ t: 0, yon: 1, hiz: 0.8, bak: true });   // a breath of wind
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
      if (x && !d.sitting && x.pages) sayac_.yaz(Math.round(sayi), yuzde(x));
    },
  });

  // the ones that wait
  const sira = el("ul", "plist rliste"), siraBol = bolme("", 34, sira);
  function siradaki(x, i) {
    const ilk = i > 0 && dugme("", "Öne al", `${x.name}: ilk sıraya al`), al = dugme("", "Başla", `${x.name}: okumaya başla`);
    if (ilk) ilk.addEventListener("click", () => bas(ilk, "first", { book: x.id }));
    al.addEventListener("click", () => bas(al, "start", { book: x.id }).then((o) => { if (o) { sec = x.id; sekme = "simdi"; ver(d); } }));
    return satir(kapakResmi(x.name, x.cover), x.name, [x.author, x.pages && `${say(x.pages)} sayfa`].filter(Boolean).join(", "), el("div", "ryan", ilk, al));
  }

  // the year: a shelf with a place for every book of the goal
  const hafta = el("div", "hsut"), seri = el("div", "dizi arasi soz"), hedefac = dugme("", ""), secim = el("div", "dizi akan"), sayi2 = sayac(), yil = bolme("yilsahne", 34, sayi2.kutu, hafta, seri, hedefac, secim);
  hedefac.addEventListener("click", () => { hedefte = !hedefte; ver(d); if (hedefte) secim.querySelector("[aria-pressed=true]")?.focus(); });
  const raf = piksel(yil, {
    yer: ustu(yil, hafta, seri, hedefac, secim), fps: 10,
    ciz(p, t) {
      if (!d) return;
      const { W, H } = raf, biten = d.finished || 0, yer = H - 8, q = Math.floor(t * 6) % 3, sol = 50, gen = W - sol - 6, kac = Math.max(1, d.goal || Math.max(12, biten)), en = Math.max(2, Math.min(11, Math.floor(gen / kac))), x0 = sol + Math.max(0, (gen - kac * en) >> 1), buyuk = Math.max(12, Math.min(48, H - 16));
      raf.arka(`duvar ${q}`, (r) => oda(r, yer, [[W - 4, H * 0.4, 0.6 + q * 0.05, 700], [sol, yer - 10, 0.35, 500]], raf.acik() ? 0.78 : 0.4));
      for (let x = sol - 4; x < W - 2; x++) for (let j = 0; j < 5; j++) p.t(x, yer + j, PAL.tahta, 0.75 - j * 0.13);
      for (let i = 0; i < kac; i++) {
        const X = x0 + i * en, boy = Math.round(buyuk * (0.72 + karma(i, 4) * 0.28)), w = Math.max(1, en - 1);
        if (X + w > W) break;
        if (i < biten) { const r = rampa(CILT[i % CILT.length], 52); for (let j = 0; j < boy; j++) for (let a = 0; a < w; a++) p.t(X + a, yer - boy + j, r, j === 2 || j === boy - 3 ? 0.86 : 0.56 - a / w * 0.22); }
        else for (let j = 0; j < boy; j++) for (let a = 0; a < w; a++) if ((j === 0 || a === 0 || a === w - 1) && (X + a + j) % 2 === 0) p.t(X + a, yer - boy + j, PAL.kagit, 0.5);   // still empty
      }
    },
  });

  const soru = bolme("puansor", 34), kokler = el("div", "rafkok", eser.dis, siraBol, yil, soru);

  function tusla() {
    const x = kitap(), okur = okunan(), yazili = Boolean(sayfa.value.trim()), yeni = Boolean(d.queue);   // an older server has no clock and no queue
    basla.hidden = Boolean(x) || !d.queue?.length; oku.hidden = !x || !yeni || Boolean(okur) || yazili; bitir.hidden = !okur || kalkiyor;
    bitti.hidden = !x || !yeni || Boolean(okur) || yazili || !x.pages || x.page < x.pages * 0.9; arti.hidden = !x?.pages || Boolean(okur) || yazili || !bitti.hidden;
    sayfa.hidden = !x?.pages || (Boolean(okur) && !kalkiyor); sayfa.placeholder = kalkiyor ? "Kaçıncı sayfadasın?" : "Sayfa"; yaz.hidden = sayfa.hidden || !(yazili || kalkiyor); cumleac.hidden = !x || yazili || kalkiyor;
    kapat(arti, x && x.page >= x.pages);
    tuslar.hidden = yaziyor || (!x && basla.hidden);
  }
  function simdiCiz() {
    let x = kitap();
    const okur = okunan(), bekler = !x && d.queue?.[0];
    if (okur && sec !== okur.id) { sec = okur.id; x = okur; }
    if (!okur) kalkiyor = false;
    eser.yaz((x || bekler)?.name || "", "Okuduğun kitap yok", (x || bekler)?.cover);
    eser.secenek(okur ? [] : d.books.map((b) => b.id), sec, (id) => { sec = id; yaziyor = false; yaprak.length = 0; ver(d); });
    yazar.textContent = bekler ? [bekler.author, bekler.pages && `${say(bekler.pages)} sayfa`].filter(Boolean).join(", ") : x?.author || ""; yazar.hidden = !yazar.textContent;
    kalan.textContent = bekler ? "Sırada ilk" : !x ? "" : okur ? `${say(x.page)}. sayfadan başladın` : !x.pages ? "Sayfa sayısı yazılı değil" : [x.left && `${sure(x.left)} kaldı`, x.end && `${gunAy(x.end)} biter`].filter(Boolean).join(", ");
    kalan.hidden = !kalan.textContent; alinti.hidden = !x || !yaziyor;
    sayac_.kutu.hidden = !x || (!okur && !x.pages);
    clearInterval(saat);
    if (okur) {
      const goster = () => sayac_.yaz(saatli(d.sitting.seconds + (performance.now() - alindi) / 1000));
      goster(); saat = setInterval(() => { if (!document.hidden && d.sitting) goster(); }, 1000);
    } else if (x?.pages) sayac_.yaz(x.page, yuzde(x));
    tusla();
  }
  function yilCiz() {
    const biten = d.finished || 0, enc = Math.max(20, ...(d.week || []).map((g) => g.pages));
    sayi2.yaz(biten, d.goal ? `/ ${d.goal}\nkitap` : "kitap");
    hafta.replaceChildren(...(d.week || []).map((g, i, l) => {
      const s = el("span", i === l.length - 1 ? "on" : "", el("b", "", g.pages ? say(g.pages) : ""), el("u", "", el("i")), el("em", "", KISA_GUN[haftaGunu(g.date)]));
      s.querySelector("i").style.height = `${(g.pages / enc * 100).toFixed(0)}%`; s.title = `${gunAy(g.date)}: ${say(g.pages)} sayfa`; return s;
    }));
    seri.replaceChildren(el("span", "", d.today ? `Bugün ${say(d.today)} sayfa` : "Bugün henüz yok"), ...(d.streak > 1 ? [el("span", "", `${d.streak} gün üst üste`)] : []));
    hedefac.textContent = d.goal ? `Hedef ${d.goal} kitap` : "Hedef seç"; hedefac.setAttribute("aria-expanded", String(hedefte));
    secim.replaceChildren(...[0, 6, 12, 24, 36, 52].map((h) => secenek("", h ? `${h}` : "Yok", (d.goal || 0) === h, (b) => bas(b, "goal", { books: h }).then(() => { hedefte = false; ver(d); }), h ? `Hedef ${h} kitap` : "Hedef yok")));
    hafta.hidden = seri.hidden = hedefte; secim.hidden = !hedefte;
  }
  const ver = k.durum((yeni) => {
    const ilk = !d; d = yeni; alindi = performance.now();
    if (!kitap()) sec = d.books[0]?.id || "";
    const x = kitap();
    if (ilk && x) { sayi = x.page; pay = x.pages ? x.page / x.pages : 0; }
    ust.kok.hidden = !d.queue; if (!d.queue) sekme = "simdi";
    ust.ver(sekme, { sira: d.waiting });
    eser.dis.hidden = sekme !== "simdi"; siraBol.hidden = sekme !== "sira"; yil.hidden = sekme !== "yil";
    simdiCiz();
    if (d.queue) {
      degistiyse(sira, d.queue, () => (d.queue.length ? d.queue.map(siradaki) : [bosSatir("Sırada kitap yok")]));
      yilCiz(); raf.calis();
    }
    puanSor(soru, d, bas);
  });
  eser.bagla(k);
  return { kok: kokler, yan: ust.kok, ver };
}
