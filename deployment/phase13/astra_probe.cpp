// Read-only capture diagnostic. No firmware/persistent writes; explicit acquisition mode, no pixel export.
#include <OpenNI.h>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <string>
#include <vector>
#if defined(__unix__) || defined(__APPLE__)
#include <sys/resource.h>
#endif

static std::string quote(const char* text) {
    std::string out="\"";
    if(text) for(size_t i=0;text[i] && i<16384;++i) {
        unsigned char c=static_cast<unsigned char>(text[i]);
        if(c=='"'||c=='\\'){out+='\\';out+=char(c);}
        else if(c>=32 && c<127)out+=char(c);
        else out+='?';
    }
    return out+'"';
}
static double host_time() {
    return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
}
static void emit(const char* stage,const std::string& fields="") {
    std::printf("ET13 {\"schema\":1,\"stage\":\"%s\",\"host_s\":%.9f%s}\n",stage,host_time(),fields.c_str());
    std::fflush(stdout);
}
static int fail(const char* operation) {
    const char* detail=openni::OpenNI::getExtendedError();
    emit("ERROR",",\"operation\":"+quote(operation)+",\"detail\":"+quote(detail)+",\"detail_truncated\":"+(detail&&std::strlen(detail)>16384?"true":"false"));
    return 2;
}
struct Resources {
    bool initialized=false;
    openni::Device device;
    openni::VideoStream stream;
    ~Resources() {
        emit("CLEANUP_STARTED");
        if(stream.isValid()){stream.stop();stream.destroy();}
        if(device.isValid())device.close();
        if(initialized)openni::OpenNI::shutdown();
        emit("CLEANUP_COMPLETED");
    }
};
int main(int argc,char** argv) {
    if(argc!=7)return 64;
    int width=0,height=0,fps=0,count=0;double seconds=0;
    try {width=std::stoi(argv[2]);height=std::stoi(argv[3]);fps=std::stoi(argv[4]);count=std::stoi(argv[5]);seconds=std::stod(argv[6]);}
    catch(...){return 64;}
    if(int64_t(width)*height>4194304||width<1||width>4096||height<1||height>2160||fps<1||fps>120||count<1||count>12000||!std::isfinite(seconds)||seconds<=0||seconds>300)return 64;
#if defined(__unix__) || defined(__APPLE__)
    const rlimit limit{16*1024*1024,16*1024*1024};
    if(setrlimit(RLIMIT_FSIZE,&limit)!=0)return 65;
#endif
#ifdef ECHOTOUCH_PROBE_FIXTURE
    emit("PROBE_STARTED",",\"origin\":\"synthetic\"");
#else
    emit("PROBE_STARTED",",\"origin\":\"live_unverified\"");
#endif
    Resources r;
    emit("SDK_INITIALIZE_ATTEMPT");
    if(openni::OpenNI::initialize()!=openni::STATUS_OK)return fail("initialize");
    r.initialized=true;
    const auto version=openni::OpenNI::getVersion();
    emit("SDK_INITIALIZED",",\"sdk\":"+quote((std::to_string(version.major)+"."+std::to_string(version.minor)+"."+std::to_string(version.maintenance)+"."+std::to_string(version.build)).c_str()));
    openni::Array<openni::DeviceInfo> devices;
    openni::OpenNI::enumerateDevices(&devices);
    if(devices.getSize()>256)return fail("enumeration_capacity");
    const char* selected=nullptr;int matches=0;
    for(int i=0;i<devices.getSize();++i) {
        const auto& d=devices[i];
        emit("DEVICE_CANDIDATE",",\"vid\":"+std::to_string(d.getUsbVendorId())+",\"pid\":"+std::to_string(d.getUsbProductId())+",\"name\":"+quote(d.getName())+",\"uri\":"+quote(d.getUri()));
        if(d.getUsbVendorId()==0x2bc5&&d.getUsbProductId()==0x0403&&(!argv[1][0]||std::strcmp(argv[1],d.getUri())==0)){selected=d.getUri();++matches;}
    }
    if(matches!=1)return fail("exact_device_selection");
    emit("DEVICE_ENUMERATED",",\"vid\":11205,\"pid\":1027,\"uri\":"+quote(selected));
    emit("DEVICE_OPEN_ATTEMPT");
    if(r.device.open(selected)!=openni::STATUS_OK)return fail("device_open");
    emit("DEVICE_OPENED");
    char firmware[256]={};int firmware_size=255;
    if(r.device.isPropertySupported(ONI_DEVICE_PROPERTY_FIRMWARE_VERSION)&&r.device.getProperty(ONI_DEVICE_PROPERTY_FIRMWARE_VERSION,firmware,&firmware_size)==openni::STATUS_OK) {
        firmware[255]=0;emit("FIRMWARE_READ",",\"firmware\":"+quote(firmware));
    } else emit("FIRMWARE_UNAVAILABLE");
    emit("DEPTH_STREAM_CREATE_ATTEMPT");
    if(r.stream.create(r.device,openni::SENSOR_DEPTH)!=openni::STATUS_OK)return fail("stream_create");
    emit("DEPTH_STREAM_CREATED");
    const auto& modes=r.stream.getSensorInfo().getSupportedVideoModes();
    if(modes.getSize()>256)return fail("mode_capacity");
    bool chosen=false;
    for(int i=0;i<modes.getSize();++i) {
        const auto& m=modes[i];
        emit("SUPPORTED_MODE",",\"width\":"+std::to_string(m.getResolutionX())+",\"height\":"+std::to_string(m.getResolutionY())+",\"fps\":"+std::to_string(m.getFps())+",\"pixel_format\":"+std::to_string(int(m.getPixelFormat())));
        if(!chosen && m.getResolutionX()==width && m.getResolutionY()==height && m.getFps()==fps && (m.getPixelFormat()==openni::PIXEL_FORMAT_DEPTH_1_MM||m.getPixelFormat()==openni::PIXEL_FORMAT_DEPTH_100_UM)) {
            if(r.stream.setVideoMode(m)!=openni::STATUS_OK)return fail("set_mode");
            chosen=true;
        }
    }
    if(!chosen)return fail("requested_mode_not_supported");
    if(r.stream.setMirroringEnabled(false)!=openni::STATUS_OK)return fail("disable_mirroring");
    emit("DEPTH_STREAM_START_ATTEMPT");
    if(r.stream.start()!=openni::STATUS_OK)return fail("stream_start");
    emit("DEPTH_STREAM_STARTED");
    const auto negotiated=r.stream.getVideoMode();
    const int format=int(negotiated.getPixelFormat());
    if(negotiated.getResolutionX()!=width||negotiated.getResolutionY()!=height||negotiated.getFps()!=fps||(format!=100&&format!=101))return fail("negotiated_mode_changed");
    const double scale=format==100?.001:.0001;
    const double start=host_time();
    int reads=0,usable=0;uint64_t last_stamp=0;int last_sequence=-1;
    while(reads<count && host_time()-start<seconds) {
        openni::VideoStream* streams[]={&r.stream};int ready=-1;
        const auto status=openni::OpenNI::waitForAnyStream(streams,1,&ready,100);
        ++reads;
        if(status==openni::STATUS_TIME_OUT){emit("FRAME_TIMEOUT");continue;}
        if(status!=openni::STATUS_OK)return fail("wait_stream");
        openni::VideoFrameRef f;
        if(r.stream.readFrame(&f)!=openni::STATUS_OK)return fail("read_frame");
        const int w=f.getWidth(),h=f.getHeight(),stride=f.getStrideInBytes();
        if(!f.isValid()||!f.getData()||w!=width||h!=height||stride<w*2||stride>width*2+65536||f.getDataSize()<0||uint64_t(f.getDataSize())<uint64_t(stride)*uint64_t(h)||int(f.getVideoMode().getPixelFormat())!=format) {
            emit("INVALID_DEPTH_FRAME",",\"reason\":\"shape_stride_bounds_format\"");continue;
        }
        const uint64_t stamp=f.getTimestamp();const int sequence=f.getFrameIndex();
        if(sequence<0||(last_sequence>=0&&(stamp<=last_stamp||sequence<=last_sequence))) {
            emit("INVALID_DEPTH_FRAME",",\"reason\":\"timestamp_or_sequence_regression\"");continue;
        }
        last_stamp=stamp;last_sequence=sequence;
        std::vector<double> values;values.reserve(size_t(w)*size_t(h));
        const auto* bytes=static_cast<const uint8_t*>(f.getData());
        size_t invalid=0;
        for(int y=0;y<h;++y)for(int x=0;x<w;++x) {
            uint16_t value=0;std::memcpy(&value,bytes+size_t(y)*size_t(stride)+size_t(x)*2,2);
            if(!value||value==65535){++invalid;continue;}
            values.push_back(double(value)*scale);
        }
        if(values.empty()){emit("INVALID_DEPTH_FRAME",",\"reason\":\"no_valid_raw_pixels\"");continue;}
        const size_t mid=values.size()/2;std::nth_element(values.begin(),values.begin()+mid,values.end());
        const auto range=std::minmax_element(values.begin(),values.end());
        char fields[1400];
        std::snprintf(fields,sizeof(fields),",\"width\":%d,\"height\":%d,\"stride_bytes\":%d,\"pixel_format\":%d,\"scale_m\":%.9g,\"sensor_us\":%llu,\"sequence\":%d,\"valid_pixels\":%zu,\"invalid_pixels\":%zu,\"median_axial_m\":%.9g,\"minimum_axial_m\":%.9g,\"maximum_axial_m\":%.9g,\"units_verified\":false,\"alignment_verified\":false",w,h,stride,format,scale,static_cast<unsigned long long>(stamp),sequence,values.size(),invalid,values[mid],*range.first,*range.second);
        emit("VALID_DEPTH_FRAME_RECEIVED",fields);++usable;
    }
    emit("CAPTURE_COMPLETED",",\"attempts\":"+std::to_string(reads)+",\"usable_frames\":"+std::to_string(usable));
    // Raw frames alone never qualify units, distance accuracy or RGB registration.
    return usable?0:3;
}
