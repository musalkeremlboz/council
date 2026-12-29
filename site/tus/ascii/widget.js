// ASCII widgets for a Notion page (an embed). ?w=saat | gezegen | ay | yil | geri-sayim&tarih=YYYY-AA-GG&ad=... | telefon&tarih=...&ad=...
// Everything is worked out in the visitor's browser: nothing is stored. Now and then the page asks whether there is a newer
// version of itself (tazele.js) and, for a clock that has a key, how the weather is (hava.js).
import { hava, havaBak } from "../hava.js";   // the site puts both folders of widgets in one

const GUN = 86400000;
const iki = (x) => String(x).padStart(2, "0");
const gunBasi = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate());

const RAKAM = { 0: "75557", 1: "26227", 2: "71747", 3: "71717", 4: "55711", 5: "74717", 6: "74757", 7: "71222", 8: "75757", 9: "75717" };

export function rakamlar(yazi, nokta = true) {
  const satir = (r) => [...yazi].map((c) => (c === ":" ? (nokta && (r === 1 || r === 3) ? "##" : "  ")
    : [4, 2, 1].map((b) => (RAKAM[c][r] & b ? "##" : "  ")).join(""))).join(" ");
  return [0, 1, 2, 3, 4].map(satir).join("\n");
}

export function cubuk(pay, n) {
  const k = Math.floor(pay * n + 0.001);
  return "[" + "#".repeat(k) + ".".repeat(n - k) + "]";
}

/** Whole days from now to a YYYY-MM-DD day, or null when it is not a real day. */
export function kalanGun(simdi, tarih) {
  const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(tarih || "");
  if (!m) return null;
  const hedef = new Date(+m[1], m[2] - 1, +m[3]);
  if (hedef.getMonth() !== m[2] - 1 || hedef.getDate() !== +m[3]) return null;
  return Math.round((hedef - gunBasi(simdi)) / GUN);
}

export function yil(simdi) {
  const bas = new Date(simdi.getFullYear(), 0, 1), son = new Date(simdi.getFullYear() + 1, 0, 1);
  return (simdi - bas) / (son - bas);
}

/** The Turkish ending after a percentage: %98'i, %99'u, %40'ı. */
export function ek(n) {
  if (n === 0 || n === 100) return n ? "ü" : "ı";
  return n % 10 ? ["", "i", "si", "ü", "ü", "i", "sı", "si", "i", "u"][n % 10] : ["", "u", "si", "u", "ı", "si", "ı", "i", "i", "ı"][n / 10];
}

/** A glint: a thin slanted band of lighter characters at column `yer`. */
export function isilti(yazi, yer) {
  return yazi.split("\n").map((s, j) => [...s].map((c, i) => ("#@%".includes(c) && i + j >= yer && i + j < yer + 3 ? "=" : c)).join("")).join("\n");
}

/** The drawing with a share of its characters thrown into disorder; spaces and lines stay where they are. */
export function karistir(yazi, pay, zar = Math.random) {
  return [...yazi].map((c) => (c.trim() && zar() < pay ? "#@%*+=-:."[Math.floor(zar() * 9)] : c)).join("");
}

const yildiz = (i, j, t) => {
  const h = Math.abs(Math.sin(i * 127.1 + j * 311.7) * 43758.5453) % 1;
  return h > 0.972 ? (Math.sin(t * 0.12 + h * 900) > 0.2 ? "*" : ".") : h > 0.94 ? "." : " ";
};

/** A drawing in the middle of a starry strip, en characters wide. */
export function gokyuzu(cizim, en, t) {
  const satirlar = cizim.split("\n"), gen = satirlar[0].length, sol = Math.max(0, Math.floor((en - gen) / 2));
  return satirlar.map((s, j) => Array.from({ length: Math.max(en, gen) }, (_, i) => {
    const c = s[i - sol] || " ";
    return c !== " " || Math.abs(i - sol - gen / 2) < gen / 2 + 2 ? c : yildiz(i, j, t);
  }).join("")).join("\n");
}

