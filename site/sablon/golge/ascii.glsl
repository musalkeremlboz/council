//@ ton
in vec2 v;out vec4 o;uniform sampler2D tS,tP;uniform float uPoz,uPar;
vec3 aces(vec3 c){const mat3 a=mat3(.59719,.07600,.02840,.35458,.90834,.13383,.04823,.01566,.83777),b=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602);c=a*c;c=(c*(c+.0245786)-.000090537)/(c*(.983729*c+.4329510)+.238081);return clamp(b*c,0.,1.);}
void main(){vec3 c=textureLod(tS,v,0.).rgb+textureLod(tP,v,0.).rgb*uPar;c=aces(c*uPoz*1.75);o=vec4(mix(12.92*c,1.055*pow(max(c,vec3(1e-5)),vec3(1./2.4))-.055,step(.0031308,c)),1);}
//@ hucre
layout(location=0)out vec4 oK;layout(location=1)out vec4 oR;
uniform sampler2D tL,tBic,tUst,tEsk,tCum;uniform vec2 uH;uniform vec3 uYil,uFare;uniform float uZa,uN,uAc,uYE,uIlk,uOr;uniform vec4 uK0,uK1,uK2;uniform vec3 uKg;
float hs(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
vec3 al(vec2 u){vec2 p=(gl_FragCoord.xy-.5+u)*uH;return textureLod(tL,vec2(p.x,1.-p.y),0.).rgb;}
float is(vec3 c){return mix(dot(c,vec3(.35,.5,.15)),max(c.r,max(c.g,c.b)),.45);}
float kutu(vec4 k,vec2 p){if(k.z<=k.x)return 0.;vec2 d=max(k.xy-p,p-k.zw)*vec2(.55,1.);d=max(d,0.);return 1.-smoothstep(.4,3.6,length(d));}
float uz(int g,vec3 a,vec3 b){vec3 x=texelFetch(tBic,ivec2(g,0),0).rgb-a,y=texelFetch(tBic,ivec2(g,1),0).rgb-b;return dot(x,x)+dot(y,y);}
void main(){
  ivec2 c=ivec2(gl_FragCoord.xy);vec2 m=gl_FragCoord.xy;float L[6];vec3 ort=vec3(0);float mx=0.,top=0.;
  float kap=max(max(kutu(uK0,m)*uKg.x,kutu(uK1,m)*uKg.y),kutu(uK2,m)*uKg.z);
  vec2 fd=(m-uFare.xy)*vec2(1.,uOr);float fe=uFare.z*exp(-dot(fd,fd)/170.);
  for(int i=0;i<6;i++){vec2 b=vec2(float(i&1)*.5,float(i>>1)/3.);vec3 s=(al(b+vec2(.125,.083))+al(b+vec2(.375,.083))+al(b+vec2(.125,.25))+al(b+vec2(.375,.25)))*.25;
    s=s*(1.+fe*1.7)+s/(max(s.r,max(s.g,s.b))+.12)*fe*.16;ort+=s;float q=is(s);L[i]=q;mx=max(mx,q);top+=q;}
  ort/=6.;top/=6.;
  float dim=1.-kap;float aci=smoothstep(0.,.12,uAc*1.12-hs(m));
  float g=clamp((mx-.022)/.93,0.,1.);g=pow(g,1.04);
  float kuv=mix(1.9,1.25,smoothstep(.5,1.,mx));
  for(int i=0;i<6;i++)L[i]=pow(L[i]/max(mx,1e-4),kuv)*g;
  vec3 a=vec3(L[0],L[1],L[2]),b=vec3(L[3],L[4],L[5]);
  int en=0;float ed=1e9;for(int i=0;i<95;i++){float d=uz(i,a,b)+.05*mx*hs(m+float(i)*7.3)+((i==92||i==1||i==64)?.13:0.);if(d<ed){ed=d;en=i;}}
  int es=int(texelFetch(tEsk,c,0).r*255.+.5);if(uIlk<.5&&es<95){float d=uz(es,a,b);if(d<ed*1.35+.012)en=es;}
  float hi=max(ort.r,max(ort.g,ort.b));vec3 r=ort/max(hi,.02);r=mix(vec3(dot(r,vec3(.3,.55,.15))),r,1.38);r=max(r,0.);
  float gu=mix(.30,1.,smoothstep(.0,.55,mx));float dol=smoothstep(.03,1.,hi)*.40;
  // yildizin icindeki harfler ziyaretcinin cumlesi
  vec2 yd=(m-uYil.xy)*vec2(1.,uOr);float yr=length(yd)/max(uYil.z,1e-3);
  if(uYil.z>2.2&&yr<.97&&hi>.10&&ort.r>ort.b*1.02){float sat=float(c.y),kay=floor(uZa*(1.6+.5*sin(sat*1.7))+sat*11.);
    int k=int(mod(float(c.x)+kay,uN));int h=int(texelFetch(tCum,ivec2(k,0),0).r*255.+.5);
    if(hs(m+floor(uZa*.7))<uYE*1.3-.1){en=h;gu=mix(.5,1.,smoothstep(.1,.8,top));r=mix(vec3(1.,.42,.14),vec3(1.,.90,.70),smoothstep(.30,.95,top));dol=.10+.22*smoothstep(.2,1.,top);}}
  gu*=dim*aci;dol*=dim*aci;if(gu<.10&&kap>.5)en=0;
  vec4 u=texelFetch(tUst,c,0);
  if(u.a>.5){float p=u.g*aci;en=int(u.r*255.+.5);bool bant=u.b>.4&&u.b<.6;r=mix(vec3(1.,.40,.22),vec3(1.,.90,.78),bant?0.:u.b);gu=p;dol=bant?1.:0.;}
  oK=vec4(float(en)/255.,(u.a>.5&&u.b>.4&&u.b<.6)?1.:0.,0,1);oR=vec4(r*gu,dol);
}
//@ yazi
out vec4 o;uniform sampler2D tK,tR,tAt,tI;uniform vec2 uC,uTuv;uniform float uIsi;
void main(){vec2 p=vec2(gl_FragCoord.x,uTuv.y-gl_FragCoord.y);ivec2 h=ivec2(p/uC),q=ivec2(p)-h*ivec2(uC);vec4 kk=texelFetch(tK,h,0);int g=int(kk.r*255.+.5);vec4 r=texelFetch(tR,h,0);
  float k=texelFetch(tAt,ivec2(g&15,g>>4)*ivec2(uC)+q,0).a;float hi=max(r.r,max(r.g,r.b));
  vec3 zem=vec3(.012,.016,.020)+r.rgb/max(hi,.02)*r.a*hi;vec3 isi=textureLod(tI,gl_FragCoord.xy/uTuv,0.).rgb;
  o=vec4(zem+isi/(1.+isi)*uIsi*(.4+.6*hi)+r.rgb*k,1);if(kk.g>.5)o=vec4(mix(r.rgb*.94,vec3(.02,.02,.025),k*1.15),1);}
