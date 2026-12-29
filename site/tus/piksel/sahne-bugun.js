// Today: the to-do parchment of an abbey, hung in the cloister by candlelight. Every item of the day is a line on it; what is
// done is struck through in red, and when nothing is left it is rolled up and sealed.
import { dugme, el, gurultu, karma, yakla } from "./sahne-kit.js";
import { PAL, kemer, mum, oda, piksel, rampa, sayac } from "./piksel.js";

const TUR = { task: ["İş", 268], pay: ["Ödeme", 4], train: ["Spor", 146], habit: ["Alışkanlık", 200], exam: ["Sınav", 38], book: ["Kitap", 28] };

export function sahne({ bas }) {
  const ekran = el("div", "ustekran"), sayi = sayac(), liste = el("div", "plist"), kok = el("div", "sahne listeli", ekran, liste);
  ekran.append(sayi.kutu);
  kok.style.setProperty("--ton", 32);
  let d = null, sar = 0;
  const cizik = new Map();   // how far each strike has run

  const bitti = () => d && d.items.every((x) => x.done);
  const k = piksel(kok, {
    yer: () => ({ x: ekran.offsetLeft, y: ekran.offsetTop, en: ekran.offsetWidth, boy: ekran.offsetHeight }), fps: 12,
    hareketli: () => d && (Math.abs(sar - (bitti() ? 1 : 0)) > 0.02 || d.items.some((x) => x.done && (cizik.get(x.id) ?? 0) < 0.98)),
    dur() { sar = bitti() ? 1 : 0; for (const x of d?.items || []) cizik.set(x.id, x.done ? 1 : 0); },
    adim(dt) { if (!d) return; sar = yakla(sar, bitti() ? 1 : 0, 2.2, dt); for (const x of d.items) cizik.set(x.id, yakla(cizik.get(x.id) ?? 0, x.done ? 1 : 0, 5, dt)); },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, q = Math.floor(t * 6) % 3, yer = H - 5, pw = Math.round(Math.min(W * 0.4, 78)), cx = Math.round(W * (W < 160 ? 0.7 : 0.64)), ust = 5, tam = H - 14, boy = Math.round(tam - (tam - 12) * sar), M = [[cx - pw / 2 - 12, H * 0.52], [cx + pw / 2 + 12, H * 0.42], [cx + pw / 2 + 22, H * 0.62]].map(([x, y]) => [Math.round(x), Math.round(y)]).filter((m) => m[0] < W - 4);
      k.arka(`dehliz ${q} ${bitti()}`, (a) => oda(a, yer, M.map((m) => [m[0], m[1] - 5, 0.68 + q * 0.06, 360]), k.acik() ? 0.8 : 0.36, (x, y) => {
        const g = ((x - cx + 1000 * 58 + 29) % 58) - 29;   // the arches of the cloister
        return y < yer && kemer(g, y, H * 0.42, 17) ? 0.13 + 0.05 * gurultu(x * 0.2, y * 0.2) : y < yer && kemer(g, y, H * 0.42, 21) ? 0.56 + (g < 0 ? 0.14 : -0.1) - (y % 7 === 0 ? 0.22 : 0) : undefined;
      }));
      const x0 = cx - (pw >> 1), salla = Math.sin(t * 0.8) * 0.6;
      p.cizgi(x0 + 4, ust, cx, 0, PAL.altin, 0.5); p.cizgi(x0 + pw - 4, ust, cx, 0, PAL.altin, 0.4);
      for (let y = ust + 3; y < ust + boy; y++) for (let x = 0; x < pw; x++) {
        const u = x / pw, kayik = Math.round(salla * ((y - ust) / tam));
        p.t(x0 + x + kayik, y, PAL.kagit, 0.84 - (u - 0.5) ** 2 * 0.9 + (gurultu(x * 0.12, y * 0.12) - 0.5) * 0.22 - (y < ust + 7 ? 0.22 : 0) - (x < 2 || x > pw - 3 ? 0.18 : 0));
      }
      const n = d.items.length, ara_ = Math.max(3, Math.min(8, (tam - 12) / Math.max(1, n)));
      d.items.forEach((x, i) => {
        const y = Math.round(ust + 9 + i * ara_); if (y > ust + boy - 5) return;
        const en = Math.round((pw - 16) * (0.55 + karma(i, 7) * 0.45)), renk = rampa(TUR[x.kind]?.[1] ?? 268, 66);
        p.kare(x0 + 4, y - 1, 3, 3, renk, x.done ? 0.4 : 0.62);
        for (let j = 0; j < en; j++) if (karma(j >> 2, i, 3) > 0.16) p.t(x0 + 10 + j, y + (karma(j, i) > 0.8 ? -1 : 0), PAL.kagit, x.done ? 0.42 : 0.16);
        const c = cizik.get(x.id) ?? 0; for (let j = 0; j < (en + 4) * c; j++) p.t(x0 + 8 + j, y + Math.round(Math.sin(j * 0.3 + i) * 0.7), PAL.kan, 0.72);
      });
      for (const y of [ust, ust + boy]) {   // the two rods
        for (let j = -3; j <= 3; j++) for (let x = -4; x < pw + 4; x++) p.t(x0 + x, y + j, PAL.tahta, 0.66 - Math.abs(j + 1) * 0.11);
        for (const s of [x0 - 6, x0 + pw + 5]) p.top(s, y + 0.5, 3.5, PAL.altin);
      }
      if (sar > 0.6) { const y = ust + boy; p.cizgi(cx, y, cx - 6, y + 11, PAL.kan, 0.6, 2); p.cizgi(cx, y, cx + 6, y + 11, PAL.kan, 0.5, 2); p.top(cx, y + 1, 8, PAL.kan); p.top(cx, y + 1, 4, PAL.kan, { amb: 0.5 }); for (let i = 0; i < 10; i++) if (Math.sin(t * 3 + i * 1.9) > 0.2) p.t(cx + Math.cos(i * 0.63) * (pw * 0.62), y + Math.sin(i * 0.63) * 15, PAL.altin, 0.95); }
      for (const m of M) mum(p, m[0], m[1], yer, t, m[0], true, 6);
    },
  });

  function satir(x) {
    const s = el("div", `psatir${x.done ? " bitti" : ""}`), tik = x.fixed || (x.kind === "exam" && !x.done) ? el("span", "tik", x.done ? "✓" : "") : dugme("tik", x.done ? "✓" : "", `${x.name} bitti`);
    if (tik.localName === "button") { tik.setAttribute("aria-pressed", String(Boolean(x.done))); tik.addEventListener("click", () => k.vur(() => bas(tik, x.done ? "undone" : "done", { item: x.id }), { bekle: 200, oldu: () => { if (!x.done) k.sars(3); } })); }
    const sonra = x.kind === "task" && !x.done ? dugme("cip", "Yarın", `${x.name} yarına kalsın`) : null;
    sonra?.addEventListener("click", () => bas(sonra, "later", { item: x.id }));
    const tur = el("span", "etiket", TUR[x.kind]?.[0] || ""); tur.style.setProperty("--ton", TUR[x.kind]?.[1] ?? 268); tur.classList.add("tonlu");
    s.append(tik, el("div", "pyazi", el("div", "", x.name), el("div", "soz kucukyazi", tur, x.note && !x.done ? x.note : null)), sonra || "");
    return s;
  }
  const ver = k.durum((yeni) => {
    const ilk = !d; d = yeni;
    const kalan = d.items.filter((x) => !x.done), biten = d.items.length - kalan.length, kay = liste.scrollTop;
    if (ilk) for (const x of d.items) cizik.set(x.id, x.done ? 1 : 0);
    sayi.yaz(kalan.length || "", `${kalan.length ? "şey kaldı" : "Bugünlük\nbu kadar"}${biten && kalan.length ? `\n${biten} tanesi bitti` : ""}`);
    liste.replaceChildren(...kalan.map(satir), ...d.items.filter((x) => x.done).map(satir)); liste.scrollTop = kay;
  });
  return { kok, ver };
}
