// cizim: SVG strings - mascots, paper, stage ring, ember ring, folder edges, booklet ring, emblem.
// Every dynamic value goes through kac() before it joins a string. Colours come from CSS classes and tokens only.
import { METIN, kac, sayiYazi, siraSozu } from "./metin.js";
import { f, pol, yay } from "./geometri.js";

const BAS_HARF = (s) => s.charAt(0).toLocaleUpperCase("tr") + s.slice(1);

// The mascot: Claude (dome and three whiskers), Gemini (four-point star), anything else (an open C with a bar on top).
// hal: yaz | tara | don | dusun | bekliyor | dur. Only "claude" and "gemini" are known families; every other string is "other".
export function maskotSvg(aile, hal, boy = 60) {
  const kol = hal === "bekliyor"
    ? '<path class="cizim" d="M46 41H57V21"/>'
    : hal === "dur" ? "" : '<g class="kol" style="transform-origin:58px 50px"><line class="cizim" x1="52" y1="27" x2="58.5" y2="50"/></g>';
  const arka = hal === "bekliyor" ? '<circle class="arka" cx="30" cy="38" r="18"/><rect class="arka" x="12" y="38" width="36" height="10"/>' : "";
  const dusun = hal === "dusun" ? `<path class="cizim dusun-c" d="${yay(50, 11, 6, -30, 270)}"/>` : "";
  const don = hal === "don" ? `<path class="don" d="${yay(56, 30, 5, -30, 270)}"/>` : "";
  let beden;
  if (aile === "claude") {
    beden = `${arka}<circle class="cizim" cx="30" cy="38" r="16" clip-path="url(#kubbe-kes)"/>
      <line class="cizim" x1="30" y1="15" x2="30" y2="7"/><line class="cizim" x1="17.4" y1="20" x2="12.8" y2="13.4"/><line class="cizim" x1="42.6" y1="20" x2="47.2" y2="13.4"/>
      <circle class="goz" cx="25.5" cy="36" r="2.6"/><circle class="goz" cx="36.5" cy="36" r="2.6"/>`;
  } else if (aile === "gemini") {
    beden = `${arka}<path class="cizim" d="M30 12A22 22 0 0 0 52 34A22 22 0 0 0 30 56A22 22 0 0 0 8 34A22 22 0 0 0 30 12Z" stroke-linejoin="bevel"/>
      <circle class="goz" cx="26.5" cy="34" r="2.3"/><circle class="goz" cx="33.5" cy="34" r="2.3"/>`;
  } else {
    beden = `${arka}<path class="cizim" d="${yay(30, 38, 16, -22.5, 292.5)}"/>
      <line class="cizim" x1="30" y1="14" x2="30" y2="7"/>
      <circle class="goz" cx="25.5" cy="38" r="2.6"/><circle class="goz" cx="34.5" cy="38" r="2.6"/>`;
  }
  if (hal === "dur") {
    beden = beden.replace(/<circle class="goz" cx="([\d.]+)" cy="([\d.]+)" r="([\d.]+)"\/>/g,
      (_, x, y, r) => `<line class="cizim goz-kapali" x1="${+x - +r}" y1="${y}" x2="${+x + +r}" y2="${y}"/>`);
  }
  const olcu = Number.isFinite(boy) ? f(boy) : 60;
  const yar = olcu < 60 ? " maskot--yar" : "";
  return `<svg class="maskot${yar}" viewBox="0 0 64 64" style="inline-size:${olcu}px;block-size:${olcu}px" aria-hidden="true">${beden}${kol}${dusun}${don}</svg>`;
}

// A paper with four waves; `yazili` of them are written. soluk: all four faint (a paper being read). mercek: the lens.
export function kagitSvg(yazili, { soluk = false, mercek = false } = {}) {
  let d = "";
  for (let i = 0; i < 4; i++) {
    const y = 20 + i * 10;
    const sinif = soluk ? "d soluk" : i < yazili ? "d yazili" : "d";
    d += `<path class="${sinif}" pathLength="1" d="M7 ${y}a4 4 0 0 1 8 0a4 4 0 0 0 8 0a4 4 0 0 1 8 0a3.5 3.5 0 0 0 7 0"/>`;
  }
  const m = mercek
    ? '<g class="mercek"><g transform="translate(24 28)" fill="none" stroke="var(--murekkep)" stroke-width="3"><path d="M7.07 -7.07A10 10 0 1 1 -7.07 -7.07"/><line x1="7.5" y1="7.5" x2="15" y2="15"/></g></g>'
    : "";
  return `<svg viewBox="0 0 44 58" aria-hidden="true"><path class="yaprak-p" d="M0 0H32L44 12V58H0Z"/><path class="kenar-p" d="M.5 .5H31.8L43.5 12.2V57.5H.5Z"/>${d}${m}</svg>`;
}

// The seat's stage ring. parcalar: [{a0, a1, durum: bitti|simdi|sirada}] from the model, or null for a calm closed ring.
export function asamaSvg(parcalar, etiket = "") {
  const ad = etiket ? ` role="img" aria-label="${kac(etiket)}"` : ' aria-hidden="true"';
  let s;
  if (!parcalar) s = '<circle class="sakin-p" r="26"/>';
  else {
    const sinif = { bitti: "bitti-p", simdi: "simdi-p", sirada: "gelecek-p" };
    s = parcalar.map((p) => `<path class="${sinif[p.durum] ?? "gelecek-p"}" d="${yay(0, 0, 26, p.a0, p.a1)}"/>`).join("");
  }
  return `<svg class="asama" viewBox="-36 -36 72 72"${ad}>${s}</svg>`;
}

