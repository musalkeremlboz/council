// COUNCIL ana sayfası, uzayın hesabı: vektörler, cisimlerin düzeni ve kaydırmaya bağlı kamera. Tarayıcıya dokunmaz
// (tests/js/site.test.mjs doğrudan çalıştırır). Çizim yorunge-cizim.js içinde, sayfa yorunge.js içinde.

export const {
  sin,
  cos,
  tan,
  abs,
  min,
  max,
  PI,
  sqrt,
  exp,
  log,
  hypot,
  floor
} = Math;
export const D = PI / 180;
export const kis = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x,
  mix = (a, b, t) => a + (b - a) * t,
  yum = (a, b, x) => {
    x = kis((x - a) / (b - a));
    return x * x * (3 - 2 * x)
  },
  yum5 = x => {
    x = kis(x);
    return x * x * x * (x * (6 * x - 15) + 10)
  };
// vektörler: t topla, c çıkar, k kat, n birim, i iç çarpım, x çapraz çarpım, m ara değer
export const V = {
  t: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]],
  c: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]],
  k: (a, s) => [a[0] * s, a[1] * s, a[2] * s],
  n: a => V.k(a, 1 / hypot(...a)),
  i: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  x: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
  m: (a, b, t) => [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)]
};
let toh = 7; // tekrarlanabilir rastgele sayı
export const tohumla = () => {
  toh = 7
};
export const rs = () => {
  toh = (toh * 1664525 + 1013904223) >>> 0;
  return toh / 4294967296
};


/* ---------- sahne düzeni ---------- */
// 0 yıldız 1 dünya 2 uydu 3 gaz devi 4 yeni gezegen
let AZ0 = -130; // sistem görünüşü, gaz devinden geri çekilen bakışla aynı doğrultuda kurulur: yolculuk kesilmez
const don = ([x, y, z], a = AZ0 * D) => [x * cos(a) + z * sin(a), y, -x * sin(a) + z * cos(a)];
export const kutuplu = (r, a, y = 0) => don([r * sin(a * D), y, r * cos(a * D)]);

function duzenler(dik, yat) {
  const E = [62, 0, 0],
    G = dik ? [-13, 30, 138] : [2, -12.5, 141],
    N0 = [0, -40, 420],
    YN = don(dik ? [0, 19.4, 6] : yat ? [0, 25, 9.6] : [0, 21.6, 8.2]);
  return [{
      p: [
        [0, 0, 0], E, [62 - 3.2, 1.25, 7.6], G, N0
      ],
      r: [1.35, 1, .27, 5, 1]
    },
    dik ? {
      p: [
        [0, 0, 0], kutuplu(13.6, 33), kutuplu(20, -38, .5), kutuplu(23, 191), N0
      ],
      r: [2.7, 1.4, .7, 3, 1]
    } :
    {
      p: [
        [0, 0, 0], kutuplu(14, 38), kutuplu(20, -18, .5), yat ? kutuplu(33, 143) : kutuplu(25, 146), N0
      ],
      r: [2.8, 1.6, .75, yat ? 2.7 : 3.7, 1]
    },
    ...[0, 1].map(q => dik ? {
        p: [
          [0, 0, 0], don([-6.0, -2.6, -1]), don([0, 0, 36]), don(q ? [34, -6, -9] : [6.0, 4.6, -3]), YN
        ],
        r: [2.7, 1.15, 1, 1.8, 1]
      } :
      {
        p: [
          [0, 0, 0], don([-6.8, -.4, 9]), don([0, 0, 36]), don(q ? [42, -6, -9] : [13.5, .6, -3]), YN
        ],
        r: [3, 1.35, 1, 3.5, 1]
      })
  ];
}
// halkalı gezegenin eğik ekseni
export const HE = V.n([.10, 1, -.14]);

