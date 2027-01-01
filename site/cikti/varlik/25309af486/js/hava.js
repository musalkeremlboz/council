// The weather where the owner lives, for the clock. It is asked of COUNCIL with the key at the end of this page's own address;
// a clock without a key asks nothing and stays a clock.
const SOZ = { 0: "açık", 1: "az bulutlu", 2: "parçalı bulutlu", 3: "bulutlu", 45: "sisli", 48: "sisli", 51: "çiseliyor", 53: "çiseliyor", 55: "çiseliyor", 56: "çiseliyor", 57: "çiseliyor", 61: "hafif yağmurlu", 63: "yağmurlu", 65: "çok yağmurlu", 66: "yağmurlu", 67: "yağmurlu", 71: "hafif karlı", 73: "karlı", 75: "çok karlı", 77: "karlı", 80: "sağanak", 81: "sağanak", 82: "sağanak", 85: "kar yağışlı", 86: "kar yağışlı", 95: "fırtınalı", 96: "dolu yağıyor", 99: "dolu yağıyor" };

/** "7°, yağmurlu", or nothing when the answer is not one. */
export function havaYazi(c) {
  if (typeof c?.now !== "number") return "";
  return [`${c.now}°`, SOZ[c.code]].filter(Boolean).join(", ");
}
/** The hour of the day that suits a walk best, while there still is one. */
export const yuruyusYazi = (c) => (/^\d\d:00$/.test(c?.walk || "") ? `Yürüyüş ${c.walk}` : "");

export const hava = { yazi: "", yuruyus: "" };

/** Asks now and every half hour, and calls `ciz` when what it says has changed. */
export function havaBak(ciz) {
  const k = /^#k=([A-Za-z0-9_-]{1,100})$/.exec(location.hash)?.[1];
  if (!k) return;
  let kez = 0;
  async function sor() {
    if (document.hidden) return;
    try {
      const r = await fetch("/api/panel/weather", { cache: "no-store", credentials: "omit", headers: { Authorization: `Panel ${k}` }, signal: AbortSignal.timeout(20000) });
      const c = r.ok ? (await r.json()).state : null, yazi = havaYazi(c), yuruyus = yuruyusYazi(c);
      if (r.ok && !yazi && kez++ < 4) return setTimeout(sor, 6000);   // the first answer is still on its way to COUNCIL
      if (yazi && (yazi !== hava.yazi || yuruyus !== hava.yuruyus)) { Object.assign(hava, { yazi, yuruyus }); ciz(); }
    } catch { /* no connection: the clock goes on, and the next round asks again */ }
  }
  sor();
  setInterval(sor, 1800000);
  document.addEventListener("visibilitychange", () => { if (!hava.yazi) sor(); });
}
