// COUNCIL ana sayfası, uzayın çizimi: WebGL2 ile gerçek zamanlı 3B sahne, sonra her hücresi bir klavye karakterine çevrilir.
// Sayfadan yalnız `girdi` aracılığıyla haber alır (yorunge.js doldurur). Gölgelendiriciler sablon/golge/*.glsl;
// build.py onları golgeler.js olarak yayın klasörüne yazar.
import { GOLGE } from "./golgeler.js";
import { sin, cos, tan, abs, min, max, PI, sqrt, exp, log, hypot, floor, D, kis, mix, yum, V, rs, tohumla, HE, donme, satir } from "./yorunge-hesap.js";

export const AZ = matchMedia("(prefers-reduced-motion:reduce)").matches;

// Sayfanın her karede verdiği bilgiler
export const girdi = {
  hucre: 0,                 // karakter hücresinin genişliği (px); 0: ekrana göre
  dogum: 0,                 // güneş ne kadar doğdu (0..1)
  acilis: 0,                // sayfa açılırken karakterlerin belirmesi (0..1)
  isik: null,               // yıldızın ve gezegenlerin ışığı
  fare: [-99, -99],
  fareAcik: 0,
  gece: () => true,         // cümle henüz söylenmedi mi
  cumle: () => "",          // söylenen cümle
  taslak: () => "",         // ufka yazılacak yazı (gece: yazılmakta olan)
  yildiz: () => "",         // yıldızın içindeki yazı
  harfler: () => "",        // ekranda geçebilecek bütün harfler
  bloklar: () => [],        // metin kutuları [sol, üst, sağ, alt, görünürlük]: altlarındaki karakterler boşalır
  notlar: () => null,       // notların ışıkları
};

/* ---------- WebGL kurulumu ---------- */
let tuval = null,
  gl = null,
  PR = {},
  T = {},
  FB = {},
  hazirlik = {},
  mobil = false;
const TEPE = 'out vec2 v;void main(){v=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(v*2.-1.,0,1);}';
const BAS = '#version 300 es\nprecision highp float;precision highp int;precision highp samplerCube;precision highp sampler2D;\n';
const PROG = {
  pDunya: ['o.ortak_gurultu', 'o.ortak_yon', 'p.dunya'],
  pBulut: ['o.ortak_gurultu', 'o.ortak_yon', 'p.bulut'],
  pGaz: ['o.ortak_gurultu', 'o.ortak_yon', 'p.gaz'],
  pAy: ['o.ortak_gurultu', 'o.ortak_yon', 'p.ay'],
  pYeni: ['o.ortak_gurultu', 'o.ortak_yon', 'p.yeni'],
  pGok: ['o.ortak_gurultu', 'o.ortak_yon', 'p.gok'],
  dunya: ['o.ortak_isin', 'o.ortak_hava', 's.ortak_doku', 's.dunya'],
  kaya: ['o.ortak_isin', 's.ortak_doku', 's.kaya'],
  gaz: ['o.ortak_isin', 's.ortak_doku', 's.gaz'],
  yildiz: ['o.ortak_isin', 'o.ortak_hava', 's.ortak_doku', 's.yildiz'],
  gok: ['o.ortak_isin', 'o.ortak_hava', 's.gok'],
  ton: ['a.ton'],
  hucre: ['a.hucre'],
  yazi: ['a.yazi'],
  nokta: ['s.nokta_f', 'o.ortak_hava', 's.nokta_v'],
  not: ['s.not_f', null, 's.not_v'],
  kucult: ['s.kucult'],
  buyut: ['s.buyut']
};

function derle() {
  const sh = (t, s) => {
    const o = gl.createShader(t);
    gl.shaderSource(o, BAS + s);
    gl.compileShader(o);
    return o
  };
  for (const k in PROG) {
    const p = gl.createProgram(),
      l = PROG[k];
    let vs = TEPE,
      fs;
    if (l[2] && l[2].endsWith('_v')) {
      vs = (l[1] ? GOLGE[l[1]] : '') + GOLGE[l[2]];
      fs = GOLGE[l[0]]
    } else fs = l.map(x => GOLGE[x]).join('\n');
    const a = sh(gl.VERTEX_SHADER, vs),
      b = sh(gl.FRAGMENT_SHADER, fs);
    gl.attachShader(p, a);
    gl.attachShader(p, b);
    gl.linkProgram(p);
    PR[k] = {
      p,
      a,
      b,
      u: null
    }
  }
}

function prog(k) {
  const o = PR[k];
  if (!o.u) {
    if (!gl.getProgramParameter(o.p, gl.LINK_STATUS) && !gl.isContextLost()) console.error(k, gl.getShaderInfoLog(o.a), gl
      .getShaderInfoLog(o.b), gl.getProgramInfoLog(o.p));
    o.u = {};
    o.s = {};
    let bir = 0;
    const n = gl.getProgramParameter(o.p, gl.ACTIVE_UNIFORMS);
    gl.useProgram(o.p);
    for (let i = 0; i < n; i++) {
      const a = gl.getActiveUniform(o.p, i),
        y = gl.getUniformLocation(o.p, a.name);
      o.u[a.name] = [y, a.type];
      if ([gl.SAMPLER_2D, gl.SAMPLER_CUBE, gl.SAMPLER_3D].includes(a.type)) {
        o.s[a.name] = bir;
        gl.uniform1i(y, bir++)
      }
    }
  }
  gl.useProgram(o.p);
  return o
}

function ver(o, d) {
  for (const k in d) {
    const u = o.u[k];
    if (!u) continue;
    const [y, t] = u, x = d[k];
    if (k in o.s) {
      gl.activeTexture(gl.TEXTURE0 + o.s[k]);
      gl.bindTexture(t === gl.SAMPLER_2D ? gl.TEXTURE_2D : t === gl.SAMPLER_CUBE ? gl.TEXTURE_CUBE_MAP : gl.TEXTURE_3D, x)
    } else if (t === gl.FLOAT) gl.uniform1f(y, x);
    else if (t === gl.INT) gl.uniform1i(y, x);
    else if (t === gl.FLOAT_VEC2) gl.uniform2fv(y, x);
    else if (t === gl.FLOAT_VEC3) gl.uniform3fv(y, x);
    else if (t === gl.FLOAT_VEC4) gl.uniform4fv(y, x);
    else if (t === gl.FLOAT_MAT3) gl.uniformMatrix3fv(y, false, x)
  }
}
const ucgen = () => {
  gl.bindVertexArray(bosV);
  gl.drawArrays(gl.TRIANGLES, 0, 3)
};
let bosV, noktaV, noktaN, notV, notB, anizo;