function anahtarlar(dik, yat, dog, gokY) { // s: kaydırma yeri, a: bağlı cisim, th/ph derece, d yarıçap cinsinden, y: ekrandaki yer
  const u = dog;
  return [{
    s: 0,
    z: 0,
    a: 1,
    ufuk: 1,
    th: mix(dik ? 123.6 : 123.2, dik ? 114 : 116.4, u),
    ph: 0,
    d: mix(1.10, 1.20, u),
    y: [dik ? .48 : .56, dik ? -.46 : yat ? -.66 : mix(-.50, -.47, u)],
    fov: dik ? 52 : 42,
    poz: mix(1.15, .62, yum(.25, 1, u)),
    sk: mix(.85, .22, yum(.3, 1, u)),
    g: 150,
    kor: .05
  }, {
    s: .4,
    z: 0,
    a: 1,
    ufuk: 1,
    th: 95,
    ph: 2,
    d: 1.32,
    y: [dik ? 1.0 : .98, dik ? -.45 : -.62],
    fov: dik ? 52 : 42,
    poz: .72,
    sk: .2,
    g: 150,
    kor: .05
  }, {
    s: 1,
    z: 0,
    a: 1,
    th: 74,
    ph: dik ? 16 : 9,
    d: dik ? 2.55 : 2.02,
    y: dik ? [.12, .94] : yat ? [.74, -.42] : [.60, -.42],
    fov: dik ? 48 : 42,
    yuk: [.25, 1, .12],
    poz: .86,
    sk: .16,
    g: 150,
    kor: .05
  }, {
    s: 1.6,
    z: 0,
    a: 3,
    th: 196.6,
    ph: 0,
    d: dik ? 6.4 : 4.3,
    y: dik ? [-.42, -.40] : [-.72, -.02],
    fov: 42,
    yuk: HE,
    dv: 30,
    poz: .95,
    sk: .42,
    g: 110,
    kor: .05
  }, {
    s: 2,
    z: 0,
    a: 3,
    th: 58,
    ph: dik ? 36 : 14,
    d: dik ? 5.4 : 3.7,
    y: dik ? [-.05, -.60] : [-.78, -.04],
    fov: 42,
    yuk: HE,
    dv: 26,
    poz: .74,
    sk: .26,
    g: 150,
    kor: .05
  }, {
    s: 3,
    z: 1,
    a: 0,
    th: AZ0,
    ph: dik ? 34 : 24,
    d: dik ? 25 : 17.5,
    y: dik ? [.0, gokY] : [.24, .06],
    fov: dik ? 46 : 36,
    yuk: [.06, 1, 0],
    poz: .90,
    sk: .42,
    g: 2.3,
    kor: 1
  }, {
    s: 4,
    z: 2,
    a: 2,
    ufuk: 1,
    th: 180,
    ph: dik ? 70 : 73,
    d: 1.22,
    y: dik ? [.0, -.60] : [.22, -.58],
    fov: dik ? 54 : 46,
    poz: .90,
    sk: .36,
    g: 2.3,
    kor: 1
  }, {
    s: 5,
    z: 3,
    a: 4,
    yn: 3,
    d: dik ? 2.6 : 2.1,
    y: dik ? [.0, 1.2] : [0, yat ? 1.92 : 1.60],
    fov: dik ? 48 : 42,
    yuk: [0, 1, 0],
    poz: .86,
    sk: .34,
    g: 2.3,
    kor: 1
  }];
}

function yonel(k, h, yk, oran) {
  const ty = tan(k.fov * D / 2),
    tx = ty * oran;
  let r = V.n(V.x(h, yk)),
    u = V.x(r, h);
  if (k.dv) {
    const c = cos(k.dv * D),
      s = sin(k.dv * D);
    [r, u] = [V.t(V.k(r, c), V.k(u, s)), V.t(V.k(u, c), V.k(r, -s))]
  }
  // hedefi ekrandaki yerine taşı
  const v = V.n([k.y[0] * tx, k.y[1] * ty, 1]),
    w = [v[1], -v[0], 0],
    cc = v[2],
    q = 1 / (1 + cc);
  const Q = [
    [1 - w[1] * w[1] * q, w[0] * w[1] * q, w[1]],
    [w[0] * w[1] * q, 1 - w[0] * w[0] * q, -w[0]],
    [-w[1], w[0], cc]
  ]; // v -> z
  const kol = i => V.t(V.t(V.k(r, Q[0][i]), V.k(u, Q[1][i])), V.k(h, Q[2][i]));
  return kuat(kol(0), kol(1), V.k(kol(2), -1))
}

