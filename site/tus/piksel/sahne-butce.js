// The budget: a gilded hourglass in the treasury. The sand above is what is left of the month's money, what was spent lies
// below; every spending runs through the neck. When nothing is left the glass glows red.
import { dugme, el, goster, gunAy, gurultu, karma, kutu, say, sayiOku, sinirla, tl, yakla, yanDugme } from "./sahne-kit.js";
import { PAL, bay, mum, oda, piksel } from "./piksel.js";


export function sahne({ bas, soyle }) {
  const kok = el("div", "sahne butce"), rakamlar = el("div", "cubuklar"), tutar = kutu("Tutar", "decimal"), tur = el("select"), yaz = dugme("dar", "Yaz");
  kok.style.setProperty("--ton", 42);
  tur.setAttribute("aria-label", "kategori");
  const giris = el("div", "dizi", tutar, tur, yaz), buyuk = el("b", "buyuksayi"), sag = el("div", "sagyazi", rakamlar);
 
  const sonlar = el("div", "plist harcamalar");
  let sonda = false, acik = "";
  const yan = yanDugme("Harcamalar", (v) => { sonda = v; acik = ""; if (d) listele(); });
  /** One of the last spendings; touched, it opens with its amount and kind to put right. */
  function son(x) {
    const y = dugme("yalin harcama", "", `${x.name}, ${say(x.amount)}: düzelt`);
    y.append(el("div", "pyazi", el("div", "", x.name), el("div", "soz kucukyazi", [gunAy(x.date), x.category !== x.name && x.category].filter(Boolean).join(", "))), el("b", "", say(x.amount)));
    y.setAttribute("aria-expanded", String(acik === x.id));
    y.addEventListener("click", () => { acik = acik === x.id ? "" : x.id; listele(); });
    if (acik !== x.id) return y;
    const kac = kutu("Tutar", "decimal"), ne = el("select"), tamam = dugme("dar", "Kaydet"), sil = dugme("dar sil", "Sil", `${x.name}: sil`);
    kac.value = String(x.amount).replace(".", ","); ne.setAttribute("aria-label", "Harcamanın türü");
    ne.append(...[...new Set([x.category, ...d.categories])].filter(Boolean).map((c) => { const o = el("option", "", c); o.value = c; return o; })); ne.value = x.category;
    tamam.addEventListener("click", async () => { const v = sayiOku(kac.value); if (!v) return soyle("Tutarı yaz.", true); if (await bas(tamam, "fix", { item: x.id, amount: v, ...(ne.value !== x.category ? { category: ne.value } : {}) })) { acik = ""; listele(); } });
    sil.addEventListener("click", () => bas(sil, "drop", { item: x.id }));
    return el("div", "harcamaacik", y, el("div", "dizi", kac, ne), el("div", "dizi", tamam, sil));
  }
  function listele() {
    sag.hidden = giris.hidden = sonda; sonlar.hidden = !sonda; kok.classList.toggle("sonda", sonda);
    if (sonda) { const liste = (d.recent || []).map(son); sonlar.replaceChildren(...(liste.length ? liste : [el("div", "soz", "Henüz harcama yok")])); if (acik) goster(sonlar, sonlar.querySelector(".harcamaacik")); }
  }
  sonlar.hidden = true;
  kok.append(sag, sonlar, giris);
  let d = null, kalan = 0, G = null, gecis = 0, adimSay = 0, akis = 0, sakin = false;

  // ---------- the glass and its sand, a cell of the canvas each ----------
  function kur() {
    if (!k.W) return;
    const boy = Math.max(24, k.H - 22), yari = Math.floor(boy / 2), en = Math.max(15, Math.min(k.W - 34, Math.round(yari * 1.36))) | 1, orta = Math.floor(en / 2);
    if (G && G.boy === boy && G.en === en) return;
    const gen = (j) => { const u = Math.abs(j + 0.5 - yari) / yari; return u < 0.04 ? 1.6 : Math.max(1.6, orta * Math.min(1, 0.06 + 1.08 * Math.pow(u, 0.72)) * (u > 0.96 ? 0.95 : 1)); };
    const ic = Array.from({ length: boy * en }, (_, n) => Math.abs((n % en) - orta) <= gen(Math.floor(n / en)) - 0.5);
    const hacim = ic.reduce((t, x, n) => t + (x && n < yari * en ? 1 : 0), 0);
    G = { boy, yari, en, orta, gen, ic, kum: new Uint8Array(boy * en), N: Math.floor(hacim * 0.8) };
    yerlestir();
  }
  const hedefUst = () => (d.limit ? Math.round(G.N * sinirla(d.left / d.limit)) : 0);
  function yerlestir() {   // the sand as it would lie now
    const { boy, yari, en, orta, ic, kum, N } = G;
    kum.fill(0);
    let ust = hedefUst(), alt = N - ust;
    for (let j = yari - 1; j >= 0 && ust > 0; j--) for (let q = 0; q <= orta && ust > 0; q++) for (const i of q ? [orta - q, orta + q] : [orta]) if (ic[j * en + i] && ust > 0) { kum[j * en + i] = 1; ust--; }
    const yer = [];
    for (let j = yari; j < boy; j++) for (let i = 0; i < en; i++) if (ic[j * en + i]) yer.push([(boy - j) + Math.abs(i - orta) * 0.42, j * en + i]);
    yer.sort((a, b) => a[0] - b[0]);
    for (const [, n] of yer.slice(0, alt)) kum[n] = 2;
    gecis = 0;
  }
  function dus() {   // one step of falling sand; true while a grain still finds a way
    const { boy, yari, en, orta, ic, kum } = G; let oynadi = gecis > 0;
    for (let j = boy - 2; j >= 0; j--) for (let q = 0; q < en; q++) {
      const i = adimSay % 2 ? q : en - 1 - q, n = j * en + i;
      if (!kum[n]) continue;
      if (j === yari - 1 && gecis <= 0) continue;   // the neck is shut
      const y = karma(i, j, adimSay) < 0.5 ? 1 : -1;
      for (const m of [n + en, n + en + y, n + en - y]) if (ic[m] && !kum[m] && Math.abs((m % en) - i) <= 1) { if (j === yari - 1) gecis--; kum[m] = j >= yari - 1 ? 2 : 1; kum[n] = 0; oynadi = true; break; }
    }
    adimSay++; return oynadi;
  }

  async function harca() {
    const n = Number(tutar.value.trim().replace(/\./g, "").replace(",", "."));
    if (!(n > 0)) return soyle("Tutarı yaz.", true);
    const once = hedefUst();
    if (await k.vur(() => bas(yaz, "spend", { amount: Math.round(n * 100) / 100, category: tur.value }), { oldu: () => { k.sars(4); akis = 1; k.patlat(k.W / 2, k.H * 0.3, { kac: 20, guc: 0.3, r: PAL.altin }); } })) { tutar.value = ""; gecis = Math.max(24, once - hedefUst()); }
  }
  yaz.addEventListener("click", harca);
  tutar.addEventListener("keydown", (e) => { if (e.key === "Enter") harca(); });

  const k = piksel(kok, {
    yer: () => ({ x: 0, y: 0, en: Math.min(kok.clientWidth * 0.42, 260), boy: giris.offsetTop - 8 }), fps: 15, kenar: 10,
    hareketli: () => gecis > 0 || akis > 0.05,
    olc() { G = null; if (d) kur(); },
    dur() { kalan = d?.left || 0; if (G) yerlestir(); },
    tikla() { if (G) { k.sars(8); sakin = false; for (let n = 0; n < G.kum.length / 12; n++) { const a = Math.floor(Math.random() * G.kum.length), b = a - G.en; if (G.kum[a] && b > 0 && G.ic[b] && !G.kum[b] && (a < G.yari * G.en) === (b < G.yari * G.en)) { G.kum[b] = G.kum[a]; G.kum[a] = 0; } } } },
    adim(dt) {
      if (!d || !G) return;
      kalan = Math.abs(kalan - d.left) < 1 ? d.left : yakla(kalan, d.left, 3.5, dt); akis = yakla(akis, gecis > 0 ? 1 : 0, 3, dt);
      if (sakin && gecis <= 0) return; sakin = !dus(); if (!sakin) dus(); if (gecis > 0) { dus(); dus(); }
    },
    ciz(p, t) {
      if (!d) return;
      if (!G) { kur(); sakin = false; }
      const { W, H } = k, { boy, yari, en, orta, gen, ic, kum } = G, X0 = (W >> 1) - orta, Y0 = Math.floor((H - boy) / 2) - 1, q = Math.floor(t * 6) % 3, kotu = d.left < 0, masa = Y0 + boy + 5, M = [[7, masa - 17], [W - 8, masa - 11], [15, masa - 9]];
      k.arka(`hazine ${q} ${kotu}`, (a) => oda(a, masa, M.map((m) => [m[0], m[1] - 5, 0.62 + q * 0.06, 300]), k.acik() ? 0.8 : 0.42, (x, y) => (y >= masa ? 0.5 + 0.2 * gurultu(x * 0.1, y * 0.8) + (y === masa ? 0.3 : 0) : undefined)));
      for (let i = 0; i < 60; i++) { const x = karma(i, 1) * W, u = Math.abs(x - W / 2) / (W / 2); if (u > 0.42) p.top(x, masa + 1 - karma(i, 2) * 9 * u * u, 1.6, PAL.altin, { rx: 2.2, amb: 0.3 }); }   // coins on the shelf
      for (const m of M) mum(p, m[0], m[1], masa + 1, t, m[0], true, 6);
      const cam = kotu ? PAL.kan : PAL.su, gw = orta + 4;
      for (const y of [Y0 - 4, Y0 + boy + 1]) for (let j = 0; j < 4; j++) for (let x = -gw - 1; x <= gw + 1; x++) if (j % 3 || Math.abs(x) <= gw) p.t(X0 + orta + x, y + j, PAL.altin, 0.82 - j * 0.14 - Math.abs(x + 4) / gw * 0.3);
      for (const s of [-1, 1]) for (let y = 0; y < boy; y++) { const v = Math.abs(((y / boy * 6) % 1) - 0.5); for (let i = 0; i < 3; i++) p.t(X0 + orta + s * gw - (s > 0 ? 2 : 0) + i, Y0 + y, PAL.altin, 0.7 - i * 0.2 + (v > 0.4 ? 0.2 : 0)); }
      for (let y = 0; y < boy; y++) for (let x = 0; x < en; x++) {
        const n = y * en + x, g = gen(y), u = Math.abs(x - orta), X = X0 + x, Y = Y0 + y;
        if (u > g + 1.1) continue; if (u > g - 0.4) { p.t(X, Y, cam, x < orta ? 0.82 : 0.5); continue; }
        if (!ic[n]) continue;
        if (kum[n]) { const ust = y > 0 && !kum[n - en]; p.t(X, Y, PAL.altin, 0.52 + (karma(x, y, kum[n] === 1 ? 1 : 2) - 0.5) * 0.4 - (x - orta) / en * 0.35 + (ust ? 0.26 : 0)); }
        else { const par = Math.abs((x - orta) / g + 0.62) < 0.09 || Math.abs((x - orta) / g - 0.7) < 0.05; if (par || bay(X, Y) < 0.42) p.t(X, Y, cam, par ? 0.86 : 0.12 + (kotu ? 0.1 + 0.08 * Math.sin(t * 3) : 0)); }
      }
      if (akis > 0.05 || (d.left > 0 && Math.floor(t * 9) % 3)) for (let y = yari; y < boy - 2; y++) { const n = y * en + orta; if (kum[n]) break; if (karma(y, Math.floor(t * 20)) < 0.45 + akis) p.t(X0 + orta, Y0 + y, PAL.altin, 0.85); }
      const sy = String(Math.abs(Math.round(Math.abs(kalan) >= 100000 ? kalan / 1000 : kalan)).toLocaleString("tr-TR")); if (buyuk.textContent !== sy) buyuk.textContent = sy;
    },
  });
  const ver = k.durum((yeni) => {
    const ilk = !d, once = tur.value;
    if (d && yeni.left > d.left) G = null;   // money came back: the sand is laid anew
    d = yeni;
    kok.style.setProperty("--ton", d.left < 0 ? 4 : 42);
    if (ilk) kalan = d.limit || 0;
    tur.replaceChildren(...d.categories.map((c) => { const o = el("option", "", c); o.value = c; return o; }));
    if (d.categories.includes(once)) tur.value = once;
    kapali(!d.categories.length);
    const gun = Math.max(1, d.days - d.day + 1);
    listele();
    rakamlar.replaceChildren(buyuk, el("div", "soz tek kucukyazi", `${Math.abs(d.left) >= 100000 ? "bin " : ""}TL ${d.left < 0 ? "aşıldı" : "kaldı"} · ${gun} gün`),
      el("div", "soz tek kucukyazi", d.left > 0 ? `günde ${tl(d.left / gun)}` : `harcanan ${tl(d.spent)}`),
      ...d.rows.slice(0, 4).map((r) => { const p = r.limit ? r.spent / r.limit : 0, s = el("div", `cubuk${p > 1 ? " asti" : ""}`, el("span", "tek", r.name), el("i"), el("b", "", `%${Math.round(p * 100)}`)); s.style.setProperty("--dolu", `${Math.min(100, Math.round(p * 8) * 12.5)}%`); s.title = `${tl(r.spent)} / ${tl(r.limit)}`; return s; }));
  });
  const kapali = (x) => { yaz.dataset.kapali = x ? "1" : ""; yaz.disabled = x; };
  return { kok, yan, ver };
}
