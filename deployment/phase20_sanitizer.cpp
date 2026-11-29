// Host-only v4 + inherited v3/legacy core. No physical driver callback exists.
#include "../firmware/phase15/controller.hpp"
#include <cassert>
#include <cstdio>
static int off(const uint8_t* a) {for(int i=0;i<4;++i) assert(a[i]==0); return 1;}
static int persist() {return 1;}
int main() {
 uint32_t seed=20077;
 auto next=[&](){seed=seed*1664525u+1013904223u;return seed;};
 for(unsigned boot=1;boot<=100;++boot){
  auto*c=new phase15::Controller(off,persist,1,boot,true,false);
  for(unsigned n=0;n<100;++n){
   uint8_t in[80],out[40]={};for(auto&b:in)b=uint8_t(next()>>16);
   c->command(in,int(next()%81),n*10,false,out);
   c->controls(false,false,n*10);assert(c->mask()==0);
   if(n%7==0)c->disconnect();
  }
  c->stop();delete c;
 }
 std::puts("PASS:100 v4 boots,10000 unauthorized malformed packets,zero requested amplitudes");
}