/** A shooting star over a drawing: it falls to (x, y) in 12 steps, then bursts. */
export function kayan(cizim, x, y, adim) {
  const izgara = cizim.split("\n").map((s) => [...s]);
  const koy = (i, j, c) => { if (izgara[j] && i >= 0 && i < izgara[j].length) izgara[j][i] = c; };
  if (adim <= 12) for (let k = 0; k < 9; k++) koy(x - (12 - adim) * 4 - k * 2, y - (12 - adim) - Math.round(k / 2), "@#*+=-:.."[k]);
  else for (let a = 0; a < 12; a++) koy(x + Math.round(Math.cos(a * Math.PI / 6) * (adim - 12) * 2), y + Math.round(Math.sin(a * Math.PI / 6) * (adim - 12)), adim < 15 ? "*" : ".");
  return izgara.map((s) => s.join("")).join("\n");
}

const EVRELER = ["Yeni ay", "Hilal", "İlk dördün", "Şişkin ay", "Dolunay", "Şişkin ay", "Son dördün", "Hilal"];

export function ay(simdi, t = 0) {
  const p = (((simdi.getTime() - Date.UTC(2000, 0, 6, 18, 14)) / GUN / 29.530588853) % 1 + 1) % 1, k = Math.cos(p * 2 * Math.PI);
  const satirlar = [];
  for (let j = 0; j < 9; j++) {
    let satir = "";
    for (let i = 0; i < 19; i++) {
      const x = (i - 9) / 9, y = (j - 4) / 4.4, e = 1 - y * y;
      if (x * x > e) { satir += " "; continue; }
      const sinir = k * Math.sqrt(e), aydinlik = p < 0.5 ? x > sinir : x < -sinir;
      satir += aydinlik ? "@#%#@%##@%"[(i * 7 + j * 3 + Math.floor(t / 6) * 7) % 10] : ".";
    }
    satirlar.push(satir);
  }
  return { cizim: satirlar.join("\n"), ad: EVRELER[Math.round(p * 8) % 8] };
}

/** A ringed planet among stars, filling en x boy characters. On a light page ink is shade, so the lit side is the sparse one. */
export function gezegen(t, en, boy, acik = false) {
  const S = " .:-=+*#%@", egim = -0.32, r0 = Math.max(3, Math.min(boy / 2.65, en / 11)), satirlar = [];
  for (let j = 0; j < boy; j++) {
    let satir = "";
    for (let i = 0; i < en; i++) {
      const x = (i - en / 2) / (r0 * 2.1), y = (j - (boy - 1) / 2) / r0, d = x * x + y * y;
      const u = x * Math.cos(egim) - y * Math.sin(egim), v = (x * Math.sin(egim) + y * Math.cos(egim)) / 0.27, r = Math.hypot(u, v);
      let c = yildiz(i, j, t);
      if (r > 1.25 && r < 2.45) c = " ";
      if (d < 1) {
        const z = Math.sqrt(1 - d), boylam = Math.atan2(x, z) + t * 0.05, isik = Math.max(0, x * -0.55 + y * -0.5 + z * 0.67);
        c = S[Math.max(1, Math.min(9, Math.round(((acik ? 1 - isik : isik) * 0.85 + 0.1 + Math.sin(boylam * 3 + Math.sin(y * 5) * 1.2) * 0.16) * 9)))];
      }
      const halka = (r > 1.4 && r < 1.8) || (r > 1.95 && r < 2.3);
      if (halka && (d >= 1 || v > 0)) c = r < 1.8 ? (Math.sin(Math.atan2(v, u) * 7 - t * 0.09) > 0 ? "=" : "+") : "-";
      satir += c;
    }
    satirlar.push(satir);
  }
  return satirlar.join("\n");
}

const buyuk = (yazi) => ["pre", yazi, "buyuk"], cizgi = (yazi) => ["pre", yazi], soz = (yazi) => ["p", yazi];

/** "Name ....... value", always n characters. */
export function satir(ad, deger, n = 30) {
  const a = [...ad].slice(0, n - deger.length - 5).join("");
  return `${a} ${".".repeat(n - [...a].length - deger.length - 2)} ${deger}`;
}

/** The parts of a widget at a moment: [tag, text, class].
 *  secim: tarih, ad; ters = the second text a click shows; oran = how far a click's move has come (1 = at rest); t = ticks. */
