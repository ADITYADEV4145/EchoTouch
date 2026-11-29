#pragma once
// Original narrow test double, not an Orbbec header or a device driver.
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <chrono>
#include <thread>
#include <vector>
#define ONI_DEVICE_PROPERTY_FIRMWARE_VERSION 0
namespace openni {
inline bool scenario(const char* name){const char* v=std::getenv("ET13_FIXTURE");return v&&std::strcmp(v,name)==0;}
inline void hang(){std::this_thread::sleep_for(std::chrono::seconds(8));}
enum Status{STATUS_OK=0,STATUS_ERROR=1,STATUS_TIME_OUT=2};
enum SensorType{SENSOR_DEPTH=3};
enum PixelFormat{PIXEL_FORMAT_DEPTH_1_MM=100,PIXEL_FORMAT_DEPTH_100_UM=101};
struct Version{int major=2,minor=3,maintenance=0,build=86;};
template<class T>struct Array{std::vector<T> rows;int getSize()const{return int(rows.size());}const T& operator[](int i)const{return rows[size_t(i)];}};
struct DeviceInfo{
 int getUsbVendorId()const{return 0x2bc5;}
 int getUsbProductId()const{return scenario("wrong_sensor")?0x0501:0x0403;}
 const char* getUri()const{return "fixture:not-a-usb-device";}
 const char* getName()const{return "Synthetic OpenNI API fixture";}
};
struct VideoMode{
 int getResolutionX()const{return scenario("mode_drift")?8:16;}
 int getResolutionY()const{return 16;}
 int getFps()const{return 30;}
 PixelFormat getPixelFormat()const{return PixelFormat(scenario("unsupported_format")?102:scenario("100um")?101:100);}
};
struct SensorInfo{
 Array<VideoMode> modes;
 SensorInfo(){modes.rows.push_back(VideoMode{});}
 const Array<VideoMode>& getSupportedVideoModes()const{return modes;}
};
struct Device{
 bool valid=false;
 Status open(const char*){if(scenario("open_hang"))hang();if(scenario("open_fail"))return STATUS_ERROR;valid=true;return STATUS_OK;}
 bool isValid()const{return valid;}
 void close(){valid=false;}
 bool isPropertySupported(int)const{return true;}
 Status getProperty(int,void* out,int* n)const{const char* v="fixture-only-5.8.22";std::strncpy(static_cast<char*>(out),v,size_t(*n));return STATUS_OK;}
};
struct VideoFrameRef{
 std::vector<uint16_t> data;int sequence=0;
 bool isValid()const{return !scenario("invalid_frame");}
 int getWidth()const{return 16;}
 int getHeight()const{return 16;}
 int getStrideInBytes()const{return scenario("padded")?36:scenario("bad_stride")?30:32;}
 int getDataSize()const{return scenario("bad_bounds")?4:int(data.size()*2);}
 const void* getData()const{return scenario("null_data")?nullptr:data.data();}
 VideoMode getVideoMode()const{return VideoMode{};}
 uint64_t getTimestamp()const{return uint64_t(sequence)*33333;}
 int getFrameIndex()const{return sequence;}
};
struct VideoStream{
 bool valid=false;int index=0;SensorInfo info;
 bool isValid()const{return valid;}
 Status create(Device&,SensorType){if(scenario("create_fail"))return STATUS_ERROR;valid=true;return STATUS_OK;}
 const SensorInfo& getSensorInfo()const{return info;}
 Status setVideoMode(const VideoMode&){return STATUS_OK;}
 Status setMirroringEnabled(bool){return STATUS_OK;}
 Status start(){return scenario("start_fail")?STATUS_ERROR:STATUS_OK;}
 VideoMode getVideoMode()const{return VideoMode{};}
 Status readFrame(VideoFrameRef* f){
  if(scenario("read_hang"))hang();
  if(scenario("disconnect")&&index>=2)return STATUS_ERROR;
  f->sequence=scenario("stale")?1:++index;
  f->data.assign(size_t(scenario("padded")?18:16)*16,scenario("all_invalid")?0:scenario("100um")?10000:1000);
  return STATUS_OK;
 }
 void stop(){if(scenario("cleanup_hang"))hang();}
 void destroy(){valid=false;}
};
struct OpenNI{
 static Status initialize(){if(scenario("init_hang"))hang();return scenario("init_fail")?STATUS_ERROR:STATUS_OK;}
 static const char* getExtendedError(){return "SIMULATED USB transfer timeout; fixture, not hardware evidence";}
 static Version getVersion(){return Version{};}
 static void enumerateDevices(Array<DeviceInfo>* out){if(!scenario("no_device"))out->rows.push_back(DeviceInfo{});if(scenario("ambiguous_device"))out->rows.push_back(DeviceInfo{});}
 static Status waitForAnyStream(VideoStream**,int,int* ready,int){*ready=0;return scenario("frame_timeout")?STATUS_TIME_OUT:STATUS_OK;}
 static void shutdown(){}
};
}