function doku(kup, b, fmt) {
  const t = gl.createTexture(),
    h = kup ? gl.TEXTURE_CUBE_MAP : gl.TEXTURE_2D;
  gl.bindTexture(h, t);
  const kat = floor(Math.log2(b)) + 1;
  gl.texStorage2D(h, kat, fmt, b, b);
  gl.texParameteri(h, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(h, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(h, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(h, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  if (anizo) gl.texParameterf(h, anizo.TEXTURE_MAX_ANISOTROPY_EXT, 4);
  return t
}
/* yakın bölge dokuları: dünyanın ve uydunun gördüğümüz yüzü daha sık örneklenir */
const cerceve = (c, k) => {
  const C = V.n(c),
    U = V.n(V.x(k, C)),
    W = V.x(C, U);
  return {
    C,
    U,
    V: W
  }
};
const YAMA = {
  dunya: {
    ...cerceve([-.35, .42, .84], [.15, 1, .1]),
    g: .86
  },
  ay: {
    ...cerceve([.42, -.30, .85], [0, 1, 0]),
    g: .80
  }
};
const isler = {};
let kuyruk = []; // hazırlanmayı bekleyen yüzeyler
function pisirKur() {
  const B = 512,
    Y = mobil ? 1024 : 1536;
  T.B = B;
  T.Y = Y;
  const ok16 = gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float');
  T.hdr = !!ok16;
  const fb = gl.createFramebuffer();
  const is = (ad, pr, cik, kup, b, ek = {}, bol = 1) => { // cik: dokular
    const l = [];
    for (let y = 0; y < (kup ? 6 : 1); y++)
      for (let j = 0; j < bol; j++) l.push(() => {
        gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
        const at = [];
        for (let i = 0; i < 2; i++) {
          const d = cik[i] || null;
          gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, kup ? gl.TEXTURE_CUBE_MAP_POSITIVE_X + y : gl
            .TEXTURE_2D, d, 0);
          if (d) at.push(gl.COLOR_ATTACHMENT0 + i)
        }
        gl.drawBuffers(at);
        gl.viewport(0, 0, b, b);
        gl.enable(gl.SCISSOR_TEST);
        gl.scissor(0, floor(b * j / bol), b, floor(b * (j + 1) / bol) - floor(b * j / bol));
        gl.disable(gl.BLEND);
        const o = prog(pr);
        ver(o, {
          uYuz: kup ? y : 6,
          ...ek
        });
        ucgen();
        gl.disable(gl.SCISSOR_TEST)
      });
    l.push(() => {
      for (const t of cik) {
        const h = kup ? gl.TEXTURE_CUBE_MAP : gl.TEXTURE_2D;
        gl.bindTexture(h, t);
        gl.generateMipmap(h)
      }
    });
    return l
  };
  const d8 = (k, b) => doku(k, b, gl.RGBA8),
    y = (a) => ({
      uC: a.C,
      uU: a.U,
      uV: a.V,
      uGen: a.g
    });
  T.dA = d8(1, B);
  T.dN = d8(1, B);
  T.dB = d8(1, B);
  T.yA = d8(0, Y);
  T.yN = d8(0, Y);
  T.yB = d8(0, Y);
  T.gA = d8(1, B);
  T.nA = d8(1, B);
  T.nN = d8(1, B);
  const f2 = ok16 ? gl.RG16F : gl.RGBA8;
  T.aA = doku(1, B, f2);
  T.aY = doku(0, 1024, f2);
  T.sA = d8(1, mobil ? 256 : 512);
  const oY = mobil ? 10 : 12,
    g = (ad, ...l) => {
      isler[ad] = l.flat();
      hazirlik[ad] = false;
      isler[ad].push(() => {
        hazirlik[ad] = true
      })
    };
  const gm = V.n([.547, .30, .903]),
    gkC = V.n(V.x(gm, [.706, .62, -.452]));
  g('gok', is('gok', 'pGok', [T.sA], 1, mobil ? 256 : 512, {
    uGK: gkC,
    uGM: gm
  }));
  g('dunya', is('d', 'pDunya', [T.yA, T.yN], 0, Y, {
    ...y(YAMA.dunya),
    uOkt: oY
  }, 8), is('b', 'pBulut', [T.yB], 0, Y, {
    ...y(YAMA.dunya),
    uOkt: oY - 3
  }, 4), is('d', 'pDunya', [T.dA, T.dN], 1, B, {
    uOkt: 9
  }, 2), is('b', 'pBulut', [T.dB], 1, B, {
    uOkt: 8
  }));
  g('gaz', is('g', 'pGaz', [T.gA], 1, B, {}, 4));
  g('ay', is('a', 'pAy', [T.aA], 1, B, {
    uOkt: mobil ? 7 : 8
  }, 2), is('a', 'pAy', [T.aY], 0, 1024, {
    ...y(YAMA.ay),
    uOkt: mobil ? 9 : 10
  }, 4));
  g('yeni', is('y', 'pYeni', [T.nA, T.nN], 1, B, {
    uOkt: 9
  }, 2));
  T.gk = gkC;
  T.gm = gm;
  kuyruk = ['gok', 'dunya', 'gaz', 'ay', 'yeni'];
}

function pisir(ad) {
  const l = isler[ad];
  while (l.length) l.shift()()
}
export function pisirBiraz(sure) {
  const b = performance.now();
  while (kuyruk.length && performance.now() - b < sure) {
    const l = isler[kuyruk[0]];
    if (!l.length) {
      kuyruk.shift();
      continue
    }
    l.shift()();
    if (sure < 50) break
  }
}

function sabitler() {
  bosV = gl.createVertexArray();
  // 3B gürültü
  const n = 64,
    d = new Uint8Array(n * n * n);
  for (let i = 0; i < d.length; i++) d[i] = rs() * 256;
  T.g = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_3D, T.g);
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
  gl.texImage3D(gl.TEXTURE_3D, 0, gl.R8, n, n, n, 0, gl.RED, gl.UNSIGNED_BYTE, d);
  for (const p of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_3D, p, gl.LINEAR);
  // halka: iç içe bin ince halkacık
  const W = 2048,
    h = new Uint8Array(W * 4),
    gur = (f, s) => {
      const a = new Float32Array(f + 2).map((_, i) => {
        const x = sin((i + 1) * 127.1 + s * 311.7) * 43758.5453;
        return x - floor(x)
      });
      return u => {
        const x = u * f,
          i = floor(x),
          t = x - i;
        return mix(a[i], a[i + 1], t * t * (3 - 2 * t))
      }
    };
  const g1 = gur(14, 1),
    g2 = gur(47, 2),
    g3 = gur(170, 3),
    g4 = gur(560, 4),
    g5 = gur(1500, 5),
    r1 = gur(22, 6);
  for (let i = 0; i < W; i++) {
    const u = i / W,
      C = yum(.0, .10, u) * (1 - yum(.215, .225, u)),
      Bh = yum(.222, .24, u) * (1 - yum(.632, .640, u)),
      Ah = yum(.705, .713, u) * (1 - yum(.945, .953, u)),
      Fh = exp(-(((u - .982) / .0035) ** 2)) * .5;
    const ince = (g2(u) * .35 + g3(u) * .3 + g4(u) * .22 + g5(u) * .13);
    let a = C * (.06 + .30 * ince * ince * 1.6) + Bh * (.62 + .38 * yum(.15, .6, ince + .25 * g1(u))) + Ah * (.50 + .22 * (ince -
        .5)) * (1 - .92 * exp(-(((u - .873) / .0045) ** 2))) + Fh + (1 - Bh) * (1 - Ah) * yum(.6, .7, u) * (1 - yum(.72, .75,
      u)) * .05;
    a = kis(a * (.86 + .28 * g4(u)));
    const t = .40 + .60 * (g3(u) * .35 + g2(u) * .3 + g1(u) * .2 + g4(u) * .15),
      w = r1(u);
    const c = [mix(.74, .86, w) * t, mix(.63, .78, w) * t, mix(.50, .68, w) * t];
    for (let k = 0; k < 3; k++) h[i * 4 + k] = sqrt(kis(c[k])) * 255;
    h[i * 4 + 3] = a * 255
  }
  T.h = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, T.h);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, W, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, h);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  // yıldızlar: parlaklık kuvvet yasasıyla, renk sıcaklıkla
  noktaN = mobil ? 9000 : 20000;
  const s = new Float32Array(noktaN * 7),
    gk = T.gk,
    u1 = T.gm,
    u2 = V.x(gk, u1),
    ga = () => sqrt(-2 * log(rs() + 1e-9)) * cos(6.283 * rs());
  const RS = [
    [1, .42, .20],
    [1, .62, .38],
    [1, .80, .62],
    [1, .93, .86],
    [.93, .95, 1],
    [.76, .85, 1],
    [.62, .75, 1]
  ];
  for (let i = 0; i < noktaN; i++) {
    let d;
    if (rs() < .66) {
      const a = (rs() < .45 ? ga() * .7 : rs() * 6.283),
        b = ga() * .12;
      d = V.t(V.t(V.k(u1, cos(a) * cos(b)), V.k(u2, sin(a) * cos(b))), V.k(gk, sin(b)))
    } else {
      const z = rs() * 2 - 1,
        a = rs() * 6.283,
        r = sqrt(1 - z * z);
      d = [r * cos(a), z, r * sin(a)]
    }
    const f = min(.030 * Math.pow(rs() + 1e-6, -.88), 26) * (.6 + .8 * rs()),
      c = RS[floor(Math.pow(rs(), .8) * 7)];
    s.set([...V.n(d), f, ...c], i * 7)
  }
  noktaV = gl.createVertexArray();
  gl.bindVertexArray(noktaV);
  const b = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, b);
  gl.bufferData(gl.ARRAY_BUFFER, s, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 28, 0);
  gl.enableVertexAttribArray(1);
  gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 28, 16);
  notV = gl.createVertexArray();
  gl.bindVertexArray(notV);
  notB = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, notB);
  gl.bufferData(gl.ARRAY_BUFFER, 64 * 32, gl.DYNAMIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 32, 0);
  gl.enableVertexAttribArray(1);
  gl.vertexAttribPointer(1, 4, gl.FLOAT, false, 32, 16);
  gl.bindVertexArray(null);
}
let tamponZor = 1,
  olcek = 1,
  EN = 0;
