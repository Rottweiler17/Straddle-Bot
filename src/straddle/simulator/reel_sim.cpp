// out: per config: day,pnl,n,wins,cost. $ per 0.01 lots (1 oz). usage: reel file mode(ticks|m1) shift t0 t1 < cfg
// S gap stop trailstart trail fill spread : straddle; fill 0 market quote,1 exact price. spread<0 recorded
// G step target loss fill spread           : stop grid both ways, basket exit at target / loss, 20 levels a side
#include <cstdio>
#include <cstdint>
#include <cmath>
#include <vector>
#include <map>
#include <array>
#include <cstring>
#include <cstdlib>
#include <algorithm>
using namespace std; struct T{int64_t t;double b,a;}; struct B{double t,o,h,l,c,s;};
int main(int n,char**v){vector<T>k;FILE*f=fopen(v[1],"rb");_fseeki64(f,0,2);size_t z=_ftelli64(f);_fseeki64(f,0,0);
 int64_t t0=atoll(v[4]),t1=atoll(v[5]);
 if(!strcmp(v[2],"ticks")){k.resize(z/24);fread(k.data(),24,k.size(),f);if(t1){vector<T>q;for(auto&x:k)if(x.t>=t0&&x.t<t1)q.push_back(x);k.swap(q);}}
 else{vector<B>b(z/48);fread(b.data(),48,b.size(),f);for(auto&x:b){double q[4]={x.o,x.c>=x.o?x.l:x.h,x.c>=x.o?x.h:x.l,x.c};for(int g=0;g<3;g++){int m=max(1,(int)ceil(fabs(q[g+1]-q[g])/.15));for(int s=g?1:0;s<=m;s++){double p=q[g]+(q[g+1]-q[g])*s/m;k.push_back({(int64_t)((x.t+atoll(v[3]))*1000+(g*m+s)*59000LL/(3*m)),p,p+x.s});}}}}
 char ty;int id=0;while(scanf(" %c",&ty)==1){map<int64_t,array<double,3>>D;double c[6];int m=ty=='S'?6:5;for(int i=0;i<m;i++)scanf("%lf",c+i);bool ex=c[m-2]>0;double sp=c[m-1];double cum=0,pk=0,dd=0;
  auto add=[&](int64_t t,double x){auto&d=D[t/86400000];d[0]+=x;d[1]++;d[2]+=x>0;cum+=x;pk=max(pk,cum);dd=max(dd,pk-cum);};
  if(ty=='S'){int pos=0;double e=0,sl=0,bs=0,ss=0;bool w=false;int64_t pl=0;
   for(auto&q:k){double b=q.b,a=sp>=0?b+sp:q.a;int h=q.t/3600000%24;
    if(pos){double px=pos>0?b:a;if(pos*(px-sl)<=0){add(q.t,pos*((ex?sl:px)-e));pos=0;w=false;continue;}
     if(h>=23){add(q.t,pos*(px-e));pos=0;continue;} if(pos*(px-e)>=c[2]){double x=px-pos*c[3];if(pos*(x-sl)>0)sl=x;}continue;}
    if(h<1||h>=22||a-b>.6){w=false;continue;}
    if(!w){bs=a+c[0];ss=b-c[0];w=true;pl=q.t;continue;}
    if(a>=bs){pos=1;e=ex?bs:a;sl=e-c[1];}else if(b<=ss){pos=-1;e=ex?ss:b;sl=e+c[1];}
    else if(q.t-pl>60000)w=false;}
  }else{int nl=0,ns=0;double sl=0,ss=0,mid=0;bool w=false;
   for(auto&q:k){double b=q.b,a=sp>=0?b+sp:q.a;int h=q.t/3600000%24;
    if(w){while(nl<20&&a>=mid+(nl+1)*c[0]){nl++;sl+=ex?mid+nl*c[0]:a;}while(ns<20&&b<=mid-(ns+1)*c[0]){ns++;ss+=ex?mid-ns*c[0]:b;}
     double p=nl*b-sl+ss-ns*a;if((nl+ns)&&(p>=c[1]||p<=-c[2]||h>=23)){add(q.t,p);w=false;nl=ns=0;sl=ss=0;}else if(h>=23)w=false;continue;}
    if(h<1||h>=22||a-b>.6)continue;mid=(a+b)/2;w=true;}
  }
  double s=0,N=0,W=0;int up=0;for(auto&d:D){s+=d.second[0];N+=d.second[1];W+=d.second[2];up+=d.second[0]>0;}
  printf("%d %.1f %.0f %.1f %.1f %d %d\n",id++,s,N,N?100*W/N:0,dd,up,(int)D.size());}
}