export function parcalar(w, simdi, secim = {}) {
  const { oran = 1, ters = false, t = 0, n: hane = 26 } = secim, uzun = { day: "numeric", month: "long", weekday: "long" };
  if (w === "ay") {
    const a = ay(oran < 1 ? new Date(+simdi + oran * 29.530588853 * GUN) : simdi, t);   // a click runs one whole cycle
    const dolunay = [...Array(31).keys()].find((g) => ay(new Date(+simdi + g * GUN)).ad === "Dolunay");
    return [buyuk(a.cizim), soz(ters && oran === 1 ? (dolunay ? `Dolunaya ${dolunay} gün` : "Bu gece dolunay") : a.ad)];
  }
  if (w === "yil") {
    const yuzde = Math.floor(yil(simdi) * oran * 100), yeni = kalanGun(simdi, `${simdi.getFullYear() + 1}-01-01`);
    return [cizgi(cubuk(yil(simdi) * oran, hane)), soz(ters && oran === 1 ? `Yeni yıla ${yeni} gün` : `${simdi.getFullYear()} yılının %${yuzde}'${ek(yuzde)} bitti`)];
  }
  if (w === "geri-sayim") {
    const n = kalanGun(simdi, secim.tarih), ad = (secim.ad || "").slice(0, 40);
    if (n === null) return [soz("Tarih yok: &tarih=2030-01-31")];
    const alt = ters ? new Date(`${secim.tarih}T12:00`).toLocaleDateString("tr-TR", uzun) : n > 0 ? "gün kaldı" : n === 0 ? "Bugün" : "Geçti";
    return [soz(ad), n > 0 ? buyuk(rakamlar(String(Math.round(n * oran)).padStart(iki(n).length, "0"))) : null, soz(alt)].filter((p) => p && p[1]);
  }
  const s = simdi.getSeconds(), gun = Math.round((gunBasi(simdi) - new Date(simdi.getFullYear(), 0, 1)) / GUN) + 1;
  const saat = [buyuk(rakamlar(`${iki(simdi.getHours())}:${iki(simdi.getMinutes())}`, s % 2 === 0)),
    cizgi(`${cubuk(s / 59, 14)} ${iki(s)}`),
    soz(ters ? `Yılın ${gun}. günü` : simdi.toLocaleDateString("tr-TR", uzun))];
  if (secim.hava?.yazi) saat.push(soz([secim.hava.yazi, secim.hava.yuruyus].filter(Boolean).join("\n")));
  if (w !== "telefon") return saat;
  const n = kalanGun(simdi, secim.tarih), satirlar = [satir("Yılın geçen kısmı", `%${Math.floor(yil(simdi) * 100)}`)];
  if (n !== null && n >= 0) satirlar.unshift(satir(secim.ad || "Kalan", n ? `${n} gün` : "bugün"));
  if (!ters) saat[2][1] += ` · ${ay(simdi).ad}`;
  return [...saat, ["pre", satirlar.join("\n"), "satirlar"]];   // clock, date, moon, countdown and year in one box
}

const SURE = { ay: 40, yil: 14, "geri-sayim": 14, saat: 10, telefon: 10 };   // ticks a click's move lasts; a tick is 100 ms

