// uygulama: the desktop app - icon, window options, install button.
// No permissions are asked; these calls only shape the window the app already has.
import { METIN } from "./metin.js";

// The same object on every load, or the page reloads forever. backgroundColor is the dark "zemin".
// Colour values are written out here: the window options and a canvas cannot read CSS variables.
// dragHeight: the strip at the top that drags the window takes every click in it, so it stays as thin as the
// traffic lights and pano.css (--serit) keeps every button below it.
export const PENCERE = Object.freeze({ titleBarStyle: "hiddenInset", dragHeight: 28, backgroundColor: "#111416", width: 1280, height: 800, minWidth: 390, minHeight: 600 });

const KENAR = 256;

// The emblem on a 256 px canvas: ink on the dark ground, the inner ring in ember (as in the app icon of the brand).
export function amblemPng() {
  const tuval = document.createElement("canvas");
  tuval.width = KENAR;
  tuval.height = KENAR;
  const g = tuval.getContext("2d");
  g.fillStyle = PENCERE.backgroundColor;
  g.fillRect(0, 0, KENAR, KENAR);
  const olcek = (KENAR * 0.7) / 372;
  const yerlestir = (c) => {
    c.translate(KENAR / 2, KENAR / 2);
    c.scale(olcek, olcek);
    c.translate(-200, -200);
    c.lineWidth = 28;
    c.lineCap = "butt";
  };
  const dalga = () => {
    const y = new Path2D();
    y.moveTo(144, 200);
    y.arc(200, 200, 56, Math.PI, 0, false);
    y.arc(312, 200, 56, Math.PI, 0, true);
    return y;
  };
  // inner ring with the wave cut out of it, drawn on its own layer
  const katman = document.createElement("canvas");
  katman.width = KENAR;
  katman.height = KENAR;
  const k = katman.getContext("2d");
  k.save();
  yerlestir(k);
  k.strokeStyle = "#E8421F";
  k.beginPath();
  k.arc(200, 200, 112, 0, Math.PI * 2);
  k.stroke();
  k.globalCompositeOperation = "destination-out";
  k.lineWidth = 48;
  k.stroke(dalga());
  k.restore();
  g.drawImage(katman, 0, 0);
  g.save();
  yerlestir(g);
  g.strokeStyle = "#F4F5F3";
  g.beginPath();
  g.arc(200, 200, 168, Math.PI / 4, Math.PI * 1.75);
  g.stroke();
  g.stroke(dalga());
  g.restore();
  return tuval.toDataURL("image/png");
}

// Inside the app window: icon and window options, once. Elsewhere: the install / open button, only when it can work.
// `ek` lets tests replace the two things that need a browser.
export async function uygulamaKur(desktop, dugme, ek = {}) {
  const png = ek.png ?? amblemPng;
  const sinif = ek.sinif ?? (() => document.documentElement.classList.add("uygulama"));
  if (desktop?.app?.dock) {
    try { await desktop.app.dock.setIcon(png()); } catch { /* the icon is polish */ }
    try { await desktop.window?.setOptions(PENCERE); } catch { /* the window keeps its defaults */ }
    try { sinif(); } catch { /* nothing */ }
    return;
  }
  const kur = desktop?.install;
  if (!kur) return;
  let durum = null;
  try { durum = await kur.state(); } catch { return; }
  if (durum === "available") {
    dugme.textContent = METIN.uygulama.kur;
    dugme.addEventListener("click", async () => { try { await kur.request(); } catch { /* the owner said no or it is gone */ } });
    dugme.hidden = false;
  } else if (durum === "installed" && typeof kur.open === "function") {
    dugme.textContent = METIN.uygulama.ac;
    dugme.addEventListener("click", async () => { try { await kur.open(); } catch { /* nothing to open */ } });
    dugme.hidden = false;
  }
}