export let BOY = 0;
export let GEN = 1;
export let YUK = 1;
export function tamponlar() {
  const G = tuval.clientWidth || innerWidth,
    H = tuval.clientHeight || innerHeight;
  if (G === GEN && H === YUK && FB.s && !tamponZor) return;
  tamponZor = 0;
  GEN = G;
  YUK = H;
  const [su, sa] = izgara(), w = max(2, Math.round(su * 4 * olcek)), h = max(2, Math.round(w * YUK / GEN));
  EN = w;
  BOY = h;
  for (const l of [FB.s, FB.l, ...(FB.b || [])])
    if (l) {
      gl.deleteTexture(l.t);
      gl.deleteFramebuffer(l.f)
    }
  const yap = (w, h) => {
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texStorage2D(gl.TEXTURE_2D, 1, T.hdr ? gl.RGBA16F : gl.RGBA8, w, h);
    for (const [a, b] of [
        [gl.TEXTURE_MIN_FILTER, gl.LINEAR],
        [gl.TEXTURE_MAG_FILTER, gl.LINEAR],
        [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE],
        [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]
      ]) gl.texParameteri(gl.TEXTURE_2D, a, b);
    const f = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
    return {
      t,
      f,
      w,
      h
    }
  };
  FB.s = yap(w, h);
  FB.l = yap(w, h);
  FB.b = [];
  let a = w,
    b = h;
  for (let i = 0; i < 7; i++) {
    a = max(2, a >> 1);
    b = max(2, b >> 1);
    FB.b.push(yap(a, b));
    if (min(a, b) < 6) break
  }
}


