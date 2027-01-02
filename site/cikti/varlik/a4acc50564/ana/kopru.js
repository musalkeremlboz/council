/* İnce köprü. Sitenin metni, durumu ve hareketi Blood ile yazıldı (kaynak/), site.wasm içinde çalışır.
   Blood tarayıcıya doğrudan dokunamadığı için yazma, ölçme, çizme ve ses işlerini buradan ister. */
(async()=>{
const D=document,coz=new TextDecoder,kod=new TextEncoder,KOK=D.documentElement;let e,h;
const by=(p,n)=>new Uint8Array(e.memory.buffer,p>>>0,n>>>0),s=(p,n)=>coz.decode(by(p,n)),f=(p,n)=>new Float32Array(e.memory.buffer,p>>>0,n>>>0);
const bir=q=>D.querySelector(q),hep=(q,is)=>D.querySelectorAll(q).forEach(is);

/* Çizim: tek WebGL yüzeyi bütün sahneleri sırayla çizer, sonucu her bölümün kendi tuvaline basar */
const c=D.createElement('canvas');c.width=1800;c.height=1000;let gl=null,kayip=false;const metin=[],pr=[];
try{gl=c.getContext('webgl2',{alpha:true,antialias:false,premultipliedAlpha:true,powerPreference:'low-power'})}catch{}
const AD=['cizgi','zemin','kirmizi','parlak','ak','is1','is2','m1','m2','m3','m4','y1','y2','y3','tara'],ks=getComputedStyle(KOK),RN=AD.map(a=>[1,3,5].map(i=>parseInt(ks.getPropertyValue('--'+a).trim().slice(i,i+2),16)/255));
if(gl){c.addEventListener('webglcontextlost',x=>{x.preventDefault();kayip=true});c.addEventListener('webglcontextrestored',()=>{pr.length=0;kayip=false;boyut()})}
function prog(i){if(pr[i])return pr[i];const p=gl.createProgram(),ek=(t,m)=>{const x=gl.createShader(t);gl.shaderSource(x,m);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS)&&!gl.isContextLost())console.error('çizim '+i,gl.getShaderInfoLog(x));gl.attachShader(p,x)};
 ek(gl.VERTEX_SHADER,`#version 300 es
void main(){vec2 v=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(v*2.-1.,0.,1.);}`);ek(gl.FRAGMENT_SHADER,metin[i]);gl.linkProgram(p);return pr[i]={p,u:{}}}
function ciz(i,sec,k,t,u){const cv=bir(sec);if(!gl||kayip||!cv?.offsetWidth)return;const d=Math.min(2,devicePixelRatio||1)*k,w=Math.max(1,Math.round(cv.offsetWidth*d)),y=Math.max(1,Math.round(cv.offsetHeight*d));
 if(cv.width!==w||cv.height!==y){cv.width=w;cv.height=y}if(c.width<w||c.height<y){c.width=Math.max(c.width,w);c.height=Math.max(c.height,y)}
 const g=prog(i),L=n=>g.u[n]===undefined?g.u[n]=gl.getUniformLocation(g.p,n):g.u[n];gl.viewport(0,0,w,y);gl.useProgram(g.p);gl.enable(gl.SCISSOR_TEST);gl.scissor(0,0,w,y);
 gl.uniform2f(L('uR'),w,y);gl.uniform1f(L('uD'),d);gl.uniform1f(L('uT'),t);AD.forEach((a,n)=>gl.uniform3fv(L(a),RN[n]));if(u.length)gl.uniform4fv(L('U'),u);
 gl.drawArrays(gl.TRIANGLES,0,3);const x=cv.getContext('2d');x.globalCompositeOperation='copy';x.drawImage(c,0,c.height-y,w,y,0,0,w,y)}

