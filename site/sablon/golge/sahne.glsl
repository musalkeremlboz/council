//@ ortak_doku
uniform highp sampler3D tG;uniform float uKare;
float tx(vec3 p){p=p-.5;vec3 i=floor(p),f=p-i;f=f*f*f*(f*(f*6.-15.)+10.);return textureLod(tG,(i+f+.5)/64.,0.).r;}
float titre(){return fract(52.9829189*fract(dot(gl_FragCoord.xy+uKare*5.588238,vec2(.06711056,.00583715))));}
uniform float uIsik;
float cephe(float c){return smoothstep(0.,1.,uIsik*1.5-.25+.25*c);}
//@ dunya
out vec4 o;
uniform vec3 uL,uC,uU,uV;uniform mat3 uDon,uBDon;uniform float uGen,uGunes,uSehir,uYama,uBulut,uAdim;
uniform samplerCube tA,tN,tB;uniform sampler2D pA,pN,pB;
vec3 yama(vec3 d){float z=dot(d,uC);vec2 q=vec2(dot(d,uU),dot(d,uV))/max(z,.2)/uGen;float w=(1.-smoothstep(.86,.98,max(abs(q.x),abs(q.y))))*step(.3,z)*uYama;return vec3(q*.5+.5,w);}
float gLod=0.;uniform float uKT,uYT;
float bul(vec3 d){vec3 y=yama(d);if(y.z>.99)return textureLod(pB,y.xy,max(gLod-uYT,0.)).r;float k=textureLod(tB,d,max(gLod-uKT,0.)).r;return y.z<.01?k:mix(k,textureLod(pB,y.xy,max(gLod-uYT,0.)).r,y.z);}
void main(){
  vec3 rd=isin(),P=uP/uR;float tc=dot(P,rd);if(tc<0.)discard;
  vec3 ek=rd*tc-P;float b2=dot(ek,ek),b=sqrt(b2);float RA=1.+HR*7.5;if(b>RA)discard;
  float px=uPx*tc,kap=clamp((1.-b)/px+.5,0.,1.);
  float ya=sqrt(max(RA*RA-b2,0.)),t0=max(tc-ya,0.),t1=tc+ya;vec3 yuzey=vec3(0);float pus=1.;
  vec3 L=uL;
  if(kap>0.){
    float th=tc-sqrt(max(1.-b2,0.));t1=mix(t1,th,step(.5,kap));
    vec3 n=normalize(rd*th-P),d=uDon*n,V=-rd;
    vec3 y=yama(d);
    vec4 A=mix(texture(tA,d),texture(pA,y.xy),y.z),N=mix(texture(tN,d),texture(pN,y.xy),y.z);
    A.rgb*=A.rgb;
    vec3 db=uBDon*n;vec3 yb=yama(db);vec2 B=mix(texture(tB,db).rg,texture(pB,yb.xy).rg,yb.z)*uBulut;
    float mu=dot(n,L),nv=max(dot(n,V),.001);pus=mix(1.,.42,smoothstep(.0,.22,nv)*kap);gLod=log2(px/sqrt(max(nv,.06)));
    vec3 Lt=uBDon*(L-n*mu);
    // yakinda ince ayrinti
    float yk=smoothstep(.0011,.0003,px/max(nv,.25));
    if(yk>0.){float dt=tx(db*1450.)*.6+tx(db*3300.+7.)*.4-.5;B.r=clamp(B.r+dt*yk*.55*smoothstep(.0,.25,B.r)*smoothstep(1.,.5,B.r),0.,1.);A.rgb*=1.+(tx(d*2100.)-.5)*.5*yk*(1.-A.a);}
    vec3 g=(transpose(uDon)*(N.xyz*2.-1.));
    vec3 nn=normalize(n-g*.75);
    vec3 G=gunGecir(1.0004,mu)*cephe(mu);
    float egik=1./max(mu,.16);
    float golge=1.-.80*smoothstep(.02,.75,bul(normalize(db+Lt*.0032*egik)))*uBulut;
    vec3 gok=vec3(.22,.40,.80)*(.015+.16*smoothstep(-.12,.5,mu))*cephe(mu)*smoothstep(-.14,.02,mu);
    float nl=max(dot(nn,L),0.);
    vec3 zemin=A.rgb*(nl*G*golge+gok*.8);
    // deniz: gunes yolu
    float ruz=mix(.13,.26,tx(d*22.)*.6+tx(d*70.)*.4);
    vec3 H=normalize(L+V);float nh=max(dot(n,H),0.),a2=ruz*ruz*ruz*ruz;float D=a2/pow(nh*nh*(a2-1.)+1.,2.);
    float F=.02+.98*pow(1.-max(dot(V,H),0.),5.);
    float Fn=.02+.70*pow(1.-nv,5.);
    vec3 su=G*golge*(1.-exp(-D*F*.11/max(max(nv,mu),.1)))*2.3*max(mu,0.)*vec3(1.,.93,.82)+gok*Fn*1.1;
    zemin+=su*A.a;
    // bulut
    float c1=bul(normalize(db+Lt*.0028)),c2=bul(normalize(db+Lt*.0085)),c3=bul(normalize(db+Lt*.022));
    float koyu=clamp(1.-(c1*.42+c2*.42+c3*.30)*mix(1.,.62,smoothstep(.1,.9,mu))+B.r*.42,.34,1.15);
    vec3 GB=gunGecir(1.0052,mu)*cephe(mu);
    float yay=mix(max(mu,0.),smoothstep(-.10,1.,mu),.30)+.24*smoothstep(-.05,.10,mu)*smoothstep(.75,.15,mu);
    vec3 bk=vec3(.86,.87,.88)*(yay*GB*koyu*.98+gok*.75);
    float ba=1.-exp(-B.r*3.6);ba*=smoothstep(0.,.08,B.r);
    float ta=B.g*.55*(1.-ba);
    yuzey=mix(zemin,bk,ba);yuzey=mix(yuzey,vec3(.80,.84,.9)*(yay*GB*.95+gok*.7),ta);
    yuzey*=uGunes;
    // gece
    float gece=smoothstep(.045,-.13,mu)*uSehir;
    if(gece>0.){
      float s=N.a*N.a,sy=mix(textureLod(tN,d,4.5).a,textureLod(pN,y.xy,5.).a,y.z);
      vec3 renk=mix(vec3(1.,.52,.19),vec3(1.,.80,.54),smoothstep(.35,.75,tx(d*48.)*.7+tx(d*190.)*.3));
      vec3 sh=renk*(s*2.6+s*s*7.)*(1.-.9*ba);
      sh+=vec3(1.,.55,.24)*sy*sy*(.10+.55*ba);
      yuzey+=sh*gece*mix(.35,1.,nv);
    }
    yuzey+=(A.rgb*.35+vec3(.45,.55,.75)*(ba*.55+ta*.3))*.0042*(.4+uSehir*.6)*(.4+.6*nv);
  }
  // hava: tek sacilim, yol boyunca toplanir
  float n=kap>=.5&&pus<.6?ceil(uAdim*.46):uAdim,j=titre();vec3 odv=vec3(0),sR=vec3(0);float sM=0.,oR=0.,oM=0.;vec3 sMv=vec3(0);
  bool yer=kap>=.5;float onc=0.;
  for(float i=0.;i<n;i++){
    float s0=i/n,s1=(i+1.)/n,sm=(i+j)/n,u0,u1,um;
    if(yer){u0=1.-(1.-s0)*(1.-s0);u1=1.-(1.-s1)*(1.-s1);um=1.-(1.-sm)*(1.-sm);}
    else{vec3 q=vec3(s0,s1,sm)*2.-1.;q=q*abs(q)*.8+q*.2;q=q*.5+.5;u0=q.x;u1=q.y;um=q.z;}
    float t=mix(t0,t1,um),dt=(t1-t0)*(u1-u0);vec3 p=rd*t-P;float r=length(p),h=max(r-1.,0.);
    float dR=exp(-h/HR)*dt/HR,dM=exp(-h/HM)*dt/HM;
    float c=dot(p,L)/r;vec3 T=exp(-(uBR+uBO)*(oR+dR*.5)-uBM*(oM+dM*.5))*gunGecir(r,c)*cephe(c);
    sR+=T*dR;sMv+=T*dM;oR+=dR;oM+=dM;
  }
  vec3 gec=exp(-(uBR+uBO)*oR-uBM*oM);
  float m=dot(rd,L),fr=.75*(1.+m*m),gg=.76,fm=1.5*(1.-gg*gg)/(2.+gg*gg)*(1.+m*m)/pow(1.+gg*gg-2.*gg*m,1.5);
  vec3 hava=pus*uGunes*(uBR*sR*(fr*.25+.10)+uBM*sMv*(fm*.25+.05));
  // geceleyin ince hava isimasi
  hava+=vec3(.10,.24,.17)*.010*exp(-pow((b-1.-HR*5.2)/(HR*1.1),2.))*(1.-kap)*uSehir;
  o=vec4(yuzey*gec*kap+hava,kap);
}
//@ kaya
out vec4 o;
uniform vec3 uL,uC,uU,uV;uniform mat3 uDon;uniform float uGen,uYama,uGunes,uYurut;
uniform samplerCube tA;uniform sampler2D pA;
vec2 yk(vec3 d,float lod){float z=dot(d,uC);vec2 q=vec2(dot(d,uU),dot(d,uV))/max(z,.2)/uGen;float w=(1.-smoothstep(.86,.98,max(abs(q.x),abs(q.y))))*step(.3,z)*uYama;
  vec2 a=textureLod(tA,d,max(lod-uYama,0.)).rg;if(w>0.)a=mix(a,textureLod(pA,q*.5+.5,lod).rg,w);return a;}