function kamera(k, cis, oran, sv) {
  const c = cis.p[k.a],
    R = cis.r[k.a],
    a = k.a ? V.n(V.k(c, -1)) : [0, 0, 1],
    Y = [0, 1, 0],
    b = V.n(V.x(Y, a)),
    th = (k.th + sv[0]) * D,
    ph = (k.ph + sv[1]) * D;
  let n = V.n(V.t(V.k(V.t(V.k(a, cos(th)), V.k(b, sin(th))), cos(ph)), V.k(Y, sin(ph))));
  if (k.yn !== undefined) {
    const e = k.yn * D + sv[1] * D;
    n = don([sin(sv[0] * D) * cos(e), sin(e), cos(sv[0] * D) * cos(e)])
  }
  const poz = V.t(c, V.k(n, k.d * R));
  let h, yk = k.yuk || Y;
  if (k.ufuk) {
    const f = V.n(V.c(a, V.k(n, V.i(a, n)))),
      g = Math.acos(1 / k.d);
    h = V.c(V.k(f, cos(g)), V.k(n, sin(g)));
    yk = n
  } else h = V.k(n, -1);
  return {
    poz,
    q: yonel(k, h, yk, oran),
    n,
    a: k.a,
    d: k.d * R
  }
}

function kuat(x, y, z) {
  const m00 = x[0],
    m11 = y[1],
    m22 = z[2],
    t = m00 + m11 + m22;
  let q;
  if (t > 0) {
    const s = sqrt(t + 1) * 2;
    q = [(y[2] - z[1]) / s, (z[0] - x[2]) / s, (x[1] - y[0]) / s, s / 4]
  } else if (m00 > m11 && m00 > m22) {
    const s = sqrt(1 + m00 - m11 - m22) * 2;
    q = [s / 4, (y[0] + x[1]) / s, (z[0] + x[2]) / s, (y[2] - z[1]) / s]
  } else if (m11 > m22) {
    const s = sqrt(1 + m11 - m00 - m22) * 2;
    q = [(y[0] + x[1]) / s, s / 4, (z[1] + y[2]) / s, (z[0] - x[2]) / s]
  } else {
    const s = sqrt(1 + m22 - m00 - m11) * 2;
    q = [(z[0] + x[2]) / s, (z[1] + y[2]) / s, s / 4, (x[1] - y[0]) / s]
  }
  return q
}

function kmat([x, y, z, w]) {
  return [
    [1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w)],
    [2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)],
    [-2 * (x * z + y * w), -2 * (y * z - x * w), -(1 - 2 * (x * x + y * y))]
  ]
} // sağ, yukarı, ileri
function slerp(a, b, t) {
  let c = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3];
  if (c < 0) {
    b = b.map(x => -x);
    c = -c
  }
  if (c > .9995) {
    const q = a.map((x, i) => mix(x, b[i], t)),
      l = hypot(...q);
    return q.map(x => x / l)
  }
  const o = Math.acos(c),
    s = sin(o);
  return a.map((x, i) => (x * sin((1 - t) * o) + b[i] * sin(t * o)) / s)
}

function vslerp(a, b, t) {
  const c = kis(V.i(a, b), -1, 1),
    o = Math.acos(c);
  if (o < 1e-4) return a;
  const s = sin(o);
  return V.t(V.k(a, sin((1 - t) * o) / s), V.k(b, sin(t * o) / s))
}

