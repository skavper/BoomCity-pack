// ray scene.bin out.rgba w h ss  ex ey ez  tx ty tz  fov  sunx suny sunz  fog
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
typedef struct{float a[3],b[3],f[6][6];}Box; int W,H,L,nb,nt; unsigned short*id; int*cn; Box**bx; unsigned char*tx;
static int inbox(Box*b,const float*o,const float*d,float*T,float*col,int*face){ float t0=-1e9,t1=1e9;int f0=0,f1=0; for(int i=0;i<3;i++){float a=b->a[i]/16,c=b->b[i]/16; if(fabsf(d[i])<1e-9f){if(o[i]<a||o[i]>c)return 0;continue;} float p=(a-o[i])/d[i],q=(c-o[i])/d[i];int s=0;if(p>q){float t=p;p=q;q=t;s=1;} static const int LO[3]={4,0,2},HI[3]={5,1,3}; if(p>t0){t0=p;f0=s?HI[i]:LO[i];} if(q<t1){t1=q;f1=s?LO[i]:HI[i];}}
 if(t0>t1+1e-6f||t1<0)return 0; for(int k=0;k<2;k++){float t=k?t1:t0;int f=k?f1:f0; if(t<1e-4f)continue; float*F=b->f[f]; if(F[0]<0)continue; float p[3];for(int i=0;i<3;i++)p[i]=(o[i]+d[i]*t-b->a[i]/16)/fmaxf((b->b[i]-b->a[i])/16,1e-6f); float u,v; switch(f){case 1:u=p[0];v=p[2];break;case 0:u=p[0];v=1-p[2];break;case 2:u=1-p[0];v=1-p[1];break;case 3:u=p[0];v=1-p[1];break;case 4:u=p[2];v=1-p[1];break;default:u=1-p[2];v=1-p[1];}
  for(int r=(int)F[5];r>0;r-=90){float z=u;u=v;v=1-z;} int X=(int)(F[1]+u*(F[3]-F[1])),Y=(int)(F[2]+v*(F[4]-F[2])); X=X<0?0:X>15?15:X;Y=Y<0?0:Y>15?15:Y; unsigned char*c=tx+((int)F[0]*256+Y*16+X)*4; if(c[3]<30)continue; *T=t;for(int i=0;i<4;i++)col[i]=c[i]/255.f;*face=f;return 1;} return 0;}
static int cast(const float*o,const float*d,float max,float*T,float*col,int*face,int skipglass){ int c[3],st[3];float tm[3],td[3];float t=0; float lim[3]={W,H,L}; float en=0,ex=max; for(int i=0;i<3;i++){if(fabsf(d[i])<1e-9f){if(o[i]<0||o[i]>=lim[i])return 0;continue;}float p=-o[i]/d[i],q=(lim[i]-o[i])/d[i];if(p>q){float z=p;p=q;q=z;}if(p>en)en=p;if(q<ex)ex=q;} if(en>=ex)return 0; t=en+1e-4f;
 for(int i=0;i<3;i++){float p=o[i]+d[i]*t;c[i]=(int)floorf(p);st[i]=d[i]>0?1:-1;td[i]=fabsf(d[i])<1e-9f?1e9f:fabsf(1/d[i]);tm[i]=fabsf(d[i])<1e-9f?1e9f:((c[i]+(d[i]>0))-o[i])/d[i];}
 while(t<ex){ if(c[0]<0||c[1]<0||c[2]<0||c[0]>=W||c[1]>=H||c[2]>=L)return 0; int b=id[(c[1]*L+c[2])*W+c[0]]; if(cn[b]){float lo[3]={o[0]-c[0],o[1]-c[1],o[2]-c[2]};float best=1e9,q,cc[4];int f; for(int k=0;k<cn[b];k++)if(inbox(&bx[b][k],lo,d,&q,cc,&f)&&q<best&&!(skipglass&&cc[3]<.9f)){best=q;memcpy(col,cc,16);*face=f;} if(best<1e8&&best<max){*T=best;return 1;}}
  int a=tm[0]<tm[1]?(tm[0]<tm[2]?0:2):(tm[1]<tm[2]?1:2); t=tm[a];tm[a]+=td[a];c[a]+=st[a];} return 0;}