/* ---------- çizim ---------- */
const HAVA = {
  d: {
    uBR: [.027, .066, .168],
    uBO: [.012, .034, .002],
    uBM: .013
  },
  y: {
    uBR: [.020, .017, .012],
    uBO: [.0, .006, .014],
    uBM: .018
  }
};

function kutu(k, P, R) { // ekrandaki makas
  const c = [V.i(P, k.M[0]), V.i(P, k.M[1]), V.i(P, k.M[2])],
    d = hypot(...P);
  if (d <= R * 1.001) return [0, 0, EN, BOY];
  if (c[2] < -R) return null;
  const ek = (x, t, n) => {
    const l = hypot(x, c[2]);
    if (l <= R) return [0, n];
    const o = Math.atan2(x, c[2]),
      a = Math.asin(R / l),
      f = q => q > 1.5 ? 1e4 : q < -1.5 ? -1e4 : tan(q) / t;
    return [kis(floor((f(o - a) * .5 + .5) * n) - 1, 0, n), kis(Math.ceil((f(o + a) * .5 + .5) * n) + 1, 0, n)]
  };
  const X = ek(c[0], k.tan[0], EN),
    Y = ek(c[1], k.tan[1], BOY);
  return X[1] > X[0] && Y[1] > Y[0] ? [X[0], Y[0], X[1] - X[0], Y[1] - Y[0]] : null
}
const TH1 = 98,
  BU1 = -60,
  TH2 = 60,
  BU2 = -20; // dünyanın dönüşü: ilk ve sonraki sahneler
export function ciz(k, t) {
  const kam = [...k.M[0], ...k.M[1], ...k.M[2]],
    px = k.tan[1] * 2 / BOY,
    G = k.cis,
    bag = j => V.c(G.p[j], k.poz);
  const ortak = {
    uKam: kam,
    uTan: k.tan,
    uPx: px,
    tG: T.g
  };
  gl.bindFramebuffer(gl.FRAMEBUFFER, FB.s.f);
  gl.viewport(0, 0, EN, BOY);
  gl.disable(gl.BLEND);
  gl.disable(gl.SCISSOR_TEST);
  const Pd = bag(1),
    hav = hypot(...Pd) < 12 * G.r[1],
    hp = {
      uHav: hav ? 1 : 0,
      uHP: V.k(Pd, 1 / G.r[1]),
      ...HAVA.d
    };
  const gokP = k.sk * (1 + girdi.isik.sk * (k.s > 3 ? 4.2 : 0));
  let o = prog('gok');
  ver(o, {
    ...ortak,
    tA: T.sA,
    uSk: k.sk * (1 + girdi.isik.sk * (k.s > 3 ? .6 : 0)) * .06,
    ...hp
  });
  ucgen();
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  o = prog('nokta');
  ver(o, {
    ...ortak,
    uSk: gokP * 6.,
    uPz: max(1, BOY / 900),
    ...hp
  });
  gl.bindVertexArray(noktaV);
  gl.drawArrays(gl.POINTS, 0, noktaN);
  const sira = [0, 1, 2, 3, 4].map(j => [j, hypot(...bag(j))]).sort((a, b) => b[1] - a[1]);
  gl.enable(gl.SCISSOR_TEST);
  for (const [j, u] of sira) {
    const P = bag(j),
      R = G.r[j] * (j ? 1 : girdi.isik.r),
      py = R / u / px;
    if (j && (py < .35 || py < .013 * BOY && j < 3 && k.s > 1.5 && k.s < 2.5)) continue;
    const yk = j === 0 ? (girdi.isik.kg > 0 ? 99 : k.kor > .3 ? 7 : mix(1.3, 3, k.kor)) : j === 3 ? 2.36 : j === 2 ? 1.03 : 1.05;
    const q = kutu(k, P, R * yk);
    if (!q) continue;
    if (j && !hazirlik[['', 'dunya', 'ay', 'gaz', 'yeni'][j]]) {
      if (py < 30) continue;
      pisir(['', 'dunya', 'ay', 'gaz', 'yeni'][j]);
      gl.bindFramebuffer(gl.FRAMEBUFFER, FB.s.f);
      gl.viewport(0, 0, EN, BOY);
      gl.enable(gl.BLEND);
      gl.enable(gl.SCISSOR_TEST)
    }
    gl.scissor(...q);
    const L = j ? V.n(V.k(G.p[j], -1)) : [0, 0, 1],
      c = {
        ...ortak,
        uP: P,
        uR: R,
        uL: L,
        uIsik: girdi.isik.L[j],
        uGunes: 3.0
      };
    if (j === 0) {
      o = prog('yildiz');
      ver(o, {
        ...c,
        uZa: t,
        uGuc: k.guc * (k.s < .6 ? 1 + 1.6 * exp(-(((girdi.dogum - .46) / .16) ** 2)) : 1),
        uE: girdi.isik.e,
        uKor: girdi.isik.kor * k.kor,
        uDet: kis((py - 14) / 30),
        uYak: max(yk - 1, .01) * .98,
        uKab: girdi.isik.kab,
        uKabG: girdi.isik.kg * (k.s > 3 ? 1 : 0),
        ...hp
      });
      ucgen()
    } else if (j === 1 || j === 4) {
      const e = j === 1,
        H = e ? HAVA.d : HAVA.y,
        th = mix(TH1, TH2, yum(.2, .8, k.s)),
        bu = mix(BU1, BU2, yum(.2, .8, k.s)),
        dn = e ? donme(0, L, th - t * .05, 2, bu, YAMA.dunya) : donme(0, L, 60 + t * .12, 0, 18, YAMA.ay);
      o = prog('dunya');
      const Y = YAMA.dunya,
        bd = e ? donme(0, L, th - t * .05 - t * .018, 2, bu, YAMA.dunya) : dn;
      ver(o, {
        ...c,
        ...H,
        tA: e ? T.dA : T.nA,
        tN: e ? T.dN : T.nN,
        tB: T.dB,
        pA: T.yA,
        pN: T.yN,
        pB: T.yB,
        uC: Y.C,
        uU: Y.U,
        uV: Y.V,
        uGen: Y.g,
        uYama: e ? 1 : 0,
        uBulut: e ? 1 : 0,
        uSehir: e ? girdi.isik.L[1] : 0,
        uKT: Math.log2(PI / 2 / T.B),
        uYT: Math.log2(2 * Y.g / T.Y),
        uDon: dn,
        uBDon: bd,
        uAdim: py > 260 ? (mobil ? 9 : 13) : 7
      });
      ucgen()
    } else if (j === 2) {
      const Y = YAMA.ay,
        yk = k.s > 3.3;
      o = prog('kaya');
      ver(o, {
        ...c,
        tA: T.aA,
        pA: T.aY,
        uC: Y.C,
        uU: Y.U,
        uV: Y.V,
        uGen: Y.g,
        uYama: 1,
        uDon: donme(0, L, 180, 97, 25, Y),
        uYurut: py > 160 ? 1 : 0,
        uTex: 2 * Y.g / 1024
      });
      ucgen()
    } else {
      const eg = HE,
        e = V.n(V.x(eg, L)),
        z = V.x(eg, e);
      const a = t * .010,
        ca = cos(a),
        sa = sin(a);
      o = prog('gaz');
      ver(o, {
        ...c,
        tA: T.gA,
        tH: T.h,
        uDon: satir(e, eg, V.k(z, 1), [1, 0, 0], [0, 1, 0], [0, 0, 1]),
        uDon2: [ca, 0, -sa, 0, 1, 0, sa, 0, ca]
      });
      ucgen()
    }
  }
  gl.disable(gl.SCISSOR_TEST);
  const ni = girdi.notlar(k, t);
  if (ni) {
    gl.blendFunc(gl.ONE, gl.ONE);
    o = prog('not');
    gl.bindVertexArray(notV);
    gl.bindBuffer(gl.ARRAY_BUFFER, notB);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, ni);
    gl.drawArrays(gl.POINTS, 0, ni.length / 8)
  }
  gl.disable(gl.BLEND);
  // parlama
  let kay = FB.s;
  o = prog('kucult');
  for (const b of FB.b) {
    gl.bindFramebuffer(gl.FRAMEBUFFER, b.f);
    gl.viewport(0, 0, b.w, b.h);
    ver(o, {
      tS: kay.t,
      uPk: [1 / kay.w, 1 / kay.h]
    });
    ucgen();
    kay = b
  }
  o = prog('buyut');
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE);
  for (let i = FB.b.length - 1; i > 0; i--) {
    const a = FB.b[i],
      b = FB.b[i - 1];
    gl.bindFramebuffer(gl.FRAMEBUFFER, b.f);
    gl.viewport(0, 0, b.w, b.h);
    ver(o, {
      tS: a.t,
      uPk: [1 / a.w, 1 / a.h],
      uAg: .92
    });
    ucgen()
  }
  gl.disable(gl.BLEND);
  karakter(k, t);
}
export function izdus(k, p) {
  const d = V.c(p, k.poz),
    z = V.i(d, k.M[2]);
  return [(V.i(d, k.M[0]) / z / k.tan[0] * .5 + .5) * GEN, (.5 - V.i(d, k.M[1]) / z / k.tan[1] * .5) * YUK, z, hypot(...d)]
}


