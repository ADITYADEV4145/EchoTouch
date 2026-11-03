// Exact Astra Pro UVC RGB, using the active device format without taking its configuration lock.
// stdout: uint32-BE JSON length, JSON header, tightly packed BGRA bytes. stderr: diagnostics.
import Foundation
import AVFoundation
import CoreMedia
import CoreVideo

final class Sink: NSObject, AVCaptureVideoDataOutputSampleBufferDelegate {
    var sequence = 0
    func captureOutput(_ output: AVCaptureOutput, didOutput sample: CMSampleBuffer,
                       from connection: AVCaptureConnection) {
        guard let pixel = CMSampleBufferGetImageBuffer(sample) else { return }
        CVPixelBufferLockBaseAddress(pixel, .readOnly)
        defer { CVPixelBufferUnlockBaseAddress(pixel, .readOnly) }
        let width = CVPixelBufferGetWidth(pixel), height = CVPixelBufferGetHeight(pixel)
        let stride = CVPixelBufferGetBytesPerRow(pixel)
        guard width > 0 && height > 0 && width <= 4096 && height <= 2160,
              CVPixelBufferGetPixelFormatType(pixel) == kCVPixelFormatType_32BGRA,
              let base = CVPixelBufferGetBaseAddress(pixel) else { return }
        var bytes = Data(capacity: width * height * 4)
        for row in 0..<height { bytes.append(base.advanced(by:row * stride).assumingMemoryBound(to:UInt8.self), count:width * 4) }
        let header: [String:Any] = ["width":width,"height":height,"bytes":bytes.count,
            "sequence":sequence,"host_s":Double(DispatchTime.now().uptimeNanoseconds)/1e9,
            "presentation_s":CMSampleBufferGetPresentationTimeStamp(sample).seconds,
            "device":"Astra Pro HD Camera","layout":"BGRA8"]
        sequence += 1
        guard let json = try? JSONSerialization.data(withJSONObject:header) else { return }
        var length = UInt32(json.count).bigEndian
        withUnsafeBytes(of:&length) { FileHandle.standardOutput.write(Data($0)) }
        FileHandle.standardOutput.write(json); FileHandle.standardOutput.write(bytes)
    }
}
let matches = AVCaptureDevice.DiscoverySession(deviceTypes:[.external],mediaType:.video,
                                               position:.unspecified).devices.filter {
    $0.localizedName == "Astra Pro HD Camera"
}
guard matches.count == 1 else { fputs("Exact Astra Pro RGB camera not uniquely available\n",stderr); exit(2) }
let session = AVCaptureSession(), sink = Sink()
do {
    let input = try AVCaptureDeviceInput(device:matches[0])
    guard session.canAddInput(input) else { exit(3) }
    session.addInput(input)
    let output = AVCaptureVideoDataOutput()
    output.videoSettings = [kCVPixelBufferPixelFormatTypeKey as String:kCVPixelFormatType_32BGRA]
    output.alwaysDiscardsLateVideoFrames = true
    output.setSampleBufferDelegate(sink,queue:DispatchQueue(label:"echotouch.astra.rgb"))
    guard session.canAddOutput(output) else { exit(4) }
    session.addOutput(output); session.startRunning()
    let duration = CommandLine.arguments.count > 1 ? Double(CommandLine.arguments[1]) ?? 60 : 60
    RunLoop.current.run(until:Date(timeIntervalSinceNow:min(max(duration,1),3600)))
    session.stopRunning()
} catch { fputs("Astra RGB unavailable: \(error)\n",stderr); exit(5) }