// kaydırma yerinden (0..5) bütün sahne: cisimlerin yeri, kamera, pozlama
export function kur(s, dog, sv, gen, yuk) {
  const oran = gen / yuk,
    dik = oran < 1,
    yat = yuk < 480 && !dik;
  AZ0 = dik ? -116 : -130;
  const DZ = duzenler(dik, yat),
    K = anahtarlar(dik, yat, dog, mix(-.12, .02, kis((yuk - 760) / 190, 0, 1)));   // telefonda gökyüzü aşağı iner, yazıya yer kalır
  let i = 0;
  while (i < K.length - 2 && s > K[i + 1].s) i++;
  const A = K[i],
    B = K[i + 1];
  const a0 = A.s + (A.s % 1 ? .0 : .20),
    b0 = B.s - (B.s % 1 ? 0 : .20),
    x = kis((s - a0) / (b0 - a0)),
    w = yum(0, 1, x);
  const m = A.z === B.z ? 0 : yum5(kis(x * 1.15 - .08)),
    da = DZ[A.z],
    db = DZ[B.z],
    cis = {
      p: da.p.map((p, j) => V.m(p, db.p[j], m)),
      r: da.r.map((p, j) => mix(p, db.r[j], m))
    };
  // sahne içi ağır sürüklenme
  const ic = j => (s - j.s) * 5;
  const sb = A.s === 2,
    ka = kamera({
      ...A,
      th: A.th - ic(A)
    }, sb ? da : cis, oran, sv),
    kb = kamera({
      ...B,
      th: B.th - ic(B),
      ...(B.yn !== undefined ? {
        yn: B.yn - ic(B) * 9
      } : {})
    }, sb ? db : cis, oran, sv);
  let poz, bw = null;
  if (ka.a === kb.a) poz = V.t(cis.p[ka.a], V.k(vslerp(ka.n, kb.n, w), exp(mix(log(ka.d), log(kb.d), w))));
  else {
    const L = hypot(...V.c(kb.poz, ka.poz)),
      E = (x, d) => {
        const k = log(max(L / 2 / d, 1.5));
        return (exp(k * x) - 1) / (exp(k) - 1)
      };
    const y = yum(0, 1, x),
      g = y < .5 ? .5 * E(y * 2, ka.d * .35) : 1 - .5 * E((1 - y) * 2, kb.d * .35);
    poz = V.m(ka.poz, kb.poz, A.s === 2 ? m : g);
    if (A.s === 2) {
      const u = hypot(...V.c(da.p[3], ka.poz)),
        v = hypot(...V.c(db.p[3], kb.poz));
      bw = m * v / ((1 - m) * u + m * v)
    }
  }
  const ya = bw !== null ? bw : B.s === 1.6 ? yum(.25, 1, x) : yum(.05, .95, x);
  const M = kmat(slerp(ka.q, kb.q, ya)),
    fov = mix(A.fov, B.fov, w) * D / 2,
    ty = tan(fov);
  const al = k => mix(A[k], B[k], w);
  return {
    cis,
    poz,
    M,
    tan: [ty * oran, ty],
    pozlama: al('poz'),
    sk: al('sk'),
    guc: exp(mix(log(A.g), log(B.g), w)),
    kor: al('kor'),
    w,
    x,
    dik,
    yat,
    s
  }
}
/* gezegenlerin dönüşü: yama bölgesi ekrana baksın */
export const satir = (X, Y, Z, x, y, z) => { // yerel = dünya eksenleri: X->x, Y->y, Z->z ; GLSL sütun sırası
  const m = [];
  for (let c = 0; c < 3; c++)
    for (let r = 0; r < 3; r++) m.push(x[r] * X[c] + y[r] * Y[c] + z[r] * Z[c]);
  return m
};
export function donme(merkez, isik, th, ph, burgu, yama) {
  const Y = [0, 1, 0],
    b = V.n(V.x(Y, isik)),
    n = V.t(V.k(V.t(V.k(isik, cos(th * D)), V.k(b, sin(th * D))), cos(ph * D)), V.k(Y, sin(ph * D)));
  const e = V.n(V.x(Y, n)),
    k = V.x(n, e),
    c = cos(burgu * D),
    s = sin(burgu * D),
    U = V.t(V.k(e, c), V.k(k, s)),
    W = V.t(V.k(e, -s), V.k(k, c));
  return satir(n, U, W, yama.C, yama.U, yama.V)
}

export const yumDog = x => {
  x = kis(x);
  return x < 1 ? mix(yum5(x), 1 - Math.pow(1 - x, 2.4), .45) : 1
};
