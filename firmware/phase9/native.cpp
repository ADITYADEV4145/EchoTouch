#include "controller.hpp"
extern "C" {
void* wearable_new(Drive d,uint32_t id,uint64_t boot,int dry,int ready){return new phase9::Controller(d,id,boot,dry,ready);}
void wearable_delete(void*p){auto*c=static_cast<phase9::Controller*>(p);c->stop();delete c;}
void wearable_tick(void*p,uint32_t now){static_cast<phase9::Controller*>(p)->tick(now);}
void wearable_command(void*p,const uint8_t*in,int n,uint32_t now,int authorized,uint8_t*out){static_cast<phase9::Controller*>(p)->command(in,n,now,authorized,out);}
void wearable_controls(void*p,int a,int b,uint32_t now){static_cast<phase9::Controller*>(p)->controls(a,b,now);}
int wearable_button(void*p,uint32_t now,uint8_t*out){return static_cast<phase9::Controller*>(p)->next_button(now,out);}
void wearable_disconnect(void*p){static_cast<phase9::Controller*>(p)->disconnect();}
int wearable_mask(void*p){return static_cast<phase9::Controller*>(p)->wrist.mask;}
int wearable_fault_event(void*p,uint32_t now,uint8_t*out){return static_cast<phase9::Controller*>(p)->next_fault(now,out);}
void wearable_fault(void*p){static_cast<phase9::Controller*>(p)->fail(20,true);}
}