/* ---------- karakter katmanı: sahne hücrelere bölünür, her hücreye biçimi en çok benzeyen karakter konur ---------- */
const TEMEL = Array.from({
  length: 95
}, (_, i) => String.fromCharCode(32 + i)).concat([...'çğıöşüÇĞİÖŞÜâîûÂ']);
export const IZ = {
  sut: 0,
  sat: 0,
  cw: 8,
  ch: 14,
  dp: 1,
  harf: new Map(),
  yaz: '',
  ust: null,
  ilk: 1,
  y: 0
};

function harfler() {
  const l = [...TEMEL],
    v = new Set(l);
  for (const c of girdi.harfler()) {
    if (l.length > 254) break;
    if (!v.has(c) && !/\p{Extended_Pictographic}|\p{M}|\p{C}|[\u2E80-\uFFEF]/u.test(c)) {
      v.add(c);
      l.push(c)
    }
  }
  return l
}
const doku2 = (t, w, h, f, b, ty, d) => {
  t = t || gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, t);
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
  gl.texImage2D(gl.TEXTURE_2D, 0, f, w, h, 0, b, ty, d);
  for (const [a, x] of [
      [gl.TEXTURE_MIN_FILTER, gl.NEAREST],
      [gl.TEXTURE_MAG_FILTER, gl.NEAREST],
      [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE],
      [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]
    ]) gl.texParameteri(gl.TEXTURE_2D, a, x);
  return t
};