uniform float uTex;
void main(){
  vec3 rd=isin(),P=uP/uR;float tc=dot(P,rd);if(tc<0.)discard;
  vec3 ek=rd*tc-P;float b2=dot(ek,ek),b=sqrt(b2);const float A=.026;float ust=1.+A;float px=uPx*tc;if(b>ust+px)discard;
  float t=tc-sqrt(max(ust*ust-b2,0.)),kap=1.;vec3 p;bool vur=false;
  float son=b<1.-A?tc-sqrt(max((1.-A)*(1.-A)-b2,0.)):tc+sqrt(max(ust*ust-b2,0.));
  if(uYurut>.5){
    float ey=1e3,to=t;t+=titre()*.002;
    for(int i=0;i<72;i++){p=rd*t-P;float r=length(p);vec3 d=uDon*(p/r);float fp=uPx*t;float a=r-1.-yk(d,log2(max(fp/uTex,1.))).x;
      if(a<fp*.35){vur=true;break;}
      ey=min(ey,a/fp);to=t;t+=max(a*.62,fp*.6);if(t>son)break;}
    if(!vur){kap=clamp(1.-ey*.9,0.,1.);if(kap<=0.)discard;t=min(t,tc);p=rd*t-P;}
  }else{kap=clamp((1.-b)/px+.5,0.,1.);if(kap<=0.)discard;t=tc-sqrt(max(1.-b2,0.));p=rd*t-P;}
  vec3 n=normalize(p),d=uDon*n,L=uL,Ld=uDon*L;float nv0=max(dot(n,-rd),.04);
  float fp=uPx*t/sqrt(nv0),e=max(fp*1.1,uTex*1.0),lod=log2(max(fp/uTex,1.));
  vec3 t1=normalize(cross(d,abs(d.y)<.9?vec3(0,1,0):vec3(1,0,0))),t2=cross(d,t1);
  vec2 h=yk(d,lod);
  float ha=yk(normalize(d+t1*e),lod).x-yk(normalize(d-t1*e),lod).x,hb=yk(normalize(d+t2*e),lod).x-yk(normalize(d-t2*e),lod).x;
  vec3 nl=normalize(d-(t1*ha+t2*hb)/(2.*e)*.95);
  // ince toz dokusu
  float yak=smoothstep(.0022,.0005,fp);nl=normalize(nl+(vec3(tx(d*900.),tx(d*900.+19.),tx(d*900.+37.))-.5)*.14*yak);
  float c=dot(nl,Ld),mu=dot(d,Ld),nv=max(dot(nl,uDon*-rd),.05);
  // kabartmanin kendi golgesi
  float g=1.;if(c>0.&&mu<.75){float s=e*1.5;float r0=1.+h.x+e*.35;vec3 q0=d*r0;float adim=uYurut>.5?26.:12.;
    float bu=1.27+(uYurut>.5?0.:.25);s*=.7+.6*titre();
    for(float i=0.;i<adim;i++){vec3 q=q0+Ld*s;float r=length(q);float a=r-1.-yk(q/r,lod+1.).x;g=min(g,.5+a/(s*.075+1e-5)*.5);if(g<=0.||r>1.03)break;s*=bu;}
    g=clamp(g,0.,1.);g*=g*(3.-2.*g);}
  float ls=max(c,0.)/(max(c,0.)+nv)*1.55;ls=mix(ls,max(c,0.),.35);
  vec3 al=h.y*h.y*mix(vec3(1.,.93,.86),vec3(.92,.95,1.),smoothstep(.3,.7,h.y));
  vec3 k=al*ls*g*smoothstep(-.03,.03,mu)*uGunes*cephe(mu)*.95;
  k+=al*vec3(1.,.93,.85)*.030*cephe(mu)*smoothstep(-.12,.2,mu)*uGunes*(.5+.5*nv);
  k+=al*vec3(.55,.65,.9)*.0090*(.35+.65*max(dot(nl,uDon*-rd),0.));
  o=vec4(k*kap,kap);
}
//@ gaz
out vec4 o;uniform vec3 uL;uniform mat3 uDon,uDon2;uniform float uGunes;uniform samplerCube tA;uniform sampler2D tH;
const float BAS=.935,RI=1.24,RD=2.32;
vec4 hal(float r,float bl){float u=(r-RI)/(RD-RI);if(u<0.||u>1.)return vec4(0);vec4 c=textureLod(tH,vec2(u,.5),bl);c.rgb*=c.rgb;return c;}
void main(){
  vec3 rdw=isin();vec3 rd=uDon*rdw,ro=uDon*(-uP/uR),L=uDon*uL;
  vec3 S=vec3(1.,1./BAS,1.),a=ro*S,d=rd*S;float dd=dot(d,d),tc=-dot(a,d)/dd;vec3 ek=a+d*tc;float b2=dot(ek,ek),b=sqrt(b2);
  float px=uPx*max(tc,.1),kap=tc>0.?clamp((1.-b)/px+.5,0.,1.):0.,tp=1e5;vec3 k=vec3(0);
  if(kap>0.){
    tp=tc-sqrt(max(1.-b2,0.)/dd);vec3 p=ro+rd*tp,n=normalize(p*S*S);vec3 q=normalize(p*S);
    float mu=dot(n,L),nv=max(dot(n,-rd),.0);
    vec3 al=texture(tA,uDon2*q).rgb;al*=al;
    float g=1.;float tr=-p.y/L.y;if(tr>0.){vec3 h=p+L*tr;float r=length(h);g=1.-hal(r,5.).a*.9;}
    float ay=smoothstep(-.10,.16,mu)*mix(pow(max(mu,0.),.85),smoothstep(-.1,1.,mu),.25);
    vec3 kz=mix(vec3(1.,.55,.34),vec3(1.),smoothstep(-.05,.30,mu));
    k=al*ay*kz*g*mix(.62,1.,pow(nv,.45))*1.05;
    float ken=pow(1.-nv,3.5);k=mix(k,vec3(.62,.60,.56)*ay*kz*g,ken*.55);
    float ile=max(dot(rd,L),0.);k+=vec3(1.,.70,.46)*pow(1.-nv,6.)*smoothstep(-.42,.05,mu)*pow(ile,3.)*.55;
    // halkadan donen soluk isik
    k+=al*vec3(1.,.9,.75)*.010*smoothstep(-.9,.1,mu)*(1.-abs(n.y))*step(0.,-mu+.2);
    k*=uGunes*cephe(mu);
    k+=al*vec3(.62,.62,.72)*.030*uIsik*(.3+.7*nv);
  }
  float th=-ro.y/rd.y,ra=0.;vec3 rk=vec3(0);
  if(th>0.){vec3 h=ro+rd*th;float r=length(h.xz);
    float egr=max(abs(rd.y),.02),fpr=uPx*th*(1.+abs(dot(normalize(h.xz),normalize(rd.xz)))/egr);
    if(r>RI-fpr&&r<RD+fpr){
      float eg=max(abs(rd.y),.02),lod=log2(max(uPx*th/eg*mix(eg,1.,abs(dot(normalize(h.xz),normalize(rd.xz))))/((RD-RI)/2048.),1.));
      vec4 c=hal(clamp(r,RI+.001,RD-.001),lod);c.a*=clamp((RD-.02-r)/fpr+.5,0.,1.)*clamp((r-RI)/fpr+.5,0.,1.);
      vec3 hs=h*S,Ls=L*S;float lt=dot(Ls,Ls),s=-dot(hs,Ls)/lt;float gg=1.;if(s>0.){float m=length(hs+Ls*s);gg=mix(.20,1.,smoothstep(.985,1.012,m));}
      float tau=-log(max(1.-c.a,.02)),ayn=sign(L.y)*sign(ro.y),le=max(abs(L.y),.03),ve=max(abs(rd.y),.03);
      float ile=dot(rd,L);
      float yans=(1.-exp(-tau*(1./le+1./ve)))*min(le/(le+ve),.55)*.88;
      float gecen=abs(exp(-tau/ve)-exp(-tau/le))*le/max(abs(le-ve),.02)*.62;
      float toz=(1.-c.a)*c.a*4.*(pow(max(ile,0.),9.)*.55);
      float par=mix(gecen,yans,step(0.,ayn))+toz*.8;
      rk=c.rgb*par*gg*uGunes*cephe(dot(normalize(h),L))*vec3(1.,.96,.90);
      rk+=c.rgb*c.a*vec3(.5,.62,.9)*.003;
      ra=1.-exp(-tau/max(ve,.16)*.75);
      if(th>tp){rk*=1.-kap;ra*=1.-kap;}
    }}
  float ka=kap;
  if(th<tp&&th>0.){k*=1.-ra;}
  o=vec4(k*ka+rk,1.-(1.-ka)*(1.-ra));
}
//@ yildiz
out vec4 o;uniform float uZa,uGuc,uE,uKor,uDet,uHav,uYak,uKab,uKabG;uniform vec3 uHP;
const mat3 DO=mat3(.00,.80,.60,-.80,.36,-.48,-.60,-.48,.64),DP=mat3(.36,.48,-.8,-.8,.6,0.,.48,.64,.6);
vec3 rampa(float T){return vec3(1.,.235*pow(T,2.1),.026*pow(T,4.))*pow(max(T,0.),4.);}
float fb(vec3 p){float s=tx(p)*.5;p=DO*p;s+=tx(p*2.13+5.)*.27;p=DO*p;s+=tx(p*4.3+11.)*.15;p=DO*p;return s+tx(p*8.7+3.)*.08;}
void main(){
  vec3 rd=isin(),P=uP/uR;float tc=dot(P,rd);if(tc<0.)discard;
  vec3 ek=rd*tc-P;float b2=dot(ek,ek),b=sqrt(b2);float px=uPx*tc;vec3 k=vec3(0);
  float kap=clamp((1.-b)/px+.5,0.,1.);float zt=uZa;
  if(kap>0.){
    float t=tc-sqrt(max(1.-b2,0.));vec3 n=normalize(rd*t-P);float mu=max(dot(n,-rd),0.);
    float T=1.;float kab=.5;
    if(uDet>0.){
      float ca=cos(zt*.012),sa=sin(zt*.012);vec3 q=vec3(ca*n.x+sa*n.z,n.y,-sa*n.x+ca*n.z)+7.;
      vec3 w=vec3(tx(q*5.+zt*.05),tx(q*5.+17.-zt*.04),tx(q*5.+31.+zt*.03))-.5;
      vec3 r=q+w*.11+(vec3(tx(DO*q*17.),tx(DO*q*17.+13.),tx(DO*q*17.+29.))-.5)*.05,r1=DO*r,r2=DP*r,r3=DO*r2;
      float bol=fb(r*2.6+zt*.012);
      float g1=abs(tx(r1*21.+vec3(0,zt*.16,0))-.5)*2.,g2=abs(tx(r2*43.+vec3(zt*.24,0,0))-.5)*2.,g3=abs(tx(r3*88.-zt*.3)-.5)*2.;
      float hu=smoothstep(.0,.42,g1)*.42+smoothstep(0.,.45,g2)*.36*1.+smoothstep(0.,.5,g3)*.22;
      float ip=pow(1.-abs(tx(r2*7.+w*2.4+zt*.02)-.5)*2.,9.)*smoothstep(.46,.64,bol);
      float le=smoothstep(.665,.74,fb(r*3.1+40.)+.03);
      T=1.+(hu-.52)*.30+(bol-.5)*.42+ip*.26-le*.24*(1.-abs(n.y)*.6);
      T=mix(1.,T,uDet);
      float ct=1.-abs(tx(r2*5.+w*3.)*.75+tx(r1*13.)*.25-.5)*2.;float ct2=1.-abs(tx(r1*14.+w*4.)*.8+tx(r3*31.)*.2-.5)*2.;
      kab=clamp(1.-(pow(ct,10.)*.85+pow(ct2,12.)*.42)+(bol-.5)*.5,0.,1.);
    }
    float el=smoothstep(0.,1.,uE*1.85-.85*kab*(1.-uE*.0));
    T*=mix(.74,1.,pow(mu,.55));
    T*=pow(max(el,0.),.42);
    k=rampa(T)*uGuc*kap*mix(vec3(1.,.72,.55),vec3(1.),uDet);
  }
  float h=max(b-1.,0.);
  if(uKor>0.&&uYak>0.){
    vec3 e=ek/max(b,1e-4);
    float a1=tx(DP*e*2.1+vec3(3)+zt*.008),a2=tx(DO*e*6.5+vec3(9)-zt*.015),a3=tx(e*24.+h*2.);
    float isn=smoothstep(.18,.92,a1*.72+a2*.23+a3*.05);
    float ko=.30*exp(-h*mix(9.,3.4,isn))*(.35+isn)+.050*pow(1.+h,-mix(5.5,2.6,isn))*(.35+isn*1.1);
    ko*=smoothstep(uYak,uYak*.35,h);
    k+=vec3(1.,.44,.19)*ko*uGuc*.32*uKor*(1.-kap);
    // fiskirmalar
    if(h<.45){float ms=smoothstep(.54,.70,tx(e*3.7+vec3(20)+zt*.004));vec3 s=e*11.+vec3(tx(e*9.+h*9.+zt*.03),tx(e*9.+20.+h*8.),tx(e*9.+40.))*2.2;
      float yy=1.-abs(tx(s+vec3(0,h*13.-zt*.05,0))-.5)*2.,y2=1.-abs(tx(s*2.3+h*17.)-.5)*2.;
      float f=pow(yy,8.)*(.35+pow(y2,4.))*ms*exp(-h*11.)*smoothstep(.36,.0,h);
      k+=vec3(1.,.27,.07)*f*1.15*uGuc*uKor*(1.-kap);
      k+=vec3(1.,.30,.09)*exp(-h*95.)*.55*uGuc*uKor*(1.-kap)*(.6+.8*a3);}
  }
  if(uKabG>0.){float w=.25+uKab*.06;float s=exp(-pow((b-uKab)/w,2.))+.35*smoothstep(uKab,uKab*.55,b)*step(b,uKab);vec3 e=ek/max(b,1e-4);k+=vec3(1.,.46,.24)*s*uKabG*(.55+.9*fb(e*4.+b*.25))*(1.-kap);}
  if(uHav>.5)k*=kenarGecir(rd,uHP);
  o=vec4(k,kap);
}
//@ gok
out vec4 o;uniform samplerCube tA;uniform float uSk;uniform vec3 uHP;uniform float uHav;
void main(){vec3 rd=isin();vec3 c=texture(tA,rd).rgb;c=c*c*2.;if(uHav>.5)c*=kenarGecir(rd,uHP);o=vec4(c*uSk,1);}
//@ nokta_v
layout(location=0)in vec4 aY;layout(location=1)in vec3 aR;uniform mat3 uKam;uniform vec2 uTan;uniform float uSk,uPz,uHav;uniform vec3 uHP;out vec3 r;out float bo;
void main(){vec3 c=aY.xyz*uKam;gl_Position=vec4(c.xy/uTan,0.,c.z);float f=aY.w;float s=clamp(1.5+pow(f,.33)*1.5,2.1,8.)*uPz;gl_PointSize=s;bo=s;
  r=aR*f*uSk*7./(1.5*1.5+pow(s/uPz,1.7));if(uHav>.5)r*=kenarGecir(aY.xyz,uHP);if(c.z<=0.)gl_Position=vec4(2,2,2,1);}