// The paper edges that peek out above a folder; n = min(4, ceil(papers / 4)).
export function kagitlarSvg(n) {
  const adet = Math.max(0, Math.min(4, Math.floor(n) || 0));
  let s = "";
  for (let i = adet - 1; i >= 0; i--) s += `<path d="M${i * 12 + 0.5} 12V.5H${i * 12 + 26.5}V12"/>`;
  return `<svg class="klasor__kagitlar" viewBox="0 0 72 12" aria-hidden="true">${s}</svg>`;
}

// The inside of the centre ring (viewBox -44 -44 88 88): an open ring turned towards its seat. "kor" is the one ember; "cizgi" is the calm one.
export function korHalka(aci, renk) {
  const boya = renk === "kor" ? "var(--kor)" : "var(--cizgi)";
  return `<path d="${yay(0, 0, 30, aci + 17, aci + 343)}" fill="none" stroke="${boya}" stroke-width="9"/><circle r="5" fill="${boya}"/>`;
}

function satirlaraBol(ad) {
  const s = String(ad);
  if (s.length <= 12 || !s.includes(" ")) return [s];
  const orta = s.length / 2;
  let en = -1;
  for (let i = 0; i < s.length; i++) if (s[i] === " " && (en < 0 || Math.abs(i - orta) < Math.abs(en - orta))) en = i;
  return [s.slice(0, en), s.slice(en + 1)];
}

// The booklet's big ring with the stage names around it. asamalar: [{ad, durum: bitti|simdi|sirada}].
export function yolSvg(asamalar) {
  const n = asamalar?.length ?? 0;
  if (!n) return "";
  const dil = 360 / n;
  const bos = n === 1 ? 0 : 6;
  let yollar = "";
  let yazilar = "";
  let [x0, x1, y0, y1] = [-100, 100, -76, 76];
  asamalar.forEach((a, i) => {
    const a0 = -90 + i * dil + bos / 2;
    const a1 = a0 + dil - bos - (n === 1 ? 0.01 : 0);
    const sinif = a.durum === "bitti" ? "bitti-p" : a.durum === "simdi" ? "simdi-p" : "gelecek-p";
    yollar += `<path class="${sinif}" d="${yay(0, 0, 64, a0, a1)}"/>`;
    const [lx, ly] = pol(0, 0, 88, (a0 + a1) / 2);
    const hiza = Math.abs(lx) < 10 ? "middle" : lx > 0 ? "start" : "end";
    const satirlar = satirlaraBol(a.ad);
    const simdi = a.durum === "simdi";
    const ilkY = (ly < -40 ? ly + 4 - 16 * (satirlar.length - 1) : ly + 4) + (simdi ? 4 : 0);
    const tspan = satirlar.map((t, j) => (j ? `<tspan x="${f(lx)}" dy="16">${kac(t)}</tspan>` : kac(t))).join("");
    yazilar += `<text${simdi ? ' class="simdi"' : ""} x="${f(lx)}" y="${f(ilkY)}" text-anchor="${hiza}">${tspan}</text>`;
    let sonY = ilkY + 16 * (satirlar.length - 1);
    if (simdi) {
      sonY += 18;
      yazilar += `<text class="mono" x="${f(lx)}" y="${f(sonY)}" text-anchor="${hiza}">${kac(METIN.masa.buradayiz)}</text>`;
    }
    const gen = Math.max(...satirlar.map((t) => t.length), simdi ? METIN.masa.buradayiz.length : 0) * 7;
    const [sol, sag] = hiza === "middle" ? [lx - gen / 2, lx + gen / 2] : hiza === "start" ? [lx, lx + gen] : [lx - gen, lx];
    x0 = Math.min(x0, sol - 8);
    x1 = Math.max(x1, sag + 8);
    y0 = Math.min(y0, ilkY - 16);
    y1 = Math.max(y1, sonY + 10);
  });
  const durumSozu = { bitti: METIN.masa.bitti, simdi: METIN.masa.buradayiz, sirada: "" };
  const etiket = `${BAS_HARF(sayiYazi(n))} ${METIN.masa.adim}: ${asamalar.map((a) => (durumSozu[a.durum] ? `${a.ad} ${durumSozu[a.durum]}` : a.ad)).join(", ")}`;
  return `<svg class="yol" viewBox="${f(x0)} ${f(y0)} ${f(x1 - x0)} ${f(y1 - y0)}" role="img" aria-label="${kac(etiket)}">${yollar}${yazilar}</svg>`;
}

// The header emblem (the council C with the wave). Used for the app icon too, so it takes the class it should carry.
export function amblemSvg(sinif = "ust__amblem") {
  return `<svg class="${kac(sinif)}" viewBox="14 14 372 372" role="img" aria-label="COUNCIL">
    <defs><mask id="amblem-kesik" maskUnits="userSpaceOnUse" x="0" y="0" width="400" height="400"><rect width="400" height="400" fill="#fff"/><path transform="translate(200 200)" d="M-56 0A56 56 0 0 1 56 0A56 56 0 0 0 168 0" fill="none" stroke="#000" stroke-width="48"/></mask></defs>
    <g fill="none" stroke="currentColor" stroke-width="28"><circle cx="200" cy="200" r="112" mask="url(#amblem-kesik)"/><path transform="translate(200 200) rotate(45)" d="M168 0A168 168 0 1 1 0 -168"/><path transform="translate(200 200)" d="M-56 0A56 56 0 0 1 56 0A56 56 0 0 0 168 0"/></g>
  </svg>`;
}

// "Yedi adımın dördüncüsü: <ad>" for a seat's ring.
export function asamaEtiketi(parcalar, ad) {
  const i = parcalar.findIndex((p) => p.durum === "simdi");
  return `${BAS_HARF(sayiYazi(parcalar.length))} ${METIN.masa.adimin} ${siraSozu(i + 1)}: ${ad}`;
}