function atlas() {
  const l = harfler(),
    {
      cw,
      ch
    } = IZ,
    an = l.join('') + cw + 'x' + ch;
  if (an === IZ.yaz) return;
  IZ.yaz = an;
  IZ.harf = new Map(l.map((c, i) => [c, i]));
  const t = document.createElement('canvas');
  t.width = cw * 16;
  t.height = ch * 16;
  const x = t.getContext('2d', {
    willReadFrequently: true
  });
  const b = cw / .64;
  x.font = `${b}px "DM Mono",ui-monospace,monospace`;
  x.textAlign = 'center';
  x.textBaseline = 'alphabetic';
  x.fillStyle = x.strokeStyle = 'white';
  x.lineWidth = b * .045;
  x.lineJoin = 'round';
  l.forEach((c, i) => {
    const X = (i & 15) * cw,
      Y = (i >> 4) * ch;
    x.save();
    x.beginPath();
    x.rect(X, Y, cw, ch);
    x.clip();
    x.fillText(c, X + cw / 2, Y + ch * .775, cw * 1.25);
    x.strokeText(c, X + cw / 2, Y + ch * .775, cw * 1.25);
    x.restore()
  });
  const d = x.getImageData(0, 0, t.width, t.height).data;
  T.at = doku2(T.at, t.width, t.height, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(d.buffer));
  // biçim: her karakterin altı bölgedeki doluluğu
  const n = 95,
    s = new Float32Array(n * 6),
    e = new Float32Array(6);
  for (let i = 0; i < n; i++)
    for (let k = 0; k < 6; k++) {
      const x0 = (i & 15) * cw + (k & 1) * cw / 2,
        y0 = (i >> 4) * ch + (k >> 1) * ch / 3;
      let a = 0,
        m = 0;
      for (let y = floor(y0); y < y0 + ch / 3; y++)
        for (let X = floor(x0); X < x0 + cw / 2; X++) {
          a += d[(y * t.width + X) * 4 + 3];
          m++
        }
      s[i * 6 + k] = a / m / 255;
      e[k] = max(e[k], s[i * 6 + k])
    }
  const o = new Float32Array(n * 2 * 4);
  for (let i = 0; i < n; i++)
    for (let k = 0; k < 6; k++) o[((k < 3 ? 0 : n) + i) * 4 + k % 3] = s[i * 6 + k] / e[k];
  T.bic = doku2(T.bic, n, 2, gl.RGBA32F, gl.RGBA, gl.FLOAT, o);
  IZ.ilk = 1
}
const no = c => IZ.harf.get(c) ?? IZ.harf.get('*');
const duz = m => [...m.replace(/[\p{M}\u200d\ufe0f]/gu, '')];
let cumN = 1,
  metDeg = 1;

function cumleDoku() {
  const c = duz(girdi.yildiz() + ' * '),
    d = new Uint8Array(c.map(no));
  cumN = d.length;
  T.cum = doku2(T.cum, cumN, 1, gl.R8, gl.RED, gl.UNSIGNED_BYTE, d)
}
// yazılardan biri değişti: harf tablosu ve yıldızın yazısı sonraki karede yenilenir
export const harfYenile = () => {
  metDeg = 1
};

function izgara() {
  const dp = min(devicePixelRatio || 1, 2),
    W = Math.round(GEN * dp),
    H = Math.round(YUK * dp),
    kis_ = GEN < YUK ? GEN : YUK;
  const css = girdi.hucre || kis(GEN / (GEN < 700 ? 66 : 200), 6, 10.5),
    cw = max(5, Math.round(css * dp)),
    ch = Math.round(cw * 1.58);
  IZ.dp = dp;
  IZ.cw = cw;
  IZ.ch = ch;
  IZ.sut = Math.ceil(W / cw);
  IZ.sat = Math.ceil(H / ch);
  tuval.width = W;
  tuval.height = H;
  for (const h of FB.h || []) {
    gl.deleteTexture(h.k);
    gl.deleteTexture(h.r);
    gl.deleteFramebuffer(h.f)
  }
  FB.h = [0, 1].map(() => {
    const k = doku2(null, IZ.sut, IZ.sat, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, null),
      r = doku2(null, IZ.sut, IZ.sat, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, null),
      f = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, k, 0);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT1, gl.TEXTURE_2D, r, 0);
    gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1]);
    return {
      k,
      r,
      f
    }
  });
  IZ.ust = new Uint8Array(IZ.sut * IZ.sat * 4);
  IZ.ilk = 1;
  metDeg = 1;
  return [IZ.sut, IZ.sat]
}
/* üst katman: hücreye elle harf yaz */
let KU = null;

function koy(x, y, c, p, t = 0) {
  for (let i = 0; i < 3; i++) {
    const r = KU['uK' + i];
    if (r[2] > r[0] && KU.uKg[i] > .05 && x > r[0] - 3 && x < r[2] + 2 && y > r[1] - 2 && y < r[3] + 1) return
  }
  if (x < 0 || y < 0 || x >= IZ.sut || y >= IZ.sat || p < .04 || (c === ' ' && t !== .5)) return;
  const i = (y * IZ.sut + x) * 4,
    u = IZ.ust;
  u[i] = no(c);
  u[i + 1] = min(p, 1) * 255;
  u[i + 2] = t * 255;
  u[i + 3] = 255
}
export const hx = x => floor(x * IZ.dp / IZ.cw);
export const hy = y => floor(y * IZ.dp / IZ.ch);

function yuru(f, a, b, n, cb, yatay) {
  let px = 1e9,
    py = 1e9,
    k = 0;
  for (let i = 0; i <= n; i++) {
    const u = mix(a, b, i / n),
      e = f(u);
    if (!(e[2] > 0)) {
      continue
    }
    const x = hx(e[0]),
      y = hy(e[1]);
    if (x === px && (yatay || y === py)) continue;
    cb(x, y, k++, u, e);
    px = x;
    py = y
  }
  return k
}
let halkaG = [0, 0];

function halka(k, j, rr, U, F, m, g, t) { // yardımcının çevresinde dönen cümle
  if (g < .03) return;
  const P = k.cis.p[j],
    R = k.cis.r[j],
    c = izdus(k, P),
    yr = R / sqrt(max(c[3] * c[3] - R * R, 1e-3)) / k.tan[1] * YUK / 2,
    h = duz(m + '   '),
    kay = floor(t * 3.2);
  const f = u => izdus(k, V.t(P, V.t(V.k(U, rr * R * cos(u)), V.k(F, rr * R * sin(u)))));
  yuru(f, 2 * PI, PI, 1400, (x, y, i, u, e) => {
    if (hypot(e[0] - c[0], e[1] - c[1]) > yr * 1.02 && i % 2 === 0) koy(x, y, '.', .55 * g)
  });
  yuru(f, PI, 0, 1400, (x, y, i, u) => koy(x, y, h[(((i - kay) % h.length) + h.length) % h.length], g * mix(.35, 1, yum(0, .5,
    sin(u))), .5), 1)
}

