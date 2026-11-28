// Portable software core. Board pins, authenticated BLE and timer ISR are NOT supplied.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstring>

using Drive = int (*)(uint8_t, uint8_t); // must disable all motors if callback fails
struct Wrist {
    Drive drive;
    uint32_t session=0, lease=0, expiry=0, start=0, last=0;
    uint16_t sequence=0;
    uint8_t state=0, pattern=0, amp=0, mask=0;
    bool have_sequence=false, paused=false, battery_ok=true;
    // Phase9 adapter overrides only; zero retains the exact legacy v2 behavior.
    uint8_t mask_override=0;
    uint16_t duration_limit=0;
    std::array<uint8_t,20> previous{};
    std::array<uint8_t,1000> duty{};
    int used=0;
    explicit Wrist(Drive d):drive(d){}
    void output(uint8_t m) {
        if (m == mask) return;
        if (!drive(m, amp)) { state=4; pattern=0; drive(0,0); mask=0; }
        else mask=m;
    }
    void disarm() { pattern=0; output(0); if(state!=4) state=1; }
    void tick(uint32_t now) {
        // Upper layers supply a monotonic device counter; modular deadlines below.
        uint32_t delta=now-last;
        if(delta>500) { disarm(); duty.fill(0); used=0; last=now; return; }
        for(uint32_t n=last+1; n!=now+1; ++n) {
            size_t slot=n%1000;
            // Account the elapsed [n-1,n) interval before changing output at n.
            // Counting the new mask would omit each pulse's final millisecond.
            slot=(n-1)%1000;
            used-=duty[slot]; duty[slot]=mask?1:0; used+=duty[slot];
            if(state==2 && (int32_t(lease-n)<=0 || int32_t(expiry-n)<=0)) disarm();
            uint32_t age=n-start;
            if (pattern && (age >= uint32_t(pattern<=3 ? 150 : 240) ||
                (duration_limit && age>=duration_limit))) pattern=0;
            uint8_t desired=0;
            if(state==2 && pattern && age<240) {
                if(pattern<=3 && age<150) desired=pattern==1?1:pattern==2?8:6;
                if(pattern>=4 && (age<80 || (age>=160 && age<240)))
                    desired=pattern==4?9:15;
            }
            if(desired && mask_override) desired=mask_override;
            if(desired && used>=400) { desired=0; pattern=0; }
            output(desired);
        }
        last=now;
    }
};
static uint16_t u16(const uint8_t*p){return uint16_t(p[0])|(uint16_t(p[1])<<8);}
static uint32_t u32(const uint8_t*p){return uint32_t(u16(p))|(uint32_t(u16(p+2))<<16);}
extern "C" {
void* wrist_new(Drive drive){auto*w=new Wrist(drive);if(!drive(0,0))w->state=4;return w;}
void wrist_delete(void*p){auto&w=*static_cast<Wrist*>(p);w.disarm();delete &w;}
// Provisioned authenticated session token comes from board BLE security layer.
int wrist_connect(void*p,uint32_t session,uint32_t now,int authenticated){
 auto&w=*static_cast<Wrist*>(p);w.disarm();
 if(!authenticated||!session||session<=w.session||w.state==4)return 0;
 w.session=session;w.have_sequence=false;w.last=now;w.state=1;return 1;
}
void wrist_disconnect(void*p){auto&w=*static_cast<Wrist*>(p);w.disarm();if(w.state!=4)w.state=0;}
void wrist_controls(void*p,int pause,int battery_ok){
 auto&w=*static_cast<Wrist*>(p);w.paused=pause;w.battery_ok=battery_ok;
 if(pause||!battery_ok) w.disarm();
}
void wrist_tick(void*p,uint32_t now){static_cast<Wrist*>(p)->tick(now);}
int wrist_command(void*p,const uint8_t*b,int length,uint32_t now){
 auto&w=*static_cast<Wrist*>(p);w.tick(now);
 if(length!=20||b[0]!=2||b[1]<1||b[1]>4||b[17]||u16(b+18))return 2;
 uint8_t op=b[1],pattern=b[16],amp=b[15];
 if(u32(b+2)!=w.session||!w.session||w.state==0)return 3;
 uint16_t seq=u16(b+6);uint32_t expiry=u32(b+8);
 if(op==3){w.disarm();return 0;} // current-session STOP always wins
 if(w.state==4)return 10;
 if(w.have_sequence && seq==w.sequence)
   return std::memcmp(b,w.previous.data(),20)==0?1:7;
 if(w.have_sequence && seq<w.sequence)return 7; // renew before sequence wrap
 if(int32_t(expiry-now)<=0||int32_t(expiry-now)>250)return 4;
 if(w.paused)return 5;
 if(!w.battery_ok)return 6;
 if(u16(b+12)||b[14] || (op!=2 && (pattern||amp)) ||
    (op==2 && (pattern<1||pattern>5||amp<1||amp>102)))return 2;
 if(op!=1&&w.state!=2)return 8;
 if(op==2 && w.used>=400)return 9;
 if(op==2 && w.pattern && now-w.start<240){
   int oldpriority=w.pattern<=2?1:w.pattern-1;
   int priority=pattern<=2?1:pattern-1;
   if(priority<=oldpriority)return 9;
 }
 w.sequence=seq;w.have_sequence=true;std::memcpy(w.previous.data(),b,20);
 w.lease=now+500;w.expiry=expiry;
 if(op==1){w.disarm();w.state=2;}
 if(op==2){w.output(0);w.pattern=pattern;w.amp=amp;w.start=now;
   w.output(pattern==1?1:pattern==2?8:pattern==3?6:pattern==4?9:15);}
 return w.state==4?10:0;
}
int wrist_mask(void*p){return static_cast<Wrist*>(p)->mask;}
int wrist_state(void*p){return static_cast<Wrist*>(p)->state;}
}