static float rnd(unsigned*s){*s=*s*1664525u+1013904223u;return (*s>>8)/16777216.f;}
int main(int n,char**v){FILE*f=fopen(v[1],"rb");int h[5];fread(h,4,5,f);W=h[0];H=h[1];L=h[2];nb=h[3];nt=h[4];id=malloc(2l*W*H*L);fread(id,2,(long)W*H*L,f);cn=malloc(4*nb);bx=malloc(8*nb);for(int i=0;i<nb;i++){fread(cn+i,4,1,f);bx[i]=malloc(sizeof(Box)*(cn[i]+1));fread(bx[i],sizeof(Box),cn[i],f);}tx=malloc(nt*1024);fread(tx,1024,nt,f);fclose(f);
 int w=atoi(v[3]),hh=atoi(v[4]),ss=atoi(v[5]);float e[3],g[3],sun[3],fov=atof(v[12]),fog=atof(v[16]);for(int i=0;i<3;i++){e[i]=atof(v[6+i]);g[i]=atof(v[9+i])-e[i];sun[i]=atof(v[13+i]);}
 float l=sqrtf(g[0]*g[0]+g[1]*g[1]+g[2]*g[2]);for(int i=0;i<3;i++)g[i]/=l;l=sqrtf(sun[0]*sun[0]+sun[1]*sun[1]+sun[2]*sun[2]);for(int i=0;i<3;i++)sun[i]/=l;
 float r[3]={-g[2],0,g[0]};l=sqrtf(r[0]*r[0]+r[2]*r[2]);r[0]/=l;r[2]/=l;float u[3]={r[1]*g[2]-r[2]*g[1],r[2]*g[0]-r[0]*g[2],r[0]*g[1]-r[1]*g[0]};float k=tanf(fov*.0087266f);
 unsigned char*out=malloc(w*hh*4);static const float N[6][3]={{0,-1,0},{0,1,0},{0,0,-1},{0,0,1},{-1,0,0},{1,0,0}};
 #pragma omp parallel for schedule(dynamic)
 for(int y=0;y<hh;y++){unsigned sd=y*7919+13;for(int x=0;x<w;x++){float A[4]={0};for(int s=0;s<ss*ss;s++){float px=((x+(s%ss+.5f)/ss)/w*2-1)*k,py=(1-(y+(s/ss+.5f)/ss)/hh*2)*k*hh/w;float d[3];for(int i=0;i<3;i++)d[i]=g[i]+r[i]*px+u[i]*py;l=sqrtf(d[0]*d[0]+d[1]*d[1]+d[2]*d[2]);for(int i=0;i<3;i++)d[i]/=l;
   float C[4]={0},rem=1;float o[3]={e[0],e[1],e[2]};float tot=0;for(int b=0;b<6&&rem>.02f;b++){float T,c[4];int fc;if(!cast(o,d,600,&T,c,&fc,0))break;tot+=T;float p[3];for(int i=0;i<3;i++)p[i]=o[i]+d[i]*T+N[fc][i]*2e-3f;float nl=fmaxf(0,N[fc][0]*sun[0]+N[fc][1]*sun[1]+N[fc][2]*sun[2]),q,cc[4];int f2;if(nl>0&&cast(p,sun,300,&q,cc,&f2,1))nl=0;
     float ao=0;for(int j=0;j<4;j++){float dd[3];do{for(int i=0;i<3;i++)dd[i]=rnd(&sd)*2-1;}while(dd[0]*dd[0]+dd[1]*dd[1]+dd[2]*dd[2]>1);for(int i=0;i<3;i++)dd[i]+=N[fc][i]*1.02f;l=sqrtf(dd[0]*dd[0]+dd[1]*dd[1]+dd[2]*dd[2]);for(int i=0;i<3;i++)dd[i]/=l;ao+=!cast(p,dd,7,&q,cc,&f2,1);}ao/=4;
     float amb=(.16f+.34f*ao)*(fc==1?1.1f:fc<4?.95f:.85f);float li[3]={amb*.86f+nl*1.25f,amb*.92f+nl*.93f,amb*1.25f+nl*.62f};float al=c[3]>.95f?1:c[3]*.75f+.1f;float fg=1-expf(-tot*fog);float FC[3]={.93f,.60f,.42f};for(int i=0;i<3;i++)C[i]+=rem*al*(c[i]*li[i]*(1-fg)+FC[i]*fg);C[3]+=rem*al;rem*=1-al;for(int i=0;i<3;i++)o[i]=o[i]+d[i]*(T+1e-3f);}
   for(int i=0;i<4;i++)A[i]+=C[i];}float a=A[3]/(ss*ss);for(int i=0;i<3;i++){float c=a>0?A[i]/(ss*ss)/a:0;c=c/(1+c*.18f)*1.18f;out[(y*w+x)*4+i]=c>1?255:c*255;}out[(y*w+x)*4+3]=a*255;}}
 f=fopen(v[2],"wb");fwrite(out,4,w*hh,f);return 0;}
