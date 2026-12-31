// The exam: a candlelit lectern with a great book. One question at a time; a right answer sets the page alight with gold, a
// wrong one spills red ink on it, and when the day's questions are done the book is shut and sealed.
import { TAU, dugme, el, gurultu, karma, yakla } from "./sahne-kit.js";
import { PAL, bay, kemer, mum, oda, piksel, sayac } from "./piksel.js";

const HARF = "ABCDE";

export function sahne({ bas }) {
  const ekran = el("div", "sinavekran"), sayi = sayac(), ders = el("div", "ink iri sinavders"), konu = el("div", "soz kucukyazi"), kimlik = el("div", "sinavad", ders, konu);
  const ilerle = el("div", "ilerle"), soru = el("p", "soru"), cevaplar = el("div", "cevaplar"), neden = el("div", "neden"), alan = el("div", "sorualan", soru, cevaplar, neden), dersler = el("div", "dersler");
  const kok = el("div", "sahne sinav", el("div", "sinavsol", ekran, kimlik), el("div", "sinavgovde", ilerle, alan), dersler);
  ekran.append(sayi.kutu);
  kok.style.setProperty("--ton", 38);
  let d = null, hal = "dur", isik = 0, simdi = "";

  const k = piksel(kok, {
    yer: () => { const r = ekran.getBoundingClientRect(), q = kok.getBoundingClientRect(); return { x: r.x - q.x, y: r.y - q.y, en: r.width, boy: r.height }; }, fps: 12,
    hareketli: () => isik > 0.05,
    dur() { isik = 0; },
    adim(dt) { isik = yakla(isik, 0, 1.1, dt); if (hal === "dogru" && Math.random() < dt * 7) k.parca({ x: k.W / 2 + (Math.random() - 0.5) * k.W * 0.3, y: k.H * 0.45, vy: -14 - Math.random() * 16, vx: (Math.random() - 0.5) * 8, omur: 1.4, r: PAL.altin, v: 1, sakin: true }); },
    ciz(p, t) {
      if (!d) return;
      const { W, H } = k, s = Math.min(1.5, H / 100, W / 120), cx = Math.round(W * (W < 140 ? 0.66 : 0.5)), yer = Math.round(H * 0.9), q = Math.floor(t * 6) % 3, bw = Math.round(36 * s), ust = Math.round(yer - 52 * s), bh = Math.round(22 * s);
      const M = [[cx - bw - Math.round(9 * s), yer - 30 * s], [cx + bw + Math.round(10 * s), yer - 38 * s], [cx + bw + Math.round(19 * s), yer - 22 * s]].map(([x, y]) => [Math.round(x), Math.round(y)]).filter((m) => m[0] > 4 && m[0] < W - 4);
      const sonuk = hal === "yanlis", wr = Math.min(W * 0.36, 52 * s);
      k.arka(`oda ${q} ${sonuk} ${hal}`, (a) => {
        oda(a, yer, M.map((m) => [m[0], m[1] - 5, (sonuk ? 0.45 : 0.72) + q * 0.06, 340]).concat(hal === "dogru" || hal === "bitti" ? [[cx, ust, 0.8, 900]] : []), k.acik() ? 0.76 : 0.34, (x, y) => { const dx = x - cx, ys = H * 0.34; return y < yer - 14 && kemer(dx, y, ys, wr) ? 0.14 : y < yer - 14 && kemer(dx, y, ys, wr + 4) ? 0.66 + (dx < 0 ? 0.12 : -0.12) - (y % 8 === 0 ? 0.25 : 0) : undefined; });
        const G = k.acik() ? PAL.aksam : PAL.gece, ys = H * 0.34;
        for (let y = 0; y < yer - 14; y++) for (let x = Math.floor(cx - wr); x <= cx + wr; x++) if (kemer(x - cx, y, ys, wr - 1)) { const kursun = (x - cx + 205) % 14 === 0 || Math.abs(y - ys) < 1; if (kursun) a.t(x, y, PAL.tas, k.acik() ? 0.42 : 0.2); else a.t(x, y, G, 0.12 + 0.3 * (y / H) + (karma(x, y, 4) > 0.985 ? 0.6 : 0) + 0.5 * Math.exp(-Math.hypot(x - cx - wr * 0.4, y - H * 0.2) / (5 * s))); }
      });
      // the lectern: a post, a foot and the slanted board
      for (let y = ust + bh; y < yer; y++) { const g = 3 * s + Math.max(0, y - (yer - 6 * s)) * 2 + (Math.abs(y - ust - bh - 12 * s) < 2 ? 2 : 0); for (let x = -g; x <= g; x++) p.t(cx + x, y, PAL.tahta, 0.6 - (x / g) * 0.22 - (y % 5 === 0 ? 0.08 : 0)); }
      for (let j = 0; j < bh + 6 * s; j++) { const g = bw + 2 + j * 0.28; for (let x = -g; x <= g; x++) p.t(cx + x, ust + j, PAL.tahta, (j > bh + 2 * s ? 0.82 : 0.48) - (x / g) * 0.14 + (Math.abs(x) > g - 2 ? 0.2 : 0)); }
      if (hal === "bitti") {   // shut, with its clasps and a seal
        for (let j = 0; j < bh; j++) { const g = bw * 0.62 + j * 0.2; for (let x = -g; x <= g; x++) { const kenar = Math.abs(x) > g - 4 || j < 3 || j > bh - 4; p.t(cx + x, ust - 1 + j, kenar ? PAL.altin : PAL.kan, kenar ? 0.66 - x / g * 0.2 : 0.5 - x / g * 0.14 + (gurultu(x * 0.2, j * 0.2) - 0.5) * 0.2); } }
        p.top(cx, ust + bh * 0.5, Math.max(4, 6 * s), PAL.altin); p.top(cx, ust + bh * 0.5, Math.max(2, 3 * s), PAL.kan);
        for (let i = 0; i < 12; i++) { const a = i / 12 * TAU + t * 0.25, u = bw * (0.95 + 0.06 * Math.sin(t * 2 + i)); if (Math.sin(t * 3 + i * 1.7) > -0.3) p.t(cx + Math.cos(a) * u, ust + bh * 0.4 + Math.sin(a) * u * 0.55, PAL.altin, 0.95); }
      } else {
        for (const yon of [-1, 1]) for (let i = 0; i < bw; i++) {
          const u = i / bw, bel = Math.sin(Math.min(1, u * 1.2) * Math.PI) * 4 * s, x = cx + yon * i, golge = 1 - 0.5 * Math.exp(-u * 8);
          for (let j = -1; j < bh + 3; j++) {
            const y = ust + j - bel;
            if (j >= bh) { p.t(x, y, j === bh + 2 ? PAL.kan : PAL.kagit, j === bh + 2 ? 0.45 : j % 2 ? 0.6 : 0.38); continue; }
            const satir = j > 2 && j < bh - 2 && u > 0.1 && u < 0.88 && j % 3 === 0 && karma(Math.floor(i / 3), j, yon + d.done) > 0.22;
            p.t(x, y, PAL.kagit, satir ? 0.3 : (sonuk ? 0.7 : 0.86) * golge + gurultu(x * 0.2, j * 0.2) * 0.06 + isik * 0.14);
          }
        }
        for (let j = -2; j < bh + 8 * s; j++) p.kare(cx - 1 + Math.round(Math.sin(j * 0.2 + t) * (j > bh ? 1 : 0)), ust + j, 2, 1, PAL.kan, 0.68);
        if (hal === "dogru") for (const [a, b] of [[0, 0], [2, 2], [4, 4], [6, 2], [8, 0], [10, -2], [12, -4]]) p.kare(cx + bw * 0.34 + (a - 6) * s, ust + bh * 0.34 + (b - 2) * s, Math.max(2, 3 * s), Math.max(2, 3 * s), PAL.altin, 0.92);
        if (sonuk) for (let j = -9; j <= 9; j++) for (let i = -12; i <= 12; i++) { const u = Math.hypot(i / 1.3, j) / (8 * s); if (u < 1 + (gurultu(i * 0.35, j * 0.35) - 0.5) * 1.1) p.t(cx + bw * 0.5 + i, ust + bh * 0.4 + j, PAL.kan, 0.42 - u * 0.1); }
      }
      // ink and quill on the ledge
      const mx = cx - bw + Math.round(2 * s), my = Math.round(ust + bh + 2 * s); p.top(mx, my, Math.max(3, 4 * s), PAL.tas, { amb: 0.3 }); p.kare(mx - 1, my - 5 * s, 3, 2 * s, PAL.altin, 0.6);
      for (let i = 0; i < 22 * s; i++) { const x = mx + i * 0.35, y = my - 4 * s - i * 0.9; p.t(x, y, PAL.kagit, 0.55); if (i > 8 * s) { const g = Math.sin((i - 8 * s) / (14 * s) * Math.PI) * 3 * s; for (let e = -g; e <= g; e++) p.t(x + e, y + Math.abs(e) * 0.4, PAL.kagit, 0.9 - Math.abs(e) * 0.08); } }
      for (const m of M) mum(p, m[0], m[1], yer, t, m[0], true, sonuk ? 4 : 7);
      for (let i = 0; i < 8; i++) { const u = (t * (0.03 + karma(i, 1) * 0.04) + karma(i, 2)) % 1, x = cx + (karma(i, 3) - 0.5) * bw * 2.6, y = ust + bh - u * (ust + bh); if (bay(Math.floor(x), Math.floor(y)) < 0.7) p.t(x, y, PAL.sicak, 0.6 + 0.35 * Math.sin(t + i * 2)); }
    },
  });

  const ver = k.durum((yeni) => {
    d = yeni;
    const s = d.question, c = d.answered, l = d.lessons.find((x) => x.id === d.lesson);
    hal = !s ? "bitti" : !c ? "dur" : c.choice === c.answer ? "dogru" : "yanlis";
    sayi.yaz(d.days, "gün kaldı"); ders.textContent = l?.name || ""; konu.textContent = s ? s.topic : "";
    kok.dataset.hal = hal;
    const cubuk = el("i", "pbar"); cubuk.style.setProperty("--d", `${Math.min(100, Math.round(d.done / d.goal * 100))}%`);
    ilerle.replaceChildren(cubuk, el("b", "", `${d.done} / ${d.goal}`), el("span", "soz", `${d.right} doğru`));
    if (s) {
      soru.textContent = s.text;
      cevaplar.replaceChildren(...s.options.map((yazi, i) => {
        const b = dugme(`cevap${c ? (i === c.answer ? " dogru" : i === c.choice ? " yanlis" : " sonuk") : ""}`, ""); b.append(el("i", "harf", HARF[i]), el("span", "", yazi));
        if (c) { b.dataset.kapali = "1"; b.disabled = true; }
        b.addEventListener("click", () => k.vur(() => bas(b, "answer", { question: s.id, choice: i }), { bekle: 240, oldu: () => {
          const m = { x: k.W / 2, y: k.H * 0.45 };
          isik = 1;
          if (d.answered && d.answered.choice !== d.answered.answer) k.sars(6); else { k.patlat(m.x, m.y, { kac: 46, guc: 0.5, r: PAL.altin, yukari: 30 }); k.dalga(m.x, m.y, { r: PAL.altin, guc: 0.9 }); }
        } }));
        return b;
      }));
      const devam = c && dugme("devam", d.done >= d.goal ? "Bitir" : "Sonraki");
      devam?.addEventListener("click", () => bas(devam, "next"));
      neden.replaceChildren(...(c ? [el("p", "", el("b", "", hal === "dogru" ? "Doğru. " : `Doğrusu ${HARF[c.answer]}. `), c.why, hal === "yanlis" ? el("span", "soz", ` ${d.again} gün sonra yeniden sorulacak.`) : null), devam] : []));
    } else {
      soru.textContent = `Bugünlük bitti: ${d.goal} soruda ${d.right} doğru`;
      cevaplar.replaceChildren(...(d.weak.length ? [el("div", "soz", "Tekrar edilecek konular"), ...d.weak.map((x) => el("div", "zayif", x))] : []));
      const daha = dugme("devam", "10 soru daha"); daha.addEventListener("click", () => bas(daha, "more")); neden.replaceChildren(daha);
    }
    if (simdi !== `${s?.id} ${hal}`) { simdi = `${s?.id} ${hal}`; alan.scrollTop = 0; }
    dersler.replaceChildren(...d.lessons.map((x) => {
      const b = dugme(`ders${x.id === d.lesson ? " secili" : ""}`, el("span", "tek", x.short), `${x.name}: yüzde ${Math.round(x.ready * 100)} hazır`);
      b.style.setProperty("--d", `${Math.round(x.ready * 100)}%`); b.title = x.name; b.setAttribute("aria-pressed", String(x.id === d.lesson));
      b.addEventListener("click", () => bas(b, "lesson", { lesson: x.id }));
      return b;
    }));
  });
  return { kok, ver };
}