function ufukYazi(k, m, g, t) { // dünyanın kenarına yazılan cümle
  if (g < .03 || !m) return;
  const C = k.cis.p[1],
    q = V.c(k.poz, C),
    d = hypot(...q),
    n = V.k(q, 1 / d),
    r = k.cis.r[1] * (k.dik ? 1.05 : 1.036);
  if (d <= r) return;
  const o = V.t(C, V.k(n, r * r / d)),
    w = r * sqrt(1 - (r / d) ** 2),
    A = V.k(V.n(C), -1),
    e1 = V.n(V.c(A, V.k(n, V.i(A, n)))),
    e2 = V.n(V.x(e1, n)),
    f = u => izdus(k, V.t(o, V.t(V.k(e1, w * cos(u)), V.k(e2, w * sin(u)))));
  const b = f(.05)[0] > f(0)[0] ? 1 : -1,
    h = duz(m + '   '),
    gx = hx(f(0)[0]),
    kay = floor(t * 2.4);
  yuru(f, -1.25 * b, 1.25 * b, 2200, (x, y) => {
    const i = x - gx + kay * 0,
      z = ((x - kay) % h.length + h.length) % h.length,
      u = abs(i) / IZ.sut;
    koy(x, y, h[z], g * (1 - yum(.12, k.dik ? .9 : .62, u)))
  }, 1)
}
export function izYazi(k, f, m, g, sen, uz) { // notun ardında sürüklenen kendi yazısı
  if (!uz) {
    let i = 0;
    yuru(f, -5 * D, -64 * D, 500, (x, y, j, u) => {
      if (j % 2 === 0) koy(x, y, j < 6 ? ':' : '.', g * .8 * (1 + u / (66 * D)), sen ? 0 : 1)
    });
    return
  }
  const l = [];
  yuru(f, 0, -150 * D, 700, (x, y) => {
    if (l.length < uz) l.push([x, y])
  });
  if (l.length < 3) return;
  let h = duz(m);
  if (h.length > l.length - 1) h = [...h.slice(0, max(1, l.length - 2)), '.'];
  const q = l.slice(1, h.length + 1),
    ters = q[q.length - 1][0] < q[0][0];
  q.forEach(([x, y], i) => koy(x, y, h[ters ? q.length - 1 - i : i] || ' ', g * mix(1, .62, i / q.length), sen ? 0 : 1))
}
/* metnin altındaki hücreler boşalır */
function kutular() {
  const b = girdi.bloklar();
  const u = {
    uKg: [0, 0, 0]
  };
  for (let i = 0; i < 3; i++) {
    const r = b[i];
    u['uK' + i] = r ? [r[0] * IZ.dp / IZ.cw, r[1] * IZ.dp / IZ.ch, r[2] * IZ.dp / IZ.cw, r[3] * IZ.dp / IZ.ch] : [0, 0, 0, 0];
    u.uKg[i] = r ? r[4] * .94 : 0
  }
  return u
}
let fareG = 0;

