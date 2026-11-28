// Compile-only until the electrical and operator gates in docs/phase9 are closed.
#include <Adafruit_TinyUSB.h>
#include <Wire.h>
#include "config.hpp"
#include "../controller.hpp"
#if ECHOTOUCH_BLE
#include <bluefruit.h>
BLEService service("b5940009-8f28-4ca4-a87b-e1f465bc2d10");
BLECharacteristic commands("b594000a-8f28-4ca4-a87b-e1f465bc2d10");
BLECharacteristic status("b594000b-8f28-4ca4-a87b-e1f465bc2d10");
BLECharacteristic buttons("b594000c-8f28-4ca4-a87b-e1f465bc2d10");
volatile bool ble_fault=false,ble_pending=false,ble_disconnected=false;
uint8_t ble_packet[40],ble_fragment=0;uint32_t ble_started=0;uint16_t ble_peer=BLE_CONN_HANDLE_INVALID;
void ble_write(uint16_t peer,BLECharacteristic*,uint8_t*data,uint16_t len){
    // Deferred Bluefruit callback: bounded copy only, never motor/I2C operations.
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
phase9::Controller* controller=nullptr;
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
bool verified_reg(uint8_t reg,uint8_t value){
    if(!regwrite(0x5a,reg,value))return false;
    Wire.beginTransmission(0x5a);Wire.write(reg);
    if(Wire.endTransmission()!=0||Wire.requestFrom(0x5a,1)!=1)return false;
    return Wire.read()==value;
}
bool select_channel(uint8_t c){Wire.beginTransmission(0x70);Wire.write(c);return Wire.endTransmission()==0;}
int drive(uint8_t mask,uint8_t amp){
    if(ECHOTOUCH_NO_ACTUATION_BUILD){digitalWrite(DRIVER_ENABLE,LOW);return 1;}
#if ECHOTOUCH_PHYSICAL
    digitalWrite(DRIVER_ENABLE,LOW);output_lease=0;
    bool ok=true;
    for(uint8_t i=0;i<4;++i){
        bool selected=select_channel(1<<i);
        bool wrote=selected&&regwrite(0x5a,0x02,(mask&(1<<i))?amp:0);
        bool cleared=select_channel(0);ok=ok&&selected&&wrote&&cleared;
    }
    if(!ok||cutoff_fault){digitalWrite(DRIVER_ENABLE,LOW);actual_mask=0;return 0;}
    actual_mask=mask;
    if(mask){output_lease=2;digitalWrite(DRIVER_ENABLE,HIGH);}
#else
    (void)mask;(void)amp;digitalWrite(DRIVER_ENABLE,LOW);actual_mask=0;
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
    // External10k pulldown on EN is mandatory, covering reset/boot before setup.
    pinMode(DRIVER_ENABLE,OUTPUT);digitalWrite(DRIVER_ENABLE,LOW);
    pinMode(MUX_RESET,OUTPUT);digitalWrite(MUX_RESET,LOW);
    pinMode(BUTTON_STATUS,INPUT_PULLUP);pinMode(BUTTON_CANCEL,INPUT_PULLUP);
    Serial.begin(115200); // no waiting for USB attach
    bool ready=initialize_drivers();uint64_t nonce=boot_nonce();
    uint32_t id=NRF_FICR->DEVICEID[0];if(!id)id=NRF_FICR->DEVICEID[1];
    controller=new phase9::Controller(drive,id,nonce,!ECHOTOUCH_PHYSICAL,ready);
    if(ECHOTOUCH_PHYSICAL&&!ready)controller->fail(30,true);
    NRF_TIMER4->MODE=0;NRF_TIMER4->BITMODE=3;NRF_TIMER4->PRESCALER=4;
    NRF_TIMER4->CC[0]=10000;NRF_TIMER4->SHORTS=1;NRF_TIMER4->INTENSET=1<<16;
    NVIC_SetPriority(TIMER4_IRQn,7);NVIC_EnableIRQ(TIMER4_IRQn);NRF_TIMER4->TASKS_START=1;
    NRF_WDT->CRV=16384;NRF_WDT->RREN=1;NRF_WDT->CONFIG=1;NRF_WDT->TASKS_START=1;
#if ECHOTOUCH_BLE
    Bluefruit.configPrphBandwidth(BANDWIDTH_MAX);
    Bluefruit.begin(1,0);Bluefruit.setName("EchoTouch-v3");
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
        if(!(out[3]==phase9::BUTTON?buttons.notify(part,n+2):status.notify(part,n+2)))return false;
    }
    return true;
#else
    return false;
#endif
}
void process(uint8_t*p,uint8_t transport,uint32_t now){
    uint8_t out[40];
    bool hello=p[3]==phase9::HELLO;
    if(owner&&owner!=transport&&!hello&&p[3]!=phase9::STOP){controller->fail(31);return;}
    controller->command(p,40,now,true,out);
    if(out[3]==phase9::CAPS)owner=transport;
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
    if(ble_fragment&&now-ble_started>=50){ble_fragment=0;ble_fault=true;}
    if(ble_fault){ble_fault=false;controller->fail(35);}
    if(ble_disconnected){ble_disconnected=false;ble_pending=false;ble_fragment=0;if(owner==2){owner=0;controller->disconnect();}}
    if(ble_pending){uint8_t local[40];noInterrupts();memcpy(local,ble_packet,40);ble_pending=false;interrupts();process(local,2,now);}
#endif
    if(owner==1&&!Serial){owner=0;serial_count=0;controller->disconnect();}
    uint8_t fault_packet[40];if(owner&&controller->next_fault(now,fault_packet)&&!tx(fault_packet,owner))controller->fail(32);
    uint8_t event[40];if(controller->next_button(now,event)&&!tx(event,owner))controller->fail(36);
#if ECHOTOUCH_PHYSICAL
    if(controller->wrist.mask&&!cutoff_fault){output_lease=2;}else{output_lease=0;digitalWrite(DRIVER_ENABLE,LOW);}
#endif
    NRF_WDT->RR[0]=0x6e524635;
    yield(); // cooperative, no blocking delays
}
