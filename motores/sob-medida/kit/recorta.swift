// uso: recorta entrada.mp4 mascara.mp4 [caminho-do-ffmpeg]  -> mascara em tons de cinza, mesmo tamanho e fps (so macOS, Vision)
import AVFoundation
import Vision
import CoreImage
let a = CommandLine.arguments
let asset = AVURLAsset(url: URL(fileURLWithPath: a[1]))
let track = asset.tracks(withMediaType: .video)[0]
let size = track.naturalSize
let W = Int(size.width), H = Int(size.height)
let reader = try AVAssetReader(asset: asset)
let out = AVAssetReaderTrackOutput(track: track, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA])
reader.add(out); reader.startReading()
let p = Process(); let pipe = Pipe()
p.executableURL = URL(fileURLWithPath: a.count > 3 ? a[3] : "/opt/homebrew/bin/ffmpeg")
p.arguments = ["-y","-v","error","-f","rawvideo","-pix_fmt","gray","-s","\(W)x\(H)","-r","\(track.nominalFrameRate)","-i","-","-c:v","libx264","-crf","10","-pix_fmt","yuv420p",a[2]]
p.standardInput = pipe; try p.run()
let ctx = CIContext()
let req = VNGeneratePersonSegmentationRequest()
req.qualityLevel = .accurate
req.outputPixelFormat = kCVPixelFormatType_OneComponent8
let seq = VNSequenceRequestHandler()
let t0 = Date(); var n = 0; var tam = ""
while let sb = out.copyNextSampleBuffer(), let px = CMSampleBufferGetImageBuffer(sb) {
  try autoreleasepool {
    try seq.perform([req], on: px)
    guard let m = req.results?.first?.pixelBuffer else { return }
    tam = "\(CVPixelBufferGetWidth(m))x\(CVPixelBufferGetHeight(m))"; let frame = CIImage(cvPixelBuffer: px)
    let mask = CIImage(cvPixelBuffer: m)
    let f = CIFilter(name: "CIEdgePreserveUpsampleFilter")!
    f.setValue(frame, forKey: kCIInputImageKey); f.setValue(mask, forKey: "inputSmallImage")
    f.setValue(5.0, forKey: "inputSpatialSigma"); f.setValue(0.08, forKey: "inputLumaSigma")
    let sx = CGFloat(W)/mask.extent.width, sy = CGFloat(H)/mask.extent.height
    let img = f.outputImage ?? mask.transformed(by: CGAffineTransform(scaleX: sx, y: sy))
    var buf = Data(count: W*H)
    buf.withUnsafeMutableBytes { ctx.render(img, toBitmap: $0.baseAddress!, rowBytes: W, bounds: CGRect(x:0,y:0,width:W,height:H), format: .R8, colorSpace: nil) }
    pipe.fileHandleForWriting.write(buf); n += 1
  }
}
pipe.fileHandleForWriting.closeFile(); p.waitUntilExit()
print("mascara nativa \(tam) quadros \(n) em \(String(format: "%.1f", Date().timeIntervalSince(t0))) s  \(W)x\(H)")
