//@ ortak_gurultu
uvec3 pcg(uvec3 v){v=v*1664525u+1013904223u;v.x+=v.y*v.z;v.y+=v.z*v.x;v.z+=v.x*v.y;v^=v>>16u;v.x+=v.y*v.z;v.y+=v.z*v.x;v.z+=v.x*v.y;return v;}
vec3 h3(ivec3 c){return vec3(pcg(uvec3(c+ivec3(32768)))&0xffffu)/65535.;}
// x: deger (-1..1), yzw: egim
vec4 gn(vec3 x){
  ivec3 i=ivec3(floor(x));vec3 w=fract(x);
  vec3 u=w*w*w*(w*(w*6.-15.)+10.),du=30.*w*w*(w*(w-2.)+1.);
  vec3 ga=h3(i)*2.-1.,gb=h3(i+ivec3(1,0,0))*2.-1.,gc=h3(i+ivec3(0,1,0))*2.-1.,gd=h3(i+ivec3(1,1,0))*2.-1.;
  vec3 ge=h3(i+ivec3(0,0,1))*2.-1.,gf=h3(i+ivec3(1,0,1))*2.-1.,gg=h3(i+ivec3(0,1,1))*2.-1.,gh=h3(i+ivec3(1,1,1))*2.-1.;
  float va=dot(ga,w),vb=dot(gb,w-vec3(1,0,0)),vc=dot(gc,w-vec3(0,1,0)),vd=dot(gd,w-vec3(1,1,0));
  float ve=dot(ge,w-vec3(0,0,1)),vf=dot(gf,w-vec3(1,0,1)),vg=dot(gg,w-vec3(0,1,1)),vh=dot(gh,w-vec3(1,1,1));
  float v=va+u.x*(vb-va)+u.y*(vc-va)+u.z*(ve-va)+u.x*u.y*(va-vb-vc+vd)+u.y*u.z*(va-vc-ve+vg)+u.z*u.x*(va-vb-ve+vf)+(-va+vb+vc-vd+ve-vf-vg+vh)*u.x*u.y*u.z;
  vec3 d=ga+u.x*(gb-ga)+u.y*(gc-ga)+u.z*(ge-ga)+u.x*u.y*(ga-gb-gc+gd)+u.y*u.z*(ga-gc-ge+gg)+u.z*u.x*(ga-gb-ge+gf)+(-ga+gb+gc-gd+ge-gf-gg+gh)*u.x*u.y*u.z
    +du*(vec3(vb,vc,ve)-va+u.yzx*vec3(va-vb-vc+vd,va-vc-ve+vg,va-vb-ve+vf)+u.zxy*vec3(va-vb-ve+vf,va-vb-vc+vd,va-vc-ve+vg)+u.yzx*u.zxy*(-va+vb+vc-vd+ve-vf-vg+vh));
  return vec4(v,d)*1.15;
}
const mat3 DON=mat3(.00,.80,.60,-.80,.36,-.48,-.60,-.48,.64);
float fbm(vec3 p,int o){float a=.5,s=0.;for(int i=0;i<o;i++){s+=a*gn(p).x;p=DON*p*2.03+1.7;a*=.5;}return s;}
float fbmk(vec3 p,int o,float k){float a=.5,s=0.;for(int i=0;i<o;i++){s+=a*gn(p).x;p=DON*p*2.03+1.7;a*=k;}return s;}
float sirt(vec3 p,int o){float a=.5,s=0.,w=1.;for(int i=0;i<o;i++){float n=1.-abs(gn(p).x)*1.6;n=max(n,0.);n*=n;s+=a*n*w;w=clamp(n*1.6,0.,1.);p=DON*p*2.07+3.1;a*=.5;}return s;}
//@ ortak_yon
uniform int uYuz;uniform vec3 uC,uU,uV;uniform float uGen;in vec2 v;
vec3 yon(){
  vec2 q=v*2.-1.;
  if(uYuz==6)return normalize(uC+(uU*q.x+uV*q.y)*uGen);
  if(uYuz==0)return normalize(vec3(1,-q.y,-q.x));if(uYuz==1)return normalize(vec3(-1,-q.y,q.x));
  if(uYuz==2)return normalize(vec3(q.x,1,q.y));if(uYuz==3)return normalize(vec3(q.x,-1,-q.y));
  if(uYuz==4)return normalize(vec3(q.x,-q.y,1));return normalize(vec3(-q.x,-q.y,-1));
}
//@ ortak_isin
uniform mat3 uKam;uniform vec2 uTan;uniform vec3 uP;uniform float uR,uPx,uZ;in vec2 v;
vec3 isin(){vec2 q=v*2.-1.;return normalize(uKam*vec3(q*uTan,1.));}
//@ ortak_hava
// Chapman yaklaşımı: eğri havada ışığın kat ettiği yol
const float HR=.0044,HM=.0016;
uniform vec3 uBR,uBO;uniform float uBM;
float chap(float X,float h,float c){
  float k=sqrt(X+h);
  if(c>=0.)return k/(k*c+1.)*exp(-h);
  float x0=sqrt(max(1.-c*c,0.))*(X+h),k0=sqrt(x0);
  return min(2.*k0*exp(min(X-x0,12.))-k/(1.-k*c)*exp(-h),1e5);
}
vec3 gunGecir(float r,float c){
  float h=max(r-1.,0.);
  return exp(-(uBR+uBO)*chap(1./HR,h/HR,c)-uBM*chap(1./HM,h/HM,c));
}
// gezegen dışındaki ışığın (yıldız, güneş) hava kenarından süzülmesi; m: merkez/yarıçap
vec3 kenarGecir(vec3 rd,vec3 m){
  float t=dot(m,rd);if(t<0.)return vec3(1);
  float b=sqrt(max(dot(m,m)-t*t,0.)),h=max(b-1.,0.);if(h>.05)return vec3(1);
  return exp(-(uBR+uBO)*sqrt(6.2832/HR)*exp(-h/HR)-uBM*sqrt(6.2832/HM)*exp(-h/HM));
}