function baslat(kutu) {
  const secim = Object.fromEntries(new URLSearchParams(location.search)), durgun = matchMedia("(prefers-reduced-motion: reduce)");
  const koyu = matchMedia("(prefers-color-scheme: dark)");
  const w = ["saat", "gezegen", "ay", "yil", "geri-sayim", "telefon"].includes(secim.w) ? secim.w : "saat";
  let t = 0, donus = 0, hiz = 0, dokunus = -999, onceki = "", punto = 13, yildizlar = [];
  kutu.dataset.ad = w;

  function yaz(liste) {
    const yeni = JSON.stringify(liste);
    if (yeni === onceki) return;
    onceki = yeni;
    if (kutu.children.length === liste.length && liste.every(([etiket], i) => kutu.children[i].localName === etiket)) {
      liste.forEach(([, yazi], i) => { if (kutu.children[i].textContent !== yazi) kutu.children[i].textContent = yazi; });
      return;
    }
    kutu.replaceChildren(...liste.map(([etiket, yazi, sinif]) => {
      const e = document.createElement(etiket);
      e.textContent = yazi;
      if (sinif) e.className = sinif;
      return e;
    }));
  }
  const sutun = () => Math.floor((innerWidth - 8) / (punto * 0.6));
  function ciz() {
    if (w === "gezegen") {
      let cizim = gezegen(donus, Math.ceil(innerWidth / 7.8), Math.ceil(innerHeight / 13.65), !koyu.matches);
      for (const y of yildizlar) cizim = kayan(cizim, y.x, y.y, t - y.t);
      kutu.ariaLabel = "Yıldızların arasında dönen halkalı gezegen; dokununca yıldız kayar";
      return yaz([["pre", cizim]]);
    }
    const gecen = t - dokunus, canli = !durgun.matches, oran = canli && gecen < SURE[w] ? 1 - (1 - gecen / SURE[w]) ** 2 : 1;
    const liste = parcalar(w, new Date(), { ...secim, hava, oran: ["saat", "telefon"].includes(w) ? 1 : oran, ters: gecen < 50, t: canli ? t : 0, n: Math.min(72, sutun() - 2) });
    kutu.ariaLabel = liste.filter(([etiket, , sinif]) => etiket === "p" || sinif === "satirlar").map((p) => p[1]).join(" ") + (w === "geri-sayim" ? `: ${kalanGun(new Date(), secim.tarih)}` : "");
    for (const p of canli ? liste : []) {
      if (p[0] !== "pre" || p[2] === "satirlar") continue;
      if (oran < 1 && ["saat", "telefon"].includes(w)) p[1] = karistir(p[1], 1 - oran);
      else p[1] = isilti(p[1], w === "yil" ? (t * 1.5) % (sutun() + 20) : (t * 1.5) % 75);
    }
    if (w === "ay") liste[0][1] = gokyuzu(liste[0][1], sutun(), canli ? t : 0);
    yaz(liste);
  }
  function sigdir() {   // the text grows and shrinks with the box Notion gives it
    if (w === "ay" || w === "yil") punto = w === "yil" ? 13 : Math.max(6, Math.min(15, (innerHeight - 8) / 11.4));   // these two span the box
    ciz();
    if (w === "gezegen") return;
    if (w === "ay" || w === "yil") { kutu.style.fontSize = `${punto}px`; return; }
    kutu.style.fontSize = "10px";
    const ic = [...kutu.children], en = Math.max(...ic.map((e) => e.scrollWidth)), boy = ic.reduce((a, e) => a + e.offsetHeight, 8 * (ic.length - 1));
    kutu.style.fontSize = `${Math.max(6, Math.min(22, 10 * Math.min((innerWidth - 12) / en, (innerHeight - 12) / boy)))}px`;
  }
  const kaydir = (x, y) => yildizlar.push({ x: Math.round(x / 7.8), y: Math.round(y / 13.65), t });
  function dokun(e) {
    dokunus = t;
    if (w === "gezegen") { hiz = 12; if (!durgun.matches) kaydir(e.clientX || innerWidth / 3, e.clientY || innerHeight / 2); }
    ciz();
  }
  kutu.addEventListener("click", dokun);
  kutu.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); dokun(e); } });
  addEventListener("resize", sigdir);
  koyu.addEventListener("change", sigdir);
  document.fonts.ready.then(sigdir);
  import("../tazele.js").then((m) => m.tazele());
  sigdir();
  if (["saat", "telefon"].includes(w)) havaBak(sigdir);
  setInterval(() => {
    if (document.hidden) return;
    t++;
    if (!durgun.matches) { donus += 1 + hiz; hiz = hiz < 0.1 ? 0 : hiz * 0.92; }
    yildizlar = yildizlar.filter((y) => t - y.t < 18);
    if (w === "gezegen" && !durgun.matches && t % 70 === 20) kaydir(innerWidth * (0.15 + 0.7 * Math.random()), innerHeight * (0.3 + 0.5 * Math.random()));
    ciz();
  }, 100);
}

if (typeof document !== "undefined") baslat(document.getElementById("widget"));
