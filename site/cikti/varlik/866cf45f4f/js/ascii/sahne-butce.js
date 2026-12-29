// The budget: an hourglass. The sand above is what is left of the month's money, what was spent lies below; every spending
// runs through the neck. When nothing is left the glass is red.
import { dugme, el, goster, gunAy, karma, kutu, say, sayiOku, sinirla, tl, tuval, yakla, yanDugme } from "./sahne-kit.js";

export function sahne({ bas, soyle }) {
  const kok = el("div", "sahne butce"), rakamlar = el("div", "cubuklar"), tutar = kutu("tutar", "decimal"), tur = el("select"), yaz = dugme("dar", "yaz"), geri = dugme("cip", "geri al"), kose = el("div", "kose", geri);
  kok.style.setProperty("--ton", 42);
  tur.setAttribute("aria-label", "kategori");
  const giris = el("div", "dizi", tutar, tur, yaz), sag = el("div", "sagyazi", rakamlar);
  for (const e of [tutar, tur, yaz, geri]) e.dataset.delik = 1;
  sag.dataset.delik = 0;
  const son = el("div", "sirali harcamalar");
  son.hidden = true;
  kok.append(kose, sag, son, giris);
  // the last spendings; one touched opens with its amount and kind to put right
  let sonlar = false, acik = "", form = null;   // form: the open one, kept so a look in between leaves what was typed
  const yan = el("div", "", yanDugme("Harcamalar", (v) => { sonlar = v; acik = ""; listele(); k.yenile(); }));
  function harcama(x) {
    const b = dugme("yalin harcama", el("span", "tek ink", x.name), `${x.name}, ${tl(x.amount)}: düzelt`);
    b.append(el("b", "ink", say(x.amount)), el("span", "soz kucukyazi tek", [gunAy(x.date), x.category !== x.name && x.category].filter(Boolean).join(", ")));
    b.setAttribute("aria-expanded", String(acik === x.id));
    b.addEventListener("click", () => { acik = acik === x.id ? "" : x.id; form = null; listele(); });
    if (acik !== x.id) return b;
    if (form?.id === x.id) return el("div", "harcamaacik", b, ...form.sira);
    const kac = kutu("tutar", "decimal"), ne = el("select"), tamam = dugme("", "Kaydet"), sil = dugme("sil", "Sil", `${x.name}: sil`);
    kac.value = String(x.amount).replace(".", ","); ne.setAttribute("aria-label", "kategori");
    ne.append(...[...new Set([x.category, ...d.categories])].filter(Boolean).map((c) => { const o = el("option", "", c); o.value = c; return o; })); ne.value = x.category;
    tamam.addEventListener("click", async () => { const v = sayiOku(kac.value); if (!v) return soyle("Tutarı yaz.", true); if (await bas(tamam, "fix", { item: x.id, amount: v, ...(ne.value !== x.category ? { category: ne.value } : {}) })) { acik = ""; form = null; G = null; listele(); } });
    sil.addEventListener("click", () => bas(sil, "drop", { item: x.id }));
    form = { id: x.id, sira: [el("div", "dizi", kac, ne), el("div", "dizi", tamam, sil)] };
    return el("div", "harcamaacik", b, ...form.sira);
  }
  function listele() {
    kok.classList.toggle("sonda", sonlar);
    son.hidden = !sonlar; sag.hidden = giris.hidden = sonlar;
    if (!sonlar || !d) return;
    const kay = son.scrollTop;
    son.replaceChildren(...((d.recent || []).length ? d.recent.map(harcama) : [el("div", "soz", "Henüz harcama yok.")]));
    son.scrollTop = kay;
    if (acik) goster(son, son.querySelector(".harcamaacik"));
  }
  let d = null, kalan = 0, G = null, gecis = 0, ustSay = 0, adimSay = 0, akis = 0;

  // ---------- the glass and its sand, a cell of the canvas each ----------
  function kur() {
    if (!giris.offsetTop) return;
    const boy = Math.max(12, Math.floor((giris.offsetTop - 14) / k.hh) - 2), yari = Math.floor(boy / 2), en = Math.max(8, Math.min(Math.floor(k.en * 0.36 / k.hw), Math.round(yari * 2.05))), orta = Math.floor(en / 2);
    if (G && G.boy === boy && G.en === en) return;
    const gen = (j) => { const u = Math.abs(j + 0.5 - yari) / yari; return u < 0.07 ? 0.6 : Math.max(0.6, orta * Math.min(1, 0.1 + 1.05 * Math.pow(u, 0.78)) * (u > 0.93 ? 0.94 : 1)); };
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
  function dus() {   // one step of falling sand
    const { boy, yari, en, orta, ic, kum } = G;
    ustSay = 0;
    for (let j = boy - 2; j >= 0; j--) for (let q = 0; q < en; q++) {
      const i = adimSay % 2 ? q : en - 1 - q, n = j * en + i;
      if (!kum[n]) continue;
      if (j < yari) ustSay++;
      if (j === yari - 1 && gecis <= 0) continue;   // the neck is shut
      const y = karma(i, j, adimSay) < 0.5 ? 1 : -1;
      for (const m of [n + en, n + en + y, n + en - y]) if (ic[m] && !kum[m] && Math.abs((m % en) - i) <= 1) { if (j === yari - 1) gecis--; kum[m] = j >= yari - 1 ? 2 : 1; kum[n] = 0; break; }
    }
    adimSay++;
  }

  async function harca() {
    const n = Number(tutar.value.trim().replace(/\./g, "").replace(",", "."));
    if (!(n > 0)) return soyle("Tutarı yaz.", true);
    const once = hedefUst();
    if (await k.vur(() => bas(yaz, "spend", { amount: Math.round(n * 100) / 100, category: tur.value }), { h: 42, oldu: () => { k.sars(6); akis = 1; } })) { tutar.value = ""; gecis = Math.max(5, once - hedefUst()); }
  }
  yaz.addEventListener("click", harca);
  tutar.addEventListener("keydown", (e) => { if (e.key === "Enter") harca(); });
  geri.addEventListener("click", () => k.vur(() => bas(geri, "undo"), { h: 42, oldu: () => { G = null; } }));

  const k = tuval(kok, {
    hucre: 6.8, fps: 30,
    hareketli: () => gecis > 0 || akis > 0.05,
    olc() { if (d) kur(); },
    dur() { kalan = d?.left || 0; if (G) yerlestir(); },
    tikla(x) { if (G && x < k.en * 0.45) { k.sars(12); for (let n = 0; n < 40; n++) { const a = Math.floor(Math.random() * G.kum.length), b = a - G.en; if (G.kum[a] && b > 0 && G.ic[b] && !G.kum[b] && (a < G.yari * G.en) === (b < G.yari * G.en)) { G.kum[b] = G.kum[a]; G.kum[a] = 0; } } } },
    adim(dt) {
      if (!d || !G) return;
      kalan = Math.abs(kalan - d.left) < 1 ? d.left : yakla(kalan, d.left, 3.5, dt);
      akis = yakla(akis, gecis > 0 ? 1 : 0, 3, dt);
      dus(); if (gecis > 0) dus();
    },
    ciz() {
      if (!d || !G || sonlar) return;
      const S = k.saat, { boy, yari, en, orta, gen, kum } = G, kirmizi = d.left < 0, h = kirmizi ? 4 : 42;
      for (let j = 0; j < boy; j++) {
        const w = gen(j), c = j < yari ? ["\\", "/"] : ["/", "\\"], duz = Math.abs(gen(Math.max(0, j - 1)) - w) < 0.35;
        for (const [i, s] of [[Math.round(orta - w - 0.6), 0], [Math.round(orta + w + 0.6), 1]]) k.nokta(i + 2, j + 2, duz ? "|" : c[s], k.renk(h, 0.62 + 0.2 * Math.sin(j * 0.4 - S * 1.2), 25));
        for (let i = 0; i < en; i++) { const t = kum[j * en + i]; if (t) k.nokta(i + 2, j + 2, "#%*=@"[Math.floor(karma(i, j, t) * 5)], k.renk(t === 1 ? h : h - 16, (t === 1 ? 0.7 : 0.42) + karma(i, j, 3) * 0.3, t === 1 ? 85 : 55)); }
      }
      for (let i = -1; i <= en; i++) for (const j of [0, 1, boy + 2, boy + 3]) k.nokta(i + 2, j, j === 1 || j === boy + 2 ? "=" : "_", k.renk(28, 0.6, 35));
      if (ustSay > 0) for (let j = 0; j < yari; j++) if (!kum[(yari + j) * en + orta]) { if ((j + Math.floor(S * 16)) % (gecis > 0 ? 2 : 5) === 0) k.nokta(orta + 2, yari + j + 2, gecis > 0 ? "#" : ":", k.renk(h, 0.9, 85)); } else break;
      const x = sag.offsetLeft + 2, y = 8, t = Math.round(Math.abs(kalan) / (Math.abs(d.left) >= 100000 ? 1000 : 1));
      k.rakam(t, x, y, k.renk(h, 1, 75), { c: kirmizi ? "%" : "#" });
    },
  });
  const ver = k.durum((yeni) => {
    const ilk = !d, once = tur.value;
    d = yeni;
    geri.hidden = kose.hidden = !d.undo;
    kok.style.setProperty("--ton", d.left < 0 ? 4 : 42);
    if (ilk) kalan = d.limit || 0;
    tur.replaceChildren(...d.categories.map((c) => { const o = el("option", "", c); o.value = c; return o; }));
    if (d.categories.includes(once)) tur.value = once;
    kapali(!d.categories.length);
    listele();
    const gun = Math.max(1, d.days - d.day + 1);
    rakamlar.replaceChildren(el("div", "soz tek kucukyazi", `${Math.abs(d.left) >= 100000 ? "bin " : ""}TL ${d.left < 0 ? "aşıldı" : "kaldı"} · ${gun} gün`),
      el("div", "soz tek kucukyazi", d.left > 0 ? `günde ${tl(d.left / gun)}` : `harcanan ${tl(d.spent)}`),
      ...d.rows.slice(0, 4).map((r) => { const p = r.limit ? r.spent / r.limit : 0, n = 8, dolu = Math.min(n, Math.round(p * n)), s = el("div", `cubuk${p > 1 ? " asti" : ""}`, el("span", "tek", r.name), el("i", "", "#".repeat(dolu) + "·".repeat(n - dolu)), el("b", "", `%${Math.round(p * 100)}`)); s.title = `${tl(r.spent)} / ${tl(r.limit)}`; return s; }));
  });
  const kapali = (x) => { yaz.dataset.kapali = x ? "1" : ""; yaz.disabled = x; };
  return { kok, yan, ver };
}