let ac=null;
const env={
 js_yaz:(a,b,p,n)=>{const m=s(p,n);hep(s(a,b),x=>{x.innerHTML=m})},
 js_oz:(a,b,p,n,q,r)=>{const k=s(p,n),v=s(q,r);hep(s(a,b),x=>x.setAttribute(k,v))},
 js_stil:(a,b,p,n,q,r)=>{const k=s(p,n),v=s(q,r);hep(s(a,b),x=>x.style.setProperty(k,v))},
 js_sinif:(a,b,p,n,v)=>{const k=s(p,n);hep(s(a,b),x=>x.classList.toggle(k,!!v))},
 js_tekrar:(a,b,p,n)=>{const k=s(p,n);hep(s(a,b),x=>{x.classList.remove(k);void x.getBoundingClientRect();x.classList.add(k)})},
 js_olc:(a,b,p,n)=>{const x=bir(s(a,b));if(!x)return;const r=x.getBoundingClientRect();f(p,n).set([x.offsetLeft||0,x.offsetTop||0,x.offsetWidth??r.width,x.offsetHeight??r.height,r.left,r.top,r.width,r.height].slice(0,n))},
 js_golge:(i,p,n)=>{metin[i]=s(p,n)},
 js_ciz:(i,a,b,k,t,p,n)=>ciz(i,s(a,b),k,t,f(p,n).slice()),
 js_ses:(f1,f2,su,v,kare)=>{try{ac??=new AudioContext();if(ac.state==='suspended')ac.resume();const t=ac.currentTime,o=ac.createOscillator(),g=ac.createGain();o.type=kare?'square':'sine';o.frequency.setValueAtTime(f1,t);o.frequency.exponentialRampToValueAtTime(f2,t+su);g.gain.setValueAtTime(v,t);g.gain.exponentialRampToValueAtTime(.0001,t+su);o.connect(g).connect(ac.destination);o.start(t);o.stop(t+su+.02)}catch{}},
 js_sakla:(a,b,p,n)=>{try{localStorage.setItem(s(a,b),s(p,n))}catch{}},
 js_odak:(a,b)=>{const q=s(a,b);queueMicrotask(()=>bir(q)?.focus())},
 js_kopyala:(a,b,i)=>{const k=bir(s(a,b));(async()=>{let o=true;try{await navigator.clipboard.writeText(k.textContent)}catch{const r=D.createRange();r.selectNodeContents(k);const y=getSelection();y.removeAllRanges();y.addRange(r);try{o=D.execCommand('copy')}catch{o=false}if(o)y.removeAllRanges()}e.bl_kopya(h,i,o?1:0)})()}
};
const r=await WebAssembly.instantiate(await(await fetch(new URL(D.currentScript.dataset.program||'site.wasm',D.currentScript.src))).arrayBuffer(),{env});e=r.instance.exports;e.__wasm_call_ctors?.();
let sesli=true;try{sesli=localStorage.getItem('council-ses')!=='0'}catch{}
h=e.bl_basla(matchMedia('(prefers-reduced-motion:reduce)').matches?1:0,sesli?1:0,innerWidth);

/* Olaylar: öğenin data-b / data-p / data-t adı Blood'a geçer, ne olacağına o karar verir */
const ver=(ad,m,...k)=>{const b=kod.encode(m),n=b.length||1,p=e.blood_alloc(n,16)>>>0;by(p,b.length).set(b);try{e[ad](h,p,b.length,...k)}finally{e.blood_free(p,n)}};
const boyut=()=>e.bl_boyut(h,innerWidth);
D.addEventListener('click',x=>{const b=x.target.closest('[data-b]');if(b)ver('bl_tik',b.dataset.b,+b.dataset.i||0)});
D.addEventListener('keydown',x=>{const t=x.target.closest('[data-t]'),k={ArrowRight:1,ArrowLeft:-1,ArrowUp:1,ArrowDown:-1,Home:-100,End:100}[x.key];if(t&&k){x.preventDefault();ver('bl_tus',t.dataset.t,k)}});
hep('[data-p]',el=>{const at=(tur,x)=>{const r=el.getBoundingClientRect();ver('bl_isaret',el.dataset.p,tur,x.clientX-r.left,x.clientY-r.top)};
 el.onpointerdown=x=>{if(x.target.closest('button'))return;el.setPointerCapture(x.pointerId);at(0,x)};el.onpointermove=x=>{if(el.hasPointerCapture(x.pointerId))at(1,x);else if(x.pointerType==='mouse')at(4,x)};el.onpointerup=x=>at(2,x);el.onpointercancel=x=>at(3,x);el.onpointerleave=x=>at(5,x)});
bir('#yaz').onsubmit=x=>{x.preventDefault();const g=bir('#yeni-soz');ver('bl_soz',g.value);g.value='';g.focus()};bir('#yeni-soz').oninput=()=>ver('bl_tik','harf',0);
addEventListener('scroll',()=>e.bl_kaydir(h,scrollY),{passive:true});
const goz=new IntersectionObserver(l=>l.forEach(x=>e.bl_gor(h,+x.target.dataset.s,x.isIntersecting?1:0,x.intersectionRatio)),{rootMargin:'120px',threshold:[0,.5]});hep('[data-s]',x=>goz.observe(x));
let bek=0;new ResizeObserver(()=>{cancelAnimationFrame(bek);bek=requestAnimationFrame(boyut)}).observe(bir('main'));D.fonts?.ready.then(boyut);
const don=z=>{e.bl_kare(h,z);requestAnimationFrame(don)};requestAnimationFrame(don);KOK.classList.add('canli');
})();