//@ nokta_f
in vec3 r;in float bo;out vec4 o;void main(){vec2 q=gl_PointCoord*2.-1.;float d=dot(q,q);if(d>1.)discard;o=vec4(r*(exp(-d*4.5)*(1.-d)),0);}
//@ not_v
layout(location=0)in vec4 aY;layout(location=1)in vec4 aR;out vec4 r;void main(){gl_Position=vec4(aY.xy,0,1);gl_PointSize=aY.z;r=aR;}
//@ not_f
in vec4 r;out vec4 o;void main(){vec2 q=gl_PointCoord*2.-1.;float d=length(q);if(d>1.)discard;float k=exp(-d*d*220.)*9.+exp(-d*d*42.)*1.1+exp(-d*7.)*.18;k*=smoothstep(1.,.6,d);o=vec4(r.rgb*k*r.a,0);}
//@ kucult
in vec2 v;out vec4 o;uniform sampler2D tS;uniform vec2 uPk;uniform float uIlk;
vec3 al(vec2 d){vec3 c=textureLod(tS,v+d*uPk,0.).rgb;return c*min(1.,170./max(max(c.r,c.g),1.));}
void main(){vec3 c=al(vec2(0))*.125+(al(vec2(-2,2))+al(vec2(2,2))+al(vec2(-2,-2))+al(vec2(2,-2)))*.03125+(al(vec2(0,2))+al(vec2(0,-2))+al(vec2(2,0))+al(vec2(-2,0)))*.0625+(al(vec2(-1,1))+al(vec2(1,1))+al(vec2(-1,-1))+al(vec2(1,-1)))*.125;o=vec4(max(c,0.),1);}
//@ buyut
in vec2 v;out vec4 o;uniform sampler2D tS;uniform vec2 uPk;uniform float uAg;
vec3 al(vec2 d){return textureLod(tS,v+d*uPk,0.).rgb;}
void main(){vec3 c=al(vec2(0))*4.+(al(vec2(1,0))+al(vec2(-1,0))+al(vec2(0,1))+al(vec2(0,-1)))*2.+al(vec2(1,1))+al(vec2(-1,1))+al(vec2(1,-1))+al(vec2(-1,-1));o=vec4(c/16.*uAg,1);}
//@ son
in vec2 v;out vec4 o;uniform sampler2D tS,tP;uniform float uPoz,uPar,uKare,uAc;uniform vec2 uB;
vec3 aces(vec3 c){const mat3 a=mat3(.59719,.07600,.02840,.35458,.90834,.13383,.04823,.01566,.83777),b=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602);c=a*c;c=(c*(c+.0245786)-.000090537)/(c*(.983729*c+.4329510)+.238081);return clamp(b*c,0.,1.);}
float hs(vec2 p){vec3 q=fract(vec3(p.xyx)*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
void main(){
  vec3 c=textureLod(tS,v,0.).rgb+textureLod(tP,v,0.).rgb*uPar;
  vec2 q=(v*2.-1.);c*=1.-.20*dot(q,q)*.5;
  c=aces(c*uPoz*1.75);c=mix(12.92*c,1.055*pow(max(c,vec3(1e-5)),vec3(1./2.4))-.055,step(.0031308,c));
  vec2 f=gl_FragCoord.xy+vec2(uKare*37.,uKare*17.);float g=hs(f)+hs(f+91.7)-1.;float l=dot(c,vec3(.3,.6,.1));
  c+=g*(.0055+.017*sqrt(l)*(1.-l));
  o=vec4(c*uAc,1);
}
