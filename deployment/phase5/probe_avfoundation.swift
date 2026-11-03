// Read-only camera configuration probe; capture optional and never selects another camera.
import Foundation
import AVFoundation
import CoreMedia

final class Sink: NSObject, AVCaptureVideoDataOutputSampleBufferDelegate {
    var count = 0
    var width = 0
    var height = 0
    func captureOutput(_ output: AVCaptureOutput, didOutput sample: CMSampleBuffer,
                       from connection: AVCaptureConnection) {
        count += 1
        if let pixel = CMSampleBufferGetImageBuffer(sample) {
            width = CVPixelBufferGetWidth(pixel); height = CVPixelBufferGetHeight(pixel)
        }
    }
}
let devices = AVCaptureDevice.DiscoverySession(deviceTypes: [.external], mediaType: .video,
                                              position: .unspecified).devices
let matches = devices.filter { $0.localizedName == "Astra Pro HD Camera" }
guard matches.count == 1 else { print("{\"status\":\"exact_astra_rgb_not_unique\"}"); exit(2) }
let device = matches[0]
var lockStatus = "not_attempted"
do { try device.lockForConfiguration(); device.unlockForConfiguration(); lockStatus = "ok" }
catch { lockStatus = String(describing: error) }
let sink = Sink()
let session = AVCaptureSession()
var status = "blocked"
do {
    let input = try AVCaptureDeviceInput(device: device)
    if session.canAddInput(input) {
        session.addInput(input)
        let output = AVCaptureVideoDataOutput()
        output.alwaysDiscardsLateVideoFrames = true
        output.setSampleBufferDelegate(sink, queue: DispatchQueue(label: "echotouch.camera.probe"))
        if session.canAddOutput(output) {
            session.addOutput(output); session.startRunning()
            RunLoop.current.run(until: Date(timeIntervalSinceNow: 3))
            session.stopRunning(); status = sink.count > 0 ? "rgb_captured" : "no_frames"
        }
    }
} catch { status = String(describing: error) }
let result: [String: Any] = ["device": device.localizedName, "lock":lockStatus,
    "status": status, "frames":sink.count, "width":sink.width, "height":sink.height,
    "depth": "not_attempted_openni_required"]
let data = try JSONSerialization.data(withJSONObject: result, options: [.sortedKeys])
print(String(data:data,encoding:.utf8)!)
