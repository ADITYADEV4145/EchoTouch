// EchoTouch bridge to the vendor OpenNI2 ABI. No DepthAI and no synthetic depth.
#include <OpenNI.h>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <memory>

struct Astra {
    int width=0,height=0,format=0;
    openni::Device device;
    openni::VideoStream stream;
    ~Astra() { if (stream.isValid()) { stream.stop(); stream.destroy(); }
               if (device.isValid()) device.close(); openni::OpenNI::shutdown(); }
};
extern "C" {
const char* et_astra_error() { return openni::OpenNI::getExtendedError(); }
void* et_astra_open(const char* uri) {
    if (openni::OpenNI::initialize()!=openni::STATUS_OK) return nullptr;
    auto h=std::make_unique<Astra>();
    openni::Array<openni::DeviceInfo> devices;
    openni::OpenNI::enumerateDevices(&devices);
    const char* selected=nullptr; int count=0;
    for(int i=0;i<devices.getSize();++i) {
        const auto& d=devices[i];
        // Exact observed legacy ASTRA Pro depth PID. Not Astra2/Pro Plus.
        if(d.getUsbVendorId()==0x2bc5 && d.getUsbProductId()==0x0403 &&
           (!uri || !uri[0] || std::strcmp(uri,d.getUri())==0)) { selected=d.getUri();++count; }
    }
    if(count!=1 || h->device.open(selected)!=openni::STATUS_OK) return nullptr;
    if(h->stream.create(h->device,openni::SENSOR_DEPTH)!=openni::STATUS_OK) return nullptr;
    const auto& modes=h->stream.getSensorInfo().getSupportedVideoModes();
    bool chosen=false;
    for(int i=0;i<modes.getSize();++i) {
        const auto& m=modes[i];
        if(m.getResolutionX()==640 && m.getResolutionY()==480 && m.getFps()==30 &&
           (m.getPixelFormat()==openni::PIXEL_FORMAT_DEPTH_1_MM ||
            m.getPixelFormat()==openni::PIXEL_FORMAT_DEPTH_100_UM)) {
            if(h->stream.setVideoMode(m)!=openni::STATUS_OK) return nullptr;
            chosen=true;break;
        }
    }
    if(!chosen || h->stream.setMirroringEnabled(false)!=openni::STATUS_OK ||
       h->stream.start()!=openni::STATUS_OK) return nullptr;
    const auto mode=h->stream.getVideoMode();
    h->width=mode.getResolutionX(); h->height=mode.getResolutionY(); h->format=int(mode.getPixelFormat());
    return h.release();
}
int et_astra_info(void* opaque,char* text,int capacity) {
    auto& h=*static_cast<Astra*>(opaque); const auto mode=h.stream.getVideoMode();
    const auto v=openni::OpenNI::getVersion();
    return std::snprintf(text,capacity,
        "{\"width\":%d,\"height\":%d,\"fps\":%d,\"pixel_format\":%d,"
        "\"horizontal_fov_rad\":%.9g,\"vertical_fov_rad\":%.9g,"
        "\"sdk\":\"%d.%d.%d.%d\",\"usb_vid\":11205,\"usb_pid\":1027,"
        "\"registration\":\"unavailable_external_uvc\",\"firmware\":null}",
        mode.getResolutionX(),mode.getResolutionY(),mode.getFps(),int(mode.getPixelFormat()),
        double(h.stream.getHorizontalFieldOfView()),double(h.stream.getVerticalFieldOfView()),
        v.major,v.minor,v.maintenance,v.build);
}
int et_astra_read(void* opaque,uint16_t* data,int pixels,uint64_t* micros,int* sequence) {
    auto& h=*static_cast<Astra*>(opaque); int ready=-1;
    openni::VideoStream* streams[]={&h.stream};
    auto status=openni::OpenNI::waitForAnyStream(streams,1,&ready,100);
    if(status==openni::STATUS_TIME_OUT) return 1;
    if(status!=openni::STATUS_OK) return 2;
    openni::VideoFrameRef frame;
    if(h.stream.readFrame(&frame)!=openni::STATUS_OK || !frame.isValid()) return 2;
    int width=frame.getWidth(),height=frame.getHeight(),stride=frame.getStrideInBytes();
    if(width!=h.width || height!=h.height || width<=0 || height<=0 || width>pixels/height || stride<width*2 ||
       frame.getDataSize()<stride*height) return 3;
    const auto format=frame.getVideoMode().getPixelFormat();
    if(int(format)!=h.format) return 3;
    if(format!=openni::PIXEL_FORMAT_DEPTH_1_MM && format!=openni::PIXEL_FORMAT_DEPTH_100_UM) return 3;
    auto src=static_cast<const uint8_t*>(frame.getData());
    for(int row=0;row<height;++row) std::memcpy(data+row*width,src+row*stride,width*2);
    *micros=frame.getTimestamp(); *sequence=frame.getFrameIndex(); return 0;
}
void et_astra_close(void* opaque) { delete static_cast<Astra*>(opaque); }
}
