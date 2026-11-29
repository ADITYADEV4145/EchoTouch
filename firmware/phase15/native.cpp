#include "controller.hpp"
extern "C" {
void* wristband_new(phase15::Drive d,phase15::Persist p,uint32_t id,uint64_t boot,int dry,int ready,int latched,int valid){return new phase15::Controller(d,p,id,boot,dry,ready,latched,valid);}
void wristband_delete(void*p){auto*c=static_cast<phase15::Controller*>(p);c->stop();delete c;}
void wristband_tick(void*p,uint32_t now){static_cast<phase15::Controller*>(p)->tick(now);}
void wristband_controls(void*p,int a,int b,uint32_t now){static_cast<phase15::Controller*>(p)->controls(a,b,now);}
void wristband_disconnect(void*p){static_cast<phase15::Controller*>(p)->disconnect();}
int wristband_mask(void*p){return static_cast<phase15::Controller*>(p)->mask();}
int wristband_state(void*p){return static_cast<phase15::Controller*>(p)->state;}
void wristband_fault(void*p){static_cast<phase15::Controller*>(p)->fail(99,true);}
void wristband_command(void*p,const uint8_t*b,int n,uint32_t now,int authorized,uint8_t*out){static_cast<phase15::Controller*>(p)->command(b,n,now,authorized,out);}
int wristband_button(void*p,uint32_t now,uint8_t*out){return static_cast<phase15::Controller*>(p)->next_button(now,out);}
int wristband_fault_event(void*p,uint32_t now,uint8_t*out){return static_cast<phase15::Controller*>(p)->next_fault(now,out);}
}
