#pragma once
// Extends existing v2 timing/duty core; v2 wire semantics remain unchanged.
#include "../core/wrist.cpp"

namespace phase9 {
constexpr int SIZE=40;
enum Op:uint8_t {HELLO=1,CAPS,START,CANCEL,STOP,HEARTBEAT,STATUS,BUTTON,ACK,REJECT,FAULT,ENABLE,EVENT_ACK};
enum Result:uint8_t {OK=0,DUPLICATE,INVALID,SESSION,STALE,LOCKED,PRIORITY,DUTY,DRIVER,SEQUENCE,BUSY};
inline uint16_t crc(const uint8_t*p,int n){uint16_t c=0xffff;for(int i=0;i<n;++i){c^=uint16_t(p[i])<<8;for(int j=0;j<8;++j)c=(c&0x8000)?uint16_t((c<<1)^0x1021):uint16_t(c<<1);}return c;}
inline void put16(uint8_t*p,uint16_t v){p[0]=v;p[1]=v>>8;}
inline void put32(uint8_t*p,uint32_t v){put16(p,v);put16(p+2,v>>16);}
inline uint64_t get64(const uint8_t*p){return uint64_t(u32(p))|(uint64_t(u32(p+4))<<32);}
struct Event{uint32_t id=0,time=0;uint8_t button=0,kind=0,attempts=0;};
struct ButtonState {bool raw=false,stable=false,long_sent=false,stuck_sent=false;uint32_t changed=0,pressed=0;};
struct Controller {
    Wrist wrist;
    uint32_t device,session=0,session_counter=0,last=0,last_start=0,clock=0;
    uint64_t boot;
    uint16_t sequence=0;
    uint8_t priority=0;
    bool enabled=false,hard_fault=false,need_release=false,have_sequence=false,have_start=false;
    bool dry_run,physical_ready,io_authorized=false,startup_locked=true;
    uint32_t fault=0,next_event=0,ready_after=1000,reported_fault=0;
    std::array<uint8_t,SIZE> previous{};
    std::array<Event,8> events{};
    uint8_t event_head=0,event_count=0;
    ButtonState buttons[2];
    explicit Controller(Drive drive,uint32_t id,uint64_t nonce,bool dry=true,bool ready=false):wrist(drive),device(id),boot(nonce),dry_run(dry),physical_ready(ready){
        if(!id||!nonce||!drive(0,0)){hard_fault=true;fault=1;}
    }
    void stop(){wrist.disarm();enabled=false;}
    void fail(uint32_t reason,bool permanent=false){stop();fault=reason;hard_fault|=permanent;}
    void disconnect(){stop();session=0;io_authorized=false;}
    void tick(uint32_t now){
        if((wrist.mask||wrist.pattern)&&uint32_t(now-last)>20)fail(2);
        if(uint32_t(now-last)>500 && wrist.used){ready_after=now+1000;startup_locked=true;}
        if(startup_locked&&int32_t(now-ready_after)>=0)startup_locked=false;
        last=now;clock=now;wrist.tick(now);
        if(wrist.state!=2) enabled=false;
        if(wrist.state==4)fail(3,true);
    }
    void event(uint8_t button,uint8_t kind,uint32_t now){
        if(event_count==events.size()||next_event==0xffffffff){fail(4);return;}
        Event&e=events[(event_head+event_count)%events.size()];e={++next_event,now,button,kind,0};++event_count;
    }
    void controls(bool b1,bool b2,uint32_t now){
        tick(now);bool input[2]={b1,b2};
        for(int i=0;i<2;++i){auto&b=buttons[i];
            if(input[i]!=b.raw){b.raw=input[i];b.changed=now;}
            if(b.raw!=b.stable && uint32_t(now-b.changed)>=30){
                b.stable=b.raw;
                if(b.stable){b.pressed=now;b.long_sent=b.stuck_sent=false;if(i==1){stop();event(2,2,now);}}
                else if(!b.long_sent && uint32_t(now-b.pressed)<800 && i==0)event(1,1,now);
            }
            if(b.stable && !b.long_sent && uint32_t(now-b.pressed)>=800){stop();need_release=true;b.long_sent=true;event(i+1,3,now);}
            if(b.stable && !b.stuck_sent && uint32_t(now-b.pressed)>=5000){stop();need_release=true;b.stuck_sent=true;event(i+1,5,now);}
        }
        if(buttons[0].stable&&buttons[1].stable&&!need_release){stop();need_release=true;event(3,4,now);}
    }
    void response(uint8_t*out,uint8_t op,uint16_t seq,uint32_t now,uint32_t value){
        std::memset(out,0,SIZE);out[0]='E';out[1]='9';out[2]=3;out[3]=op;put32(out+4,device);put32(out+8,boot);put32(out+12,boot>>32);put32(out+16,session);put16(out+20,seq);put32(out+22,now);
        out[29]=wrist.mask;out[31]=priority;
        put16(out+32,(dry_run?1:0)|(physical_ready?2:0)|(enabled?4:0)|(fault?8:0)|(need_release?16:0)|32); // bit5 battery unknown
        put32(out+34,value);put16(out+38,crc(out,38));
    }
    void command(const uint8_t*p,int size,uint32_t now,bool authorized,uint8_t*out){
        tick(now);uint16_t seq=size==SIZE?u16(p+20):0;uint8_t result=OK,op=size==SIZE?p[3]:0;
        if(size!=SIZE || p[0]!='E'||p[1]!='9'||p[2]!=3||crc(p,38)!=u16(p+38)){fail(5);response(out,REJECT,seq,now,INVALID);return;}
        bool payload_zero=!u16(p+26)&&!p[28]&&!p[29]&&!p[30]&&!p[31]&&!u16(p+32);
        if(op==STOP){stop();response(out,ACK,seq,now,OK);return;} // CRC-valid stop never waits behind a command
        if(!authorized){fail(6);response(out,REJECT,seq,now,LOCKED);return;}
        if(op==HELLO){
            stop();
            if(!payload_zero||hard_fault||buttons[0].raw||buttons[1].raw||buttons[0].stable||buttons[1].stable||session_counter==0xffffffff){response(out,REJECT,seq,now,LOCKED);return;}
            session=++session_counter;have_sequence=false;sequence=0;need_release=false;fault=0;reported_fault=0;io_authorized=true;
            response(out,CAPS,seq,now,u32(p+34));put16(out+26,900);put16(out+38,crc(out,38));return;
        }
        if(u32(p+4)!=device||get64(p+8)!=boot||u32(p+16)!=session||!session){fail(7);result=SESSION;}
        else if(op<START||op>EVENT_ACK||op==BUTTON||op==ACK||op==REJECT||op==FAULT){fail(8);result=INVALID;}
        else if(op!=START && (!payload_zero||(op!=EVENT_ACK&&u32(p+34)))){fail(8);result=INVALID;}
        else if(have_sequence&&seq==sequence){
            if(std::memcmp(previous.data(),p,SIZE)==0){response(out,ACK,seq,now,DUPLICATE);return;}
            fail(9);result=SEQUENCE;
        }
        else if(seq==0 || (have_sequence&&seq<sequence)){fail(9);result=SEQUENCE;}
        else if(int32_t(u32(p+22)-now)<=0||int32_t(u32(p+22)-now)>250){fail(10);result=STALE;}
        else if(hard_fault){result=DRIVER;}
        else if(op==ENABLE){
            if(startup_locked||need_release||buttons[0].raw||buttons[1].raw||(!dry_run&&!physical_ready)||fault)result=LOCKED;
            else{wrist.disarm();wrist.state=2;enabled=true;}
        }
        else if(op==CANCEL){wrist.pattern=0;wrist.output(0);}
        else if(op==STATUS){}
        else if(op==EVENT_ACK){
            if(event_count&&events[event_head].id==u32(p+34)){event_head=(event_head+1)%events.size();--event_count;}
            else result=INVALID;
        }
        else if(!enabled||need_release){result=LOCKED;}
        else if(op==START){
            uint8_t pat=p[28],mask=p[29],amp=p[30],pri=p[31];uint16_t dur=u16(p+26),flags=u16(p+32);
            const uint8_t masks[5]={1,8,6,9,15};
            bool bench=flags==1&&pat==1&&(mask==1||mask==2||mask==4||mask==8)&&dur<=100;
            if(pat<1||pat>5||!dur||dur>(pat<=3?150:240)||!amp||amp>102||pri>2||flags>1||u32(p+34)||(!bench&&(flags||mask!=masks[pat-1]))){fail(11);result=INVALID;}
            else if(wrist.pattern&&pri<=priority)result=PRIORITY;
            else if(have_start&&uint32_t(now-last_start)<200&&!(wrist.pattern&&pri>priority))result=BUSY;
            else if(wrist.used+dur>400)result=DUTY;
            else{wrist.output(0);wrist.pattern=pat;wrist.mask_override=mask;wrist.duration_limit=dur;wrist.amp=amp;wrist.start=now;priority=pri;last_start=now;have_start=true;wrist.output(mask);}
        }
        if(result==OK){
            sequence=seq;have_sequence=true;std::memcpy(previous.data(),p,SIZE);
            if(enabled&&(op==ENABLE||op==START||op==HEARTBEAT)){wrist.lease=now+250;wrist.expiry=u32(p+22);}
        }
        if(wrist.state==4){fail(3,true);result=DRIVER;}
        response(out,result==OK? (op==STATUS?STATUS:ACK):REJECT,seq,now,op==STATUS?fault:result);
    }
    bool next_fault(uint32_t now,uint8_t*out){
        if(!fault||fault==reported_fault||!session)return false;
        reported_fault=fault;response(out,FAULT,0,now,fault);return true;
    }
    bool next_button(uint32_t now,uint8_t*out){
        if(!event_count||!session)return false;auto&e=events[event_head];
        if(e.attempts&&uint32_t(now-e.time)<100)return false;
        if(e.attempts>=3){fail(12);return false;}
        ++e.attempts;e.time=now;response(out,BUTTON,0,now,e.id);out[28]=e.kind;out[29]=e.button;put16(out+38,crc(out,38));return true;
    }
};
}
