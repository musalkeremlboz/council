//@ dunya
layout(location=0)out vec4 oA;layout(location=1)out vec4 oN;
uniform float uOkt;
vec2 kara(vec3 d){
  vec3 p=d*1.55+vec3(7.3,2.1,4.7);
  vec3 w=vec3(fbm(p+11.,4),fbm(p+23.,4),fbm(p+37.,4));
  float c=fbmk(p*1.0+w*1.1,6,.52);
  vec3 w2=vec3(fbm(p*5.+3.,4),fbm(p*5.+9.,4),fbm(p*5.+17.,4));
  float ince=fbmk(p*6.+w2*1.3,int(uOkt),.56);
  float h=c*1.25+ince*.2+.015;
  float dag=sirt(p*3.4+w*1.2+w2*.25,int(uOkt)-1);
  float kus=smoothstep(-.12,.25,fbm(p*1.7+w*.8+51.,3));
  float k=smoothstep(0.,.13,h);
  return vec2(h+k*kus*(dag-.25)*.42+k*fbmk(p*26.+w2,int(uOkt)-3,.6)*.05,dag*kus);
}
float nokta(vec3 d,float f,float yog,float bosluk){
  vec3 q=d*f;ivec3 c=ivec3(floor(q));float s=0.;
  for(int i=0;i<27;i++){ivec3 o=ivec3(i%3-1,(i/3)%3-1,i/9-1);vec3 r=h3(c+o);vec3 m=vec3(c+o)+.15+.7*r;
    m*=f/length(m);vec3 e=q-m;float g=fract(r.x*17.3+r.y*5.1);if(g>yog)continue;
    float b=pow(fract(r.z*31.7),3.)*1.6+.1;float yr=mix(.05,.17,b*.6)*bosluk;s+=b*exp(-dot(e,e)/(yr*yr));}
  return s;
}
void main(){
  vec3 d=yon();float e=uYuz==6?.0009:.0022;
  vec3 t1=normalize(cross(d,abs(d.y)<.9?vec3(0,1,0):vec3(1,0,0))),t2=cross(d,t1);
  vec2 hh=kara(d);float h=hh.x;float ha=kara(normalize(d+t1*e)).x,hb=kara(normalize(d+t2*e)).x;
  float deniz=smoothstep(.0035,-.0035,h);
  float hy=max(h,0.);
  vec3 g=(t1*(max(ha,0.)-hy)+t2*(max(hb,0.)-hy))/e;
  float enl=abs(d.y)+fbm(d*5.+3.,4)*.16;
  float nem=.5+fbm(d*2.3+vec3(31,7,5),5)*1.25-smoothstep(.0,.35,.32-abs(enl-.36))*.42+smoothstep(.17,.0,enl)*.45;
  nem+=fbmk(d*22.+5.,5,.6)*.28-hy*.35;
  float ay=fbmk(d*46.+9.,6,.62);
  vec3 col=mix(vec3(.31,.215,.125),vec3(.20,.150,.082),smoothstep(-.3,.3,ay+fbm(d*8.,3)));
  col=mix(col,vec3(.42,.32,.20),smoothstep(.05,.4,fbm(d*13.+3.,5))*.6);
  col=mix(col,vec3(.105,.108,.045),smoothstep(.34,.5,nem));
  col=mix(col,vec3(.040,.062,.022),smoothstep(.48,.66,nem));
  col=mix(col,vec3(.021,.040,.014),smoothstep(.66,.92,nem));
  col*=1.+ay*.75;
  float yuk=hy-.0;
  col=mix(col,vec3(.13,.105,.082)*(1.+ay),smoothstep(.17,.34,yuk+ay*.08));
  float kar=smoothstep(.34,.46,yuk+ay*.07+smoothstep(.55,.95,enl)*.25)+smoothstep(.86,.95,enl+ay*.06+yuk*.2);
  col=mix(col,vec3(.72,.76,.80),clamp(kar,0.,1.));
  float sig=smoothstep(-.075,-.0,h+fbm(d*40.,4)*.02);
  vec3 su=mix(vec3(.0035,.0125,.032),vec3(.012,.062,.078),sig*sig*.8);
  su*=1.+fbm(d*6.+vec3(3),4)*.35;
  float buz=smoothstep(.93,.95,enl+ay*.03);su=mix(su,vec3(.62,.68,.72),buz);
  col=mix(col,su,deniz);
  // sehirler
  float kiyi=exp(-abs(h-.012)*26.);
  float yog=clamp(smoothstep(-.05,.35,fbm(d*3.1+vec3(9,2,17),4)+kiyi*.36+.10)*(.62+kiyi*.6)*smoothstep(.74,.5,enl)*smoothstep(.3,.12,hy),0.,1.);
  yog*=smoothstep(-.35,.2,fbm(d*17.+5.,3)+kiyi*.2);
  float s=0.;
  s+=nokta(d,34.,yog*.55,.46)*.9;s+=nokta(d,83.,yog*.7,.6)*.7;s+=nokta(d,210.,yog*.8,1.)*.5;
  if(uYuz==6){s=s*1.05+nokta(d,430.,yog*.85,.85)*.75+nokta(d,900.,yog*.9,1.)*.5;}else s*=1.15;
  float doku=.35+1.1*smoothstep(-.2,.5,gn(d*700.).x)+.5*smoothstep(0.,.5,gn(d*1500.).x);
  float yol=pow(max(1.-abs(gn(d*31.+fbm(d*60.,2)*.9).x)*2.6,0.),26.)+.7*pow(max(1.-abs(gn(d*67.+fbm(d*90.,2)).x)*2.2,0.),22.);
  s=s*doku+yol*yog*yog*.28*(.3+doku);
  s*=smoothstep(.001,.006,h);
  oA=vec4(sqrt(clamp(col,0.,1.)),deniz*(1.-buz));
  oN=vec4(clamp(g*.055,-1.,1.)*.5+.5,sqrt(clamp(s*.42,0.,1.)));
}
//@ bulut
out vec4 o;uniform float uOkt;
const vec4 SIK[9]=vec4[9](vec4(.62,.52,.58,.17),vec4(-.62,.60,.50,.135),vec4(.1,-.62,.78,.2),vec4(-.75,-.45,-.48,.18),vec4(.68,-.3,-.67,.17),vec4(-.2,.35,-.915,.19),vec4(.93,.25,-.26,.15),vec4(-.93,.22,.29,.16),vec4(.25,.72,-.65,.22));
void main(){
  vec3 d=yon(),p=d;float goz=1.,kol=0.;
  for(int i=0;i<9;i++){vec3 c=normalize(SIK[i].xyz);float s=SIK[i].w,r=acos(clamp(dot(p,c),-1.,1.));
    if(r<s*2.4){float a=(c.y>0.?1.:-1.)*3.6*exp(-r*r/(s*s)*1.9)/(1.+1.5*r/s);
      p=p*cos(a)+cross(c,p)*sin(a)+c*dot(c,p)*(1.-cos(a));kol+=exp(-r*r/(s*s)*2.2);goz*=1.-.9*exp(-r*r/(s*s*.0022));}}
  for(int i=0;i<10;i++){vec3 g=gn(p*2.6+4.).yzw*.55+gn(p*7.+8.).yzw*.24+gn(p*17.+1.).yzw*.085;p=normalize(p+cross(p,g)*.0125);}
  float enl=d.y+fbm(d*2.+5.,3)*.2;
  float kus=.12*cos(enl*13.)+.10*smoothstep(.35,.75,abs(enl))-.13*smoothstep(.17,.0,abs(abs(enl)-.36));
  vec3 q=p*vec3(1.,1.35,1.);
  float k=fbmk(q*2.7+vec3(3,8,1),5,.55)*1.15+kus+kol*.15-.012;
  float ince=fbmk(q*11.+vec3(1,5,9)+fbm(d*20.,3)*.5,int(uOkt),.60);
  float yum=1.-abs(gn(d*95.+ince*2.).x)*1.7;yum+=.5*(1.-abs(gn(d*210.+ince*3.).x)*1.7);
  float c=k+ince*.62+(yum-.6)*.055*smoothstep(-.2,.15,k+.1);
  float a=smoothstep(.02,.60,c);a=pow(a,1.12);
  // acik denizde pamuk tarlalari
  float tar=smoothstep(.0,.35,fbm(d*6.+vec3(40),4))*smoothstep(.18,.62,fbmk(d*62.+ince,6,.68)+.08);
  a=max(a,tar*.75*smoothstep(.25,-.05,k));
  a*=goz;
  float tul=smoothstep(.12,.75,fbmk(p*vec3(5.,13.,5.)+vec3(17),6,.58)+.18+k*.35)*.42;
  o=vec4(a,tul,0,1);
}
//@ gaz
out vec4 o;
const vec4 GOZ[7]=vec4[7](vec4(.76,-.37,.53,.125),vec4(.30,-.40,.86,.05),vec4(-.86,.30,.42,.06),vec4(-.35,-.56,-.75,.075),vec4(.55,.42,-.72,.05),vec4(.92,.36,.15,.042),vec4(-.55,-.41,.73,.055));
float jet(float y){return sin(y*19.)*.6+sin(y*37.+1.3)*.42+sin(y*9.+.4)*.3;}
void main(){
  vec3 d=yon(),p=d;float leke=0.,hale=0.;
  for(int i=0;i<72;i++){
    float en=1.-smoothstep(.70,.95,abs(p.y));
    vec3 hiz=cross(vec3(0,1,0),p)*jet(p.y)*.85;
    vec3 g=gn(p*vec3(5.,9.,5.)+3.).yzw*.30+gn(p*vec3(12.,19.,12.)+7.).yzw*.20+gn(p*vec3(30.,42.,30.)+1.).yzw*.085+gn(p*vec3(70.,90.,70.)+1.).yzw*.03;
    hiz+=cross(p,g)*(.10+.42*pow(abs(cos(p.y*19.)),3.));
    for(int j=0;j<7;j++){vec3 c=normalize(GOZ[j].xyz);vec3 f=p-c;f.y*=1.75;float r=length(f)/GOZ[j].w;hiz+=cross(c,p)*(c.y>0.?-1.:1.)*exp(-r*r*.75)*9.*(j==0?1.:.7);}
    p=normalize(p-hiz*.00415);
  }
  for(int j=0;j<7;j++){vec3 c=normalize(GOZ[j].xyz);vec3 f=d-c;f.y*=1.75;f+=fbm(d*22.,3)*.018;float r=length(f)/GOZ[j].w;leke=max(leke,smoothstep(1.02,.62,r)*(j==0?1.:.55));hale=max(hale,exp(-pow((r-1.25)*3.2,2.)));}
  float y=p.y+fbm(p*vec3(2.,6.,2.),3)*.035;
  float b1=fbmk(vec3(2.,y*13.,1.),5,.62),b2=fbmk(vec3(7.,y*31.,4.),4,.6),b3=fbmk(vec3(p.x*3.,y*46.,p.z*3.),5,.62);
  float b=clamp(.5+b1*1.35+b2*.55+b3*.22,0.,1.);
  vec3 col=mix(vec3(.17,.095,.052),vec3(.42,.27,.155),smoothstep(.10,.42,b));
  col=mix(col,vec3(.62,.47,.31),smoothstep(.40,.60,b));
  col=mix(col,vec3(.76,.66,.51),smoothstep(.60,.90,b));
  col=mix(col,vec3(.36,.36,.36),smoothstep(.05,.35,fbm(vec3(3.,y*9.,8.),3))*.35);
  col*=1.+b3*.30+fbmk(p*vec3(26.,60.,26.),4,.6)*.13;
  col=mix(col,vec3(.36,.38,.40)*(1.+fbmk(p*14.,5,.6)*.5),smoothstep(.62,.90,abs(d.y)+fbm(d*6.,3)*.06)*.8);
  col=mix(col,vec3(.60,.27,.135)*(1.+fbmk(p*30.,4,.6)*.6),leke*.78);
  col=mix(col,vec3(.88,.83,.74),hale*.42);col=pow(col,vec3(1.38,1.42,1.46))*1.12;
  o=vec4(sqrt(clamp(col,0.,1.)),1);
}
//@ ay
out vec4 o;uniform float uOkt;
float krater(vec3 d,float f,float olas,float tohum,inout float isik){
  vec3 q=d*f;ivec3 c=ivec3(floor(q));float h=0.;
  for(int i=0;i<27;i++){ivec3 oo=ivec3(i%3-1,(i/3)%3-1,i/9-1);ivec3 ic=c+oo;vec3 r=h3(ic+int(tohum));
    vec3 m=vec3(ic)+r;float lm=length(m);if(abs(lm-f)>.5)continue;if(fract(r.x*13.7+r.y*3.1)>olas)continue;
    m*=f/lm;float R=mix(.10,.46,pow(fract(r.z*19.1),2.2));vec3 e=q-m;float x=length(e)/R;if(x>2.6)continue;
    float yas=fract(r.y*23.3);
    x*=1.+.09*gn(q*1.6/R*.5+r*9.).x;
    float cuk=x<1.?(mix(max(x*x,.12+.25*yas),x*x,.35)-1.)*1.05:0.;
    float kenar=.30*exp(-pow((x-1.)*(x<1.?5.5:2.7),2.));
    float tepe=(R>.3&&x<.3)?.28*exp(-x*x*50.):0.;
    h+=R*(cuk+kenar+tepe)*mix(1.,.30,yas)*.31;
    if(yas<.16&&x<2.6){float acr=atan(dot(e,cross(d,vec3(.3,.8,.5))),dot(e,vec3(.3,.8,.5)));isik+=exp(-x*1.5)*.6*(1.-yas*5.)+.25*exp(-x*1.1)*smoothstep(.2,.6,gn(vec3(acr*3.,r.x*40.,r.y*9.)).x);}
  }
  return h/f;
}
void main(){
  vec3 d=yon();float isik=0.,h=0.;
  float deniz=smoothstep(.02,.22,fbm(d*1.35+vec3(5,2,9)+fbm(d*3.,3)*.4,4));
  float f=2.6;float n=uOkt;
  for(int i=0;i<11;i++){if(float(i)>=n)break;float ol=i<3?.34:.55;h+=krater(d,f,ol*(i<4?mix(1.,.25,deniz):mix(1.,.72,deniz)),float(i*91+5),isik)*(i<2?.62:1.);f*=1.93;}
  h+=fbmk(d*3.,int(min(n+2.,10.)),.47)*.012*(1.-deniz*.6);
  h+=sirt(d*5.,6)*.004*(1.-deniz);
  float al=mix(.62,.30,deniz)*(1.+fbmk(d*9.,7,.65)*.45);
  al+=clamp(isik,0.,1.6)*.30;
  o=vec4(h,al,0,1);
}
//@ yeni
layout(location=0)out vec4 oA;layout(location=1)out vec4 oN;
uniform float uOkt;
float krt(vec3 d,float f,float ol){vec3 q=d*f;ivec3 c=ivec3(floor(q));float h=0.;for(int i=0;i<27;i++){ivec3 ic=c+ivec3(i%3-1,(i/3)%3-1,i/9-1);vec3 r=h3(ic+77);vec3 m=vec3(ic)+r;float lm=length(m);if(abs(lm-f)>.5||fract(r.x*13.7)>ol)continue;m*=f/lm;float R=mix(.09,.42,pow(r.z,2.));float x=length(q-m)/R;if(x>2.)continue;h+=R*((x<1.?(max(x*x,.3)-1.):0.)+.28*exp(-pow((x-1.)*4.,2.)))*.5*(1.-.6*r.y);}return h/f;}
vec4 yer(vec3 d){
  vec3 w=vec3(fbm(d*2.+1.,4),fbm(d*2.+7.,4),fbm(d*2.+13.,4));
  float buyuk=fbmk(d*1.5+w*.9+4.,7,.52);
  float vadi=abs(gn(d*1.25+w*.75+vec3(9,3,2)).x);float yer2=smoothstep(.0,.3,fbm(d*1.1+vec3(2,9,4),3)+.1);
  float kan=(1.-smoothstep(.0,.05,vadi+fbmk(d*18.+w,6,.6)*.03))*yer2;
  float h=buyuk*.05-kan*.034+sirt(d*4.5+w,int(uOkt)-2)*.017*smoothstep(-.1,.3,buyuk)+fbmk(d*24.+w*2.,int(uOkt)-3,.6)*.0035;
  h+=krt(d,4.,.4)*.5+krt(d,9.,.5)*.6+krt(d,21.,.5)*.8+krt(d,47.,.5)*.8;
  return vec4(h,kan,buyuk,w.x);
}
void main(){
  vec3 d=yon();float e=.0022;vec3 t1=normalize(cross(d,abs(d.y)<.9?vec3(0,1,0):vec3(1,0,0))),t2=cross(d,t1);
  vec4 a=yer(d);float hb=yer(normalize(d+t1*e)).x,hc=yer(normalize(d+t2*e)).x;
  vec3 g=(t1*(hb-a.x)+t2*(hc-a.x))/e;
  float ay=fbmk(d*30.,6,.64),toz=fbmk(d*vec3(3.,5.,3.)+a.w*2.+8.,6,.55);
  vec3 col=mix(vec3(.17,.105,.075),vec3(.44,.255,.15),smoothstep(-.32,.22,toz+ay*.25));
  col=mix(col,vec3(.60,.42,.29),smoothstep(.06,.42,toz+a.z*.5+ay*.1));
  col=mix(col,vec3(.12,.088,.075),smoothstep(.12,.42,fbmk(d*2.2+a.w+17.,7,.58))*.75);
  col=mix(col,col*.72,a.y);col*=1.+ay*.42;
  float enl=abs(d.y)+fbmk(d*7.,6,.6)*.07;
  col=mix(col,vec3(.82,.82,.80),smoothstep(.86,.885,enl));
  oA=vec4(sqrt(clamp(col,0.,1.)),0);oN=vec4(clamp(g*.8,-1.,1.)*.5+.5,0);
}
//@ gok
out vec4 o;uniform vec3 uGK,uGM;
void main(){
  vec3 d=yon();float en=asin(dot(d,uGK));float m=dot(d,uGM)*.5+.5;
  float bul=exp(-pow(acos(clamp(dot(d,uGM),-1.,1.))/.36,2.))*.7;
  float gen=mix(.095,.17,pow(m,3.))+bul*.13;
  float ku=fbmk(d*3.+2.,7,.55);
  float yog=exp(-pow((en+ku*.09)/gen,2.))*(.30+.9*pow(m,2.2))+bul*.55;
  yog*=.75+fbmk(d*9.,7,.62)*1.1;
  float toz=fbmk(d*4.5+fbm(d*8.,4)*.7+9.,8,.58)+.55*exp(-pow((en+.015+fbm(d*5.,4)*.09)/.045,2.));
  toz=smoothstep(.10,.52,toz)*exp(-pow(en/.2,2.));
  vec3 col=mix(vec3(.50,.62,.95),vec3(1.,.87,.73),clamp(bul*1.2+pow(m,2.5)*.65,0.,1.))*max(yog,0.);
  col*=mix(vec3(1),vec3(.10,.065,.045),toz*.93);
  float buls=smoothstep(.55,.9,fbmk(d*13.+4.,5,.6)+.42)*exp(-pow(en/.06,2.));col+=vec3(.9,.25,.3)*buls*.12*(1.-toz);
  col+=vec3(.012,.014,.02)*(1.+ku);
  o=vec4(sqrt(max(col,0.)*.5),1);
}
