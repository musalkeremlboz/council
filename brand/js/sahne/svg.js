// SVG helpers of the scenes: build an element, write only what changed, and the lines of a ring label.

const NS = "http://www.w3.org/2000/svg";

// Bir SVG öğesi kurar, niteliklerini yazar ve `ust`e ekler.
export function oge(ad, at, ust) {
  const e = document.createElementNS(NS, ad);
  for (const k in at) e.setAttribute(k, at[k]);
  return ust.appendChild(e);
}

// DOM'a yalnız değişen değer yazılır.
export function yaz(e, k, v) {
  const s = e.__s || (e.__s = {});
  if (s[k] === v) return;
  s[k] = v;
  if (v === null) e.removeAttribute(k); else e.setAttribute(k, v);
}

// Uzun bir ad ortasına en yakın boşluktan ikiye bölünür; boşluğu yoksa tek parça kalır.
export function ikiyeBol(ad) {
  let k = -1;
  for (let i = 0; i < ad.length; i++) {
    if (ad[i] === " " && Math.abs(i - ad.length / 2) < Math.abs(k - ad.length / 2)) k = i;
  }
  return k < 0 ? [ad] : [ad.slice(0, k), ad.slice(k + 1)];
}

// Görüş alanına (sol–sag) sığmayan etiketin adını (`ad`, bir <text>) iki satıra böler: satırlar aynı x'te,
// ilki y'de, aralıkları lh. Bölündüyse true döner; sığan ya da bölünemeyen ad olduğu gibi kalır.
export function ikiSatir(grp, ad, soz, x, y, lh, sol, sag) {
  const k = grp.getBBox();
  const satirlar = k.x < sol || k.x + k.width > sag ? ikiyeBol(soz) : [];
  if (satirlar.length < 2) return false;
  ad.textContent = "";
  satirlar.forEach((s, j) => { oge("tspan", { x, y: Math.round((y + j * lh) * 100) / 100 }, ad).textContent = s; });
  return true;
}
