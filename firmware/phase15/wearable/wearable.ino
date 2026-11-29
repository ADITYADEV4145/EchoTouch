// Compile-only until the electrical and operator gates in docs/phase9 are closed.
#include <Adafruit_TinyUSB.h>
#include <Wire.h>
#include "config.hpp"
#include "../controller.hpp"
#if ECHOTOUCH_BLE
#include <bluefruit.h>
#include <atomic>
BLEService service("b5940015-8f28-4ca4-a87b-e1f465bc2d10");
BLECharacteristic commands("b5940016-8f28-4ca4-a87b-e1f465bc2d10");
BLECharacteristic status("b5940017-8f28-4ca4-a87b-e1f465bc2d10");
BLECharacteristic buttons("b5940018-8f28-4ca4-a87b-e1f465bc2d10");
std::atomic<bool> ble_fault{false},ble_disconnected{false};
bool ble_pending=false;
std::atomic_flag ble_slot_lock=ATOMIC_FLAG_INIT;
struct SlotGuard{bool owns;SlotGuard():owns(!ble_slot_lock.test_and_set(std::memory_order_acquire)){}
 ~SlotGuard(){if(owns)ble_slot_lock.clear(std::memory_order_release);}};
uint8_t ble_packet[40],ble_fragment=0;uint32_t ble_started=0;uint16_t ble_peer=BLE_CONN_HANDLE_INVALID;
void ble_write(uint16_t peer,BLECharacteristic*,uint8_t*data,uint16_t len){
    // Deferred callback/loop ownership: bounded try-lock, never spin or drive I2C here.
    SlotGuard guard;if(!guard.owns){ble_fault=true;return;}
    auto*c=Bluefruit.Connection(peer);
    if(len<2||data[0]!=0xa9||data[1]!=ble_fragment||
       len!=(ble_fragment==2?6:20)||ble_pending||!c||!c->secured()||!c->bonded()){
        ble_fault=true;ble_fragment=0;return;
    }
    if(!ble_fragment){ble_started=millis();ble_peer=peer;}
    if(peer!=ble_peer||millis()-ble_started>=50){ble_fault=true;ble_fragment=0;return;}
    memcpy(ble_packet+18*ble_fragment,data+2,len-2);
    if(++ble_fragment==3){ble_fragment=0;ble_pending=true;}
}
void ble_lost(uint16_t,uint8_t){ble_disconnected=true;}
#endif
#if (ECHOTOUCH_PHYSICAL && !ECHOTOUCH_NO_ACTUATION_BUILD) || defined(ECHOTOUCH_STORAGE_COMPILE_FIXTURE)
#include <InternalFileSystem.h>
using namespace Adafruit_LittleFS_Namespace;
#endif
// Physical missing/corrupt journal is locked. No radio/USB command can clear it.
bool persisted_latch=true,persistence_valid=false;
int persist_emergency();
void load_latch(){
#if (ECHOTOUCH_PHYSICAL && !ECHOTOUCH_NO_ACTUATION_BUILD) || defined(ECHOTOUCH_STORAGE_COMPILE_FIXTURE)
    if(!InternalFS.begin())return;
    File file(InternalFS);
    if(!file.open("/echotouch-latch",FILE_O_READ)){persistence_valid=true;return;}
    uint8_t bytes[2]={255,255};int n=file.read(bytes,2);bool exact=file.available()==0;file.close();
    if(n==2&&exact&&bytes[0]==0xE4&&(bytes[1]==0||bytes[1]==1)){
      persisted_latch=true;persistence_valid=true;
      // Consume a locally provisioned one-boot bench token BEFORE any output permission.
      // Every subsequent reboot is locked, even if power was lost before emergency save.
      if(bytes[1]==0){if(persist_emergency())persisted_latch=false;else persistence_valid=false;}
    }
#else
    persisted_latch=false;persistence_valid=true; // dry-run fixture; no flash I/O
#endif
}
int persist_emergency(){
    persisted_latch=true;
#if (ECHOTOUCH_PHYSICAL && !ECHOTOUCH_NO_ACTUATION_BUILD) || defined(ECHOTOUCH_STORAGE_COMPILE_FIXTURE)
    File file(InternalFS);
    if(!file.open("/echotouch-latch",FILE_O_WRITE))return 0;
    uint8_t bytes[2]={0xE4,1};int n=file.write(bytes,2);file.flush();file.close();
    if(n!=2||!file.open("/echotouch-latch",FILE_O_READ))return 0;
    uint8_t verify[2]={0,0};int read=file.read(verify,2);bool exact=file.available()==0;file.close();
    return read==2&&exact&&verify[0]==0xE4&&verify[1]==1;
#else
    return 1;
#endif
}
phase15::Controller* controller=nullptr;
volatile uint8_t output_lease=0;
volatile bool cutoff_fault=false;
uint8_t actual_mask=0;
extern "C" void TIMER4_IRQHandler(void){
    NRF_TIMER4->EVENTS_COMPARE[0]=0;
    if(output_lease && --output_lease==0){digitalWrite(DRIVER_ENABLE,LOW);cutoff_fault=true;}
}
bool regwrite(uint8_t address,uint8_t reg,uint8_t value){
    Wire.beginTransmission(address);Wire.write(reg);Wire.write(value);return Wire.endTransmission()==0;
}
bool read_reg(uint8_t reg,uint8_t&value){
    Wire.beginTransmission(0x5a);Wire.write(reg);
    if(Wire.endTransmission()!=0||Wire.requestFrom(0x5a,1)!=1)return false;
    value=Wire.read();return true;
}
bool verified_reg(uint8_t reg,uint8_t value){
    if(!regwrite(0x5a,reg,value))return false;
    Wire.beginTransmission(0x5a);Wire.write(reg);
    if(Wire.endTransmission()!=0||Wire.requestFrom(0x5a,1)!=1)return false;
    return Wire.read()==value;
}
bool select_channel(uint8_t c){Wire.beginTransmission(0x70);Wire.write(c);return Wire.endTransmission()==0;}
int drive(const uint8_t*amplitudes){
    uint8_t mask=0;for(int i=0;i<4;++i)if(amplitudes[i])mask|=1<<i;
    if(ECHOTOUCH_NO_ACTUATION_BUILD){digitalWrite(DRIVER_ENABLE,LOW);return 1;}
#if ECHOTOUCH_PHYSICAL
    digitalWrite(DRIVER_ENABLE,LOW);output_lease=0;
    bool ok=true;
    for(uint8_t i=0;i<4;++i){
        bool selected=select_channel(1<<i);
        uint8_t status_byte=0,mode=0;
        bool healthy=selected&&read_reg(0,status_byte)&&read_reg(1,mode)&&
          (status_byte&0xe3)==0xe0&&mode==5;
        bool wrote=healthy&&regwrite(0x5a,0x02,amplitudes[i]);
        bool cleared=select_channel(0);ok=ok&&selected&&wrote&&cleared;
    }
    if(!ok||cutoff_fault){digitalWrite(DRIVER_ENABLE,LOW);actual_mask=0;return 0;}
    actual_mask=mask;
    if(mask){output_lease=2;digitalWrite(DRIVER_ENABLE,HIGH);}
#else
    (void)mask;digitalWrite(DRIVER_ENABLE,LOW);actual_mask=0;
#endif
    return 1;
}
bool initialize_drivers(){
    if(ECHOTOUCH_NO_ACTUATION_BUILD)return false;
#if ECHOTOUCH_PHYSICAL
    digitalWrite(DRIVER_ENABLE,LOW);Wire.begin();Wire.setClock(100000);
    digitalWrite(MUX_RESET,HIGH);
    for(uint8_t i=0;i<4;++i){
        if(!select_channel(1<<i))return false;
        Wire.beginTransmission(0x5a);Wire.write(0x00);
        if(Wire.endTransmission()!=0||Wire.requestFrom(0x5a,1)!=1)return false;
        if((Wire.read()&0xe0)!=0xe0)return false; // reject an unexpected part ID
        if(!verified_reg(0x02,0)||!verified_reg(0x01,5)||
           !verified_reg(0x16,ECHOTOUCH_RATED_REG)||!verified_reg(0x17,ECHOTOUCH_CLAMP_REG)||
           !verified_reg(0x1a,0x36)||!verified_reg(0x1d,0xa0)||!select_channel(0))return false;
    }
    return true;
#else
    return false; // absent physical qualification, advertised as dry-run
#endif
}
uint64_t boot_nonce(){
    uint64_t nonce=0;NRF_RNG->TASKS_START=1;
    uint32_t start=millis();
    for(uint8_t i=0;i<8;++i){
        while(!NRF_RNG->EVENTS_VALRDY){if(millis()-start>100){NRF_RNG->TASKS_STOP=1;return 0;}}
        NRF_RNG->EVENTS_VALRDY=0;nonce|=uint64_t(NRF_RNG->VALUE)<<(8*i);
    }
    NRF_RNG->TASKS_STOP=1;return nonce;
}
void setup(){
    // DRIVER_ENABLE is only a reviewed independent cutoff input; never assume PID2305 INT is EN.
    // External fail-off hardware is required before any physical-enabled build.
    pinMode(DRIVER_ENABLE,OUTPUT);digitalWrite(DRIVER_ENABLE,LOW);
    pinMode(MUX_RESET,OUTPUT);digitalWrite(MUX_RESET,LOW);
    pinMode(BUTTON_STATUS,INPUT_PULLUP);pinMode(BUTTON_CANCEL,INPUT_PULLUP);
    Serial.begin(115200); // no waiting for USB attach
    load_latch();bool ready=initialize_drivers();uint64_t nonce=boot_nonce();
    uint32_t id=NRF_FICR->DEVICEID[0];if(!id)id=NRF_FICR->DEVICEID[1];
    controller=new phase15::Controller(drive,persist_emergency,id,nonce,!ECHOTOUCH_PHYSICAL,ready,persisted_latch,persistence_valid);
    if(ECHOTOUCH_PHYSICAL&&!ready)controller->fail(30,true);
    NRF_TIMER4->MODE=0;NRF_TIMER4->BITMODE=3;NRF_TIMER4->PRESCALER=4;
    NRF_TIMER4->CC[0]=10000;NRF_TIMER4->SHORTS=1;NRF_TIMER4->INTENSET=1<<16;
    NVIC_SetPriority(TIMER4_IRQn,7);NVIC_EnableIRQ(TIMER4_IRQn);NRF_TIMER4->TASKS_START=1;
    NRF_WDT->CRV=16384;NRF_WDT->RREN=1;NRF_WDT->CONFIG=1;NRF_WDT->TASKS_START=1;
#if ECHOTOUCH_BLE
    Bluefruit.configPrphBandwidth(BANDWIDTH_MAX);
    Bluefruit.begin(1,0);Bluefruit.setName("EchoTouch-v4");
    if(!Bluefruit.Security.setPIN(ECHOTOUCH_PRIVATE_BLE_PIN)){controller->fail(40,true);return;}
    Bluefruit.Security.setIOCaps(true,false,false);Bluefruit.Security.setMITM(true);
    Bluefruit.Periph.setDisconnectCallback(ble_lost);
    service.begin();
    commands.setProperties(CHR_PROPS_WRITE);commands.setPermission(SECMODE_NO_ACCESS,SECMODE_ENC_WITH_MITM);
    commands.setMaxLen(20);commands.setWriteCallback(ble_write);commands.begin();
    status.setProperties(CHR_PROPS_NOTIFY);status.setPermission(SECMODE_ENC_WITH_MITM,SECMODE_NO_ACCESS);status.setMaxLen(20);status.begin();
    buttons.setProperties(CHR_PROPS_NOTIFY);buttons.setPermission(SECMODE_ENC_WITH_MITM,SECMODE_NO_ACCESS);buttons.setMaxLen(20);buttons.begin();
    Bluefruit.Advertising.addService(service);Bluefruit.Advertising.addName();Bluefruit.Advertising.start(0);
#endif
}
uint8_t serial_packet[40],serial_count=0;
uint32_t serial_started=0;
uint8_t owner=0; //0none,1USB,2BLE. HELLO transfers ownership only while off.
bool tx(const uint8_t*out,uint8_t destination){
    if(destination==1){if(Serial.availableForWrite()<40)return false;return Serial.write(out,40)==40;}
#if ECHOTOUCH_BLE
    for(uint8_t i=0;i<3;++i){
        uint8_t part[20]={0xa9,i};uint8_t n=i==2?4:18;memcpy(part+2,out+18*i,n);
        if(!(out[3]==phase15::BUTTON?buttons.notify(part,n+2):status.notify(part,n+2)))return false;
    }
    return true;
#else
    return false;
#endif
}
void process(uint8_t*p,uint8_t transport,uint32_t now){
    uint8_t out[40];
    bool hello=p[3]==phase15::HELLO;
    if(owner&&owner!=transport&&!hello&&p[3]!=phase15::STOP){controller->fail(31);return;}
    controller->command(p,40,now,true,out);
    if(out[3]==phase15::CAPS)owner=transport;
    if(!tx(out,transport))controller->fail(32);
}
void loop(){
    uint32_t now=millis();
    if(cutoff_fault)controller->fail(33,true);
    controller->controls(digitalRead(BUTTON_STATUS)==LOW,digitalRead(BUTTON_CANCEL)==LOW,now);
    if(serial_count&&now-serial_started>=50){serial_count=0;controller->fail(34);}
    // At most80 bytes per loop, including invalid records; timer service cannot starve.
    for(uint8_t n=0;n<80&&Serial.available();++n){
        if(!serial_count)serial_started=now;
        serial_packet[serial_count++]=Serial.read();
        if(serial_count==40){serial_count=0;process(serial_packet,1,now);}
    }
#if ECHOTOUCH_BLE
    bool got_packet=false,lost=false;uint8_t local[40];
    {SlotGuard guard;if(guard.owns){
      if(ble_fragment&&now-ble_started>=50){ble_fragment=0;ble_fault=true;}
      lost=ble_disconnected.exchange(false);
      if(lost){ble_pending=false;ble_fragment=0;}
      else if(ble_pending){memcpy(local,ble_packet,40);ble_pending=false;got_packet=true;}
    }}
    if(ble_fault.exchange(false)){controller->fail(35);got_packet=false;}
    if(lost&&owner==2){owner=0;controller->disconnect();}
    if(got_packet)process(local,2,now);
#endif
#if ECHOTOUCH_PHYSICAL
    // Detect driver reset/status faults even when the requested waveform is unchanged.
    // Blocking Wire faults are independently covered by TIMER4 + WDT, subject to HIL proof.
    static uint32_t last_poll=0;static uint8_t poll_channel=0;
    if(!ECHOTOUCH_NO_ACTUATION_BUILD&&now-last_poll>=10){
        last_poll=now;uint8_t status_byte=0,mode=0;
        bool healthy=select_channel(1<<poll_channel)&&read_reg(0,status_byte)&&read_reg(1,mode)&&
          (status_byte&0xe3)==0xe0&&mode==5;
        healthy=select_channel(0)&&healthy;poll_channel=(poll_channel+1)%4;
        if(!healthy)controller->fail(37,true);
    }
#endif
    if(owner==1&&!Serial){owner=0;serial_count=0;controller->disconnect();}
    uint8_t fault_packet[40];if(owner&&controller->next_fault(now,fault_packet)&&!tx(fault_packet,owner))controller->fail(32);
    uint8_t event[40];if(controller->next_button(now,event)&&!tx(event,owner))controller->fail(36);
#if ECHOTOUCH_PHYSICAL
    if(controller->mask()&&!cutoff_fault){output_lease=2;}else{output_lease=0;digitalWrite(DRIVER_ENABLE,LOW);}
#endif
    NRF_WDT->RR[0]=0x6e524635;
    yield(); // cooperative, no blocking delays
}
