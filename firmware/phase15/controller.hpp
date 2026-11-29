#pragma once
// Additive v4 controller. Reuses audited v3 endian/CRC/button definitions, not v3 semantics.
#include "../phase9/controller.hpp"
namespace phase15 {
using phase9::crc; using phase9::put16; using phase9::put32; using phase9::get64;
constexpr int SIZE=40;
enum Op:uint8_t{HELLO=1,CAPS,PLAY,CANCEL,STOP,HEARTBEAT,STATUS,BUTTON,ACK,REJECT,FAULT,ENABLE_BENCH,EVENT_ACK,DISABLE,SHUTDOWN_CMD,WATCHDOG_EXPIRED};
enum State:uint8_t{BOOT,SAFE_IDLE,CONNECTED,BENCH_TEST,ENABLED,FAULT_STATE,SHUTDOWN};
enum Result:uint8_t{OK,DUPLICATE,INVALID,SESSION,STALE,LOCKED,PRIORITY,DUTY,DRIVER,SEQUENCE,BUSY};
using Drive=int (*)(const uint8_t*); // four independently requested RTP amplitudes; zero always off
using Persist=int (*)(); // persist emergency latch; no remote clear callback exists
struct Channel {uint32_t start=0,last_start=0,on_since=0,expiry=0;uint16_t duration=0;uint8_t pattern=0,amp=0,priority=0;bool started=false;};
struct Controller {
 Drive drive;Persist persist;State state=BOOT;uint32_t device,session=0,session_counter=0,last=0,lease=0;
 uint64_t boot;uint16_t sequence=0;bool have_sequence=false,dry,ready,emergency=false,hard=false;
 uint32_t fault=0,reported_fault=0;bool watchdog_event=false;
 std::array<Channel,4> channels{};std::array<uint8_t,4> amplitudes{};
 std::array<uint8_t,1000> duty{};uint16_t duty_cursor=0;int used=0;std::array<uint8_t,40> previous{};
 phase9::ButtonState buttons[2];std::array<phase9::Event,8> events{};
 uint8_t head=0,count=0;uint32_t next_event=0;
 Controller(Drive d,Persist p,uint32_t id,uint64_t nonce,bool is_dry=true,bool physical_ready=false,
            bool persisted_latch=false,bool persistence_valid=true):drive(d),persist(p),device(id),boot(nonce),dry(is_dry),ready(physical_ready),emergency(persisted_latch){
  if(!drive||!persist||!device||!boot||!drive(amplitudes.data())||!persistence_valid){hard=true;fault=1;state=FAULT_STATE;}
  else state=SAFE_IDLE;
 }
 uint8_t mask()const{uint8_t m=0;for(int i=0;i<4;++i)if(amplitudes[i])m|=1<<i;return m;}
 bool active()const{for(auto&c:channels)if(c.pattern)return true;return false;}
 void stop(){for(auto&c:channels)c.pattern=0;amplitudes.fill(0);if(drive&&!drive(amplitudes.data())){hard=true;fault=2;}if(state!=SHUTDOWN)state=hard?FAULT_STATE:(session?CONNECTED:SAFE_IDLE);}
 void fail(uint32_t code,bool permanent=false){hard|=permanent;fault=code;stop();state=FAULT_STATE;}
 void disconnect(){stop();session=0;if(!hard&&state!=SHUTDOWN)state=SAFE_IDLE;}
 void emergency_stop(){stop();if(emergency)return;emergency=true;if(!persist||!persist())fail(3,true);}
 static bool pulse(uint8_t pattern,uint32_t age){
  if(pattern<=3)return age<150;
  if(pattern==4)return age<80||(age>=160&&age<240);
  if(pattern==5)return age<40||(age>=80&&age<120)||(age>=160&&age<200);
  if(pattern==6)return age<40||(age>=80&&age<120);
  return age<40;
 }
 static uint16_t limit(uint8_t p){return p<=3?150:p==4?240:p==5?200:p==6?120:40;}
 void tick(uint32_t now){
  uint32_t delta=now-last;uint8_t old=mask();
  if(delta>0x7fffffff){fail(4);last=now;return;}
  // At most1000 iterations; charge all elapsed held-output time conservatively.
  uint32_t steps=std::min(delta,uint32_t(1000));
  for(uint32_t i=steps;i>0;--i){auto slot=duty_cursor;duty_cursor=(duty_cursor+1)%1000;used-=duty[slot];duty[slot]=old?1:0;used+=duty[slot];}
  if((active()&&delta>20)||(state==BENCH_TEST&&int32_t(lease-now)<=0)){
   watchdog_event=true;fail(5);last=now;return;
  }
  last=now;
  std::array<uint8_t,4> desired{};
  for(int i=0;i<4;++i){auto&c=channels[i];uint32_t age=now-c.start;
   if(c.pattern&&(age>=c.duration||int32_t(c.expiry-now)<=0))c.pattern=0;
   if(state==BENCH_TEST&&c.pattern&&pulse(c.pattern,age))desired[i]=c.amp;
   if(desired[i]&&!amplitudes[i])c.on_since=now;
   if(desired[i]&&amplitudes[i]&&now-c.on_since>=150){desired[i]=0;c.pattern=0;}
  }
  if(used>=400){desired.fill(0);for(auto&c:channels)c.pattern=0;}
  if(desired!=amplitudes){amplitudes=desired;if(!drive(amplitudes.data()))fail(6,true);}
 }
 void event(uint8_t button,uint8_t kind,uint32_t now){
  if(count==events.size()||next_event==0xffffffff){fail(7);return;}
  events[(head+count)%events.size()]={++next_event,now,button,kind,0};++count;
 }
 void controls(bool a,bool b,uint32_t now){
  tick(now);bool input[2]={a,b};
  for(int i=0;i<2;++i){auto&v=buttons[i];
   if(input[i]!=v.raw){v.raw=input[i];v.changed=now;}
   if(v.raw!=v.stable&&now-v.changed>=30){v.stable=v.raw;
    if(v.stable){v.pressed=now;v.long_sent=v.stuck_sent=false;if(i==1){stop();event(2,2,now);}}
    else if(!v.long_sent&&now-v.pressed<800&&i==0)event(1,1,now);
   }
   if(v.stable&&!v.long_sent&&now-v.pressed>=800){v.long_sent=true;emergency_stop();event(i+1,3,now);}
   if(v.stable&&!v.stuck_sent&&now-v.pressed>=5000){v.stuck_sent=true;emergency_stop();event(i+1,5,now);}
  }
  if(buttons[0].stable&&buttons[1].stable&&!emergency){emergency_stop();event(3,4,now);}
 }
 void response(uint8_t*out,uint8_t op,uint16_t seq,uint32_t now,uint32_t value){
  std::memset(out,0,40);out[0]='E';out[1]='9';out[2]=4;out[3]=op;put32(out+4,device);put32(out+8,boot);put32(out+12,boot>>32);put32(out+16,session);put16(out+20,seq);put32(out+22,now);
  out[29]=mask();put16(out+32,(dry?1:0)|(ready?2:0)|(state==BENCH_TEST?4:0)|(fault?8:0)|(emergency?16:0)|32);
  if(op==STATUS)put16(out+26,state);
  put32(out+34,value);put16(out+38,crc(out,38));
 }
 void command(const uint8_t*p,int size,uint32_t now,bool authorized,uint8_t*out){
  tick(now);uint16_t seq=size==40?u16(p+20):0;uint8_t op=size==40?p[3]:0,result=OK;
  if(size!=40||p[0]!='E'||p[1]!='9'||p[2]!=4||crc(p,38)!=u16(p+38)){fail(8);response(out,REJECT,seq,now,INVALID);return;}
  if(op==STOP||op==DISABLE){stop();response(out,ACK,seq,now,OK);return;}
  if(!authorized){fail(9);response(out,REJECT,seq,now,LOCKED);return;}
  bool empty=!u16(p+26)&&!p[28]&&!p[29]&&!p[30]&&!p[31]&&!u16(p+32);
  if(op==HELLO){
   stop();if(!empty||hard||state==SHUTDOWN||buttons[0].raw||buttons[1].raw||session_counter==0xffffffff){response(out,REJECT,seq,now,LOCKED);return;}
   session=++session_counter;have_sequence=false;fault=reported_fault=0;state=CONNECTED;
   response(out,CAPS,seq,now,u32(p+34));put16(out+26,1500);put16(out+38,crc(out,38));return;
  }
  if(u32(p+4)!=device||get64(p+8)!=boot||u32(p+16)!=session||!session){fail(10);result=SESSION;}
  else if(op<PLAY||op>SHUTDOWN_CMD||op==BUTTON||op==ACK||op==REJECT||op==FAULT){fail(11);result=INVALID;}
  else if(op!=PLAY&&(!empty||(op!=EVENT_ACK&&op!=CANCEL&&u32(p+34)))){fail(11);result=INVALID;}
  else if(have_sequence&&seq==sequence){if(std::memcmp(previous.data(),p,40)==0){response(out,ACK,seq,now,DUPLICATE);return;}fail(12);result=SEQUENCE;}
  else if(!seq||(have_sequence&&seq<sequence)){fail(12);result=SEQUENCE;}
  else if(int32_t(u32(p+22)-now)<=0||int32_t(u32(p+22)-now)>250){fail(13);result=STALE;}
  else if(op==STATUS){}
  else if(hard||state==SHUTDOWN){result=DRIVER;}
  else if(op==EVENT_ACK){if(count&&events[head].id==u32(p+34)){head=(head+1)%events.size();--count;}else result=INVALID;}
  else if(op==SHUTDOWN_CMD){stop();hard=true;state=SHUTDOWN;}
  else if(op==ENABLE_BENCH){
   if(emergency||fault||now<1000||buttons[0].raw||buttons[1].raw||(!dry&&!ready))result=LOCKED;
   else{stop();state=BENCH_TEST;lease=now+250;}
  }
  else if(op==CANCEL){
   uint32_t pattern=u32(p+34);
   if(pattern>7){fail(11);result=INVALID;}
   else{for(int i=0;i<4;++i)if(!pattern||channels[i].pattern==pattern){channels[i].pattern=0;amplitudes[i]=0;}
    if(!drive(amplitudes.data())){fail(6,true);result=DRIVER;}}
  }
  else if(state!=BENCH_TEST||emergency){result=LOCKED;}
  else if(op==PLAY){
   uint8_t pat=p[28],mask=p[29],amp=p[30],pri=p[31];uint16_t duration=u16(p+26),flags=u16(p+32);
   if(pat<1||pat>7||!mask||mask>15||!duration||duration>limit(pat)||!amp||amp>102||pri>2||flags>1||u32(p+34)||
      (flags&& (pat!=1||(mask&(mask-1))||duration>100))){fail(14);result=INVALID;}
   else if(used+duration>400)result=DUTY;
   else{
    for(int i=0;i<4;++i)if(mask&(1<<i)){auto&c=channels[i];
     if(c.pattern&&pri<=c.priority)result=PRIORITY;
     else if(c.started&&now-c.last_start<200&&!(c.pattern&&pri>c.priority))result=BUSY;
    }
    if(result==OK){for(int i=0;i<4;++i)if(mask&(1<<i)){auto&c=channels[i];c.start=c.last_start=now;c.expiry=u32(p+22);c.started=true;c.duration=duration;c.pattern=pat;c.amp=amp;c.priority=pri;}
     lease=u32(p+22);tick(now);
    }
   }
  }
  if(hard&&state!=SHUTDOWN&&result==OK&&op!=STATUS){stop();state=FAULT_STATE;result=DRIVER;}
  if(result==OK){sequence=seq;have_sequence=true;std::memcpy(previous.data(),p,40);if(op==HEARTBEAT||op==ENABLE_BENCH||op==PLAY)lease=u32(p+22);}
  response(out,result==OK?(op==STATUS?STATUS:ACK):REJECT,seq,now,op==STATUS?fault:result);
 }
 bool next_fault(uint32_t now,uint8_t*out){if(!fault||fault==reported_fault||!session)return false;reported_fault=fault;response(out,watchdog_event?WATCHDOG_EXPIRED:FAULT,0,now,fault);watchdog_event=false;return true;}
 bool next_button(uint32_t now,uint8_t*out){if(!count||!session)return false;auto&e=events[head];if(e.attempts&&now-e.time<100)return false;if(e.attempts>=3){fail(15);return false;}++e.attempts;e.time=now;response(out,BUTTON,0,now,e.id);out[28]=e.kind;out[29]=e.button;put16(out+38,crc(out,38));return true;}
};
}