function karakter(k, t) {
  if (metDeg) {
    atlas();
    cumleDoku();
    metDeg = 0
  }
  KU = kutular();
  const u = IZ.ust;
  u.fill(0);
  const S = k.s;
  // cümlenin yolculuğu
  const gece = girdi.gece(),
    taslak = girdi.taslak();
  ufukYazi(k, taslak, (gece ? mix(.62, 1, yum(.05, .3, S)) : yum(.25, .6, girdi.dogum)) * (1 - yum(.42, .75, S)), AZ ? 0 : t);
  if (S > .6 && S < 1.6) {
    const g = yum(.74, .92, S) * (1 - yum(1.3, 1.5, S)),
      e = -.05,
      eg = k.dik ? -.50 : .24,
      U = V.t(V.k(k.M[0], cos(e)), V.k(k.M[1], -sin(e))),
      N = V.t(V.k(k.M[1], cos(e)), V.k(k.M[0], sin(e))),
      F = V.t(V.k(k.M[2], -cos(eg)), V.k(N, sin(eg)));
    halka(k, 1, k.dik ? 1.08 : 1.10, U, F, girdi.cumle(), g, t)
  }
  if (S > 1.6 && S < 2.5) {
    const g = yum(1.72, 1.92, S) * (1 - yum(2.3, 2.46, S)),
      P = V.n(V.c(k.poz, k.cis.p[3])),
      F = V.n(V.c(P, V.k(HE, V.i(P, HE)))),
      U = V.n(V.x(HE, F));
    const s = V.i(U, k.M[0]) < 0 ? -1 : 1;
    if (k.dik) {
      const N = k.M[1];
      halka(k, 3, 1.08, k.M[0], V.t(V.k(k.M[2], -.97), V.k(N, -.24)), girdi.cumle(), g, t)
    } else halka(k, 3, 1.62, V.k(U, s), F, girdi.cumle(), g, t)
  }
  for (const f of IZ.izler || []) f();
  if (S > 3.5 && S < 4.5)
    for (const j of [1, 3]) {
      const g = (1 - girdi.isik.L[j]) * kis((.5 - abs(S - 4)) * 6);
      if (g < .05) continue;
      const c = izdus(k, k.cis.p[j]),
        R = k.cis.r[j] / c[2] / k.tan[1] * YUK / 2,
        x0 = hx(c[0] - R),
        x1 = hx(c[0] + R),
        y0 = hy(c[1] - R),
        y1 = hy(c[1] + R);
      for (let y = y0; y <= y1; y++)
        for (let x = x0; x <= x1; x++) {
          const X = ((x + .5) * IZ.cw / IZ.dp - c[0]) / R,
            Y = ((y + .5) * IZ.ch / IZ.dp - c[1]) / R,
            q = X * X + Y * Y;
          if (q < 1 && (x + y * 2) % 4 === 0) koy(x, y, '?', g * (.30 + .45 * q), 1)
        }
    }
  T.ust = doku2(T.ust, IZ.sut, IZ.sat, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, u);
  const es = FB.h[IZ.y],
    ye = FB.h[IZ.y ^= 1];
  let o = prog('ton');
  gl.bindFramebuffer(gl.FRAMEBUFFER, FB.l.f);
  gl.viewport(0, 0, EN, BOY);
  ver(o, {
    tS: FB.s.t,
    tP: FB.b[0].t,
    uPoz: k.pozlama * (k.kor > .5 ? .8 : mix(.50, .8, k.kor)) * (1 + 1.2 * (1 - yum(0, .5, girdi.dogum)) * (k.s < .6 ? 1 :
      0)),
    uPar: k.kor > .5 ? .045 : mix(.030, .045, k.kor)
  });
  ucgen();
  const c = izdus(k, k.cis.p[0]),
    R = k.cis.r[0] * girdi.isik.r,
    yr = c[2] > 0 ? R / sqrt(max(c[3] * c[3] - R * R, 1e-3)) / k.tan[1] * YUK / 2 : 0;
  fareG += (girdi.fareAcik - fareG) * .08;
  gl.bindFramebuffer(gl.FRAMEBUFFER, ye.f);
  gl.viewport(0, 0, IZ.sut, IZ.sat);
  o = prog('hucre');
  ver(o, {
    tL: FB.l.t,
    tBic: T.bic,
    tUst: T.ust,
    tEsk: es.k,
    tCum: T.cum,
    uH: [IZ.cw / tuval.width, IZ.ch / tuval.height],
    uYil: [c[0] * IZ.dp / IZ.cw, c[1] * IZ.dp / IZ.ch, yr * IZ.dp / IZ.cw],
    uFare: [girdi.fare[0] * IZ.dp / IZ.cw, girdi.fare[1] * IZ.dp / IZ.ch, fareG],
    uZa: AZ ? 0 : t,
    uN: cumN,
    uAc: girdi.acilis,
    uYE: girdi.isik.e,
    uIlk: IZ.ilk,
    uOr: IZ.ch / IZ.cw,
    ...KU
  });
  ucgen();
  IZ.ilk = 0;
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  gl.viewport(0, 0, tuval.width, tuval.height);
  o = prog('yazi');
  ver(o, {
    tK: ye.k,
    tR: ye.r,
    tAt: T.at,
    tI: FB.b[min(2, FB.b.length - 1)].t,
    uC: [IZ.cw, IZ.ch],
    uTuv: [tuval.width, tuval.height],
    uIsi: .055 * k.pozlama
  });
  ucgen();
  IZ.son = ye
}
/* ekrandaki karakterleri düz yazı olarak ver: yedek kareler bununla üretilir */
export const ekranMetni = () => {
  const {
    sut,
    sat
  } = IZ, a = new Uint8Array(sut * sat * 4), r = new Uint8Array(sut * sat * 4);
  gl.bindFramebuffer(gl.FRAMEBUFFER, IZ.son.f);
  gl.readBuffer(gl.COLOR_ATTACHMENT0);
  gl.readPixels(0, 0, sut, sat, gl.RGBA, gl.UNSIGNED_BYTE, a);
  gl.readBuffer(gl.COLOR_ATTACHMENT1);
  gl.readPixels(0, 0, sut, sat, gl.RGBA, gl.UNSIGNED_BYTE, r);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  const h = [...IZ.harf.keys()];
  let o = [];
  for (let y = 0; y < sat; y++) {
    let s = '';
    for (let x = 0; x < sut; x++) {
      const i = (y * sut + x) * 4;
      s += max(r[i], r[i + 1], r[i + 2]) < 36 ? ' ' : h[a[i]]
    }
    o.push(s.trimEnd())
  }
  return o.join('\n')
};

/* ---------- başlatma ---------- */
// Tuvali kurar; WebGL2 yoksa ya da yalnız işlemciyle (ekran kartsız) çizilecekse false: sayfa durağan karelere geçer.
export function baslat(t) {
  tuval = t;
  mobil = matchMedia('(pointer:coarse)').matches || min(screen.width, screen.height) < 700;
  try {
    gl = tuval.getContext('webgl2', {
      antialias: false,
      alpha: false,
      depth: false,
      powerPreference: 'high-performance',
      failIfMajorPerformanceCaveat: true
    })
  } catch {
    gl = null
  }
  if (!gl || !(gl.getExtension('EXT_color_buffer_float') || gl.getExtension('EXT_color_buffer_half_float'))) {
    gl = null;
    return false
  }
  gl.getExtension('OES_texture_float_linear');
  gl.getExtension('KHR_parallel_shader_compile');
  anizo = gl.getExtension('EXT_texture_filter_anisotropic');
  tohumla();
  PR = {};
  T = {};
  FB = {};
  EN = 0;
  derle();
  pisirKur();
  sabitler();
  olcek = 1;
  IZ.yaz = '';
  FB.h = null;
  tamponZor = 1;
  tamponlar();
  return true
}
export const kayip = () => !gl || gl.isContextLost();
export const dunyaHazir = () => !!hazirlik.dunya;
export const hepsiHazir = () => !kuyruk.length;
// durağan kipte tuval yoktur; ekran ölçüsünü sayfa verir
export const olcuVer = (g, y) => {
  GEN = g;
  YUK = y
};
export const yenidenOlc = () => {
  tamponZor = 1;
  tamponlar()
};

let bitis = 0,
  ort = 0,
  say = 0;
// Kareler yavaşlarsa iç çözünürlük düşer. En düşükte de saniyede on kareyi bulamıyorsa true: durağan karelere geçilmeli.
export function uyarla(dt) {
  if (document.hidden || dt > 400) return false;
  if (kuyruk.length || !bitis) {
    bitis = performance.now();
    return false
  }
  if (performance.now() - bitis < 1800) return false;
  ort += dt;
  say++;
  if (say < 40) return false;
  const o = ort / say;
  ort = say = 0;
  if (o > 21 && olcek > .5) {
    olcek = max(.5, olcek * .8);
    yenidenOlc()
  } else if (o > 100) return true;
  return false
}
