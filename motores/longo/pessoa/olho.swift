// Olhos da pessoa editada (so macOS, Vision).
//   olho analisar entrada.mp4 saida.json [passo_s]       -> rosto, para onde olha, maos e area da pessoa
//   olho rosto    entrada.mp4 saida.json                 -> em cada quadro: rosto, labios, abertura da boca e olhos
//   olho mascara  entrada.mp4 mascara.mp4 ffmpeg [modo]  -> mascara em cinza; modo: pessoa | frente (padrao)
// "frente" = primeiro plano por instancia (borda melhor, pega microfone na mao) limitado ao que toca a pessoa;
// no macOS antigo cai sozinho para "pessoa".
// A entrada deve estar ja girada e em quadros constantes (quem prepara e o pessoa.py).
import AVFoundation
import Vision
import CoreImage

let a = CommandLine.arguments
guard a.count > 3 else { print("uso: olho analisar|rosto|mascara ..."); exit(2) }
let asset = AVURLAsset(url: URL(fileURLWithPath: a[2]))
let track = asset.tracks(withMediaType: .video)[0]
let W = Int(track.naturalSize.width), H = Int(track.naturalSize.height)
let fps = Double(track.nominalFrameRate)
let reader = try AVAssetReader(asset: asset)
let out = AVAssetReaderTrackOutput(track: track, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA])
out.alwaysCopiesSampleData = false
reader.add(out); reader.startReading()
let ctx = CIContext()

func cinza(_ img: CIImage, _ w: Int, _ h: Int) -> Data {
  var buf = Data(count: w * h)
  buf.withUnsafeMutableBytes { ctx.render(img, toBitmap: $0.baseAddress!, rowBytes: w, bounds: CGRect(x: 0, y: 0, width: w, height: h), format: .R8, colorSpace: nil) }
  return buf
}
func esticar(_ m: CIImage) -> CIImage {
  return m.transformed(by: CGAffineTransform(scaleX: CGFloat(W) / m.extent.width, y: CGFloat(H) / m.extent.height))
}

if a[1] == "rosto" {
  var lista: [Any] = []
  while let sb = out.copyNextSampleBuffer(), let px = CMSampleBufferGetImageBuffer(sb) {
    try autoreleasepool {
      let r = VNDetectFaceLandmarksRequest()
      try VNImageRequestHandler(cvPixelBuffer: px, options: [:]).perform([r])
      guard let f = (r.results ?? []).max(by: { $0.boundingBox.width < $1.boundingBox.width }) else { lista.append(NSNull()); return }
      let b = f.boundingBox
      var d: [String: Any] = ["r": [b.minX, 1 - b.maxY, b.width, b.height].map { Double($0) }]
      func pontos(_ g: VNFaceLandmarkRegion2D?) -> [(Double, Double)] {
        return (g?.normalizedPoints ?? []).map { (Double(b.minX + CGFloat($0.x) * b.width), Double(1 - (b.minY + CGFloat($0.y) * b.height))) }
      }
      func caixa(_ p: [(Double, Double)]) -> [Double] { return [p.map { $0.0 }.min()!, p.map { $0.1 }.min()!, p.map { $0.0 }.max()!, p.map { $0.1 }.max()!] }
      if let l = f.landmarks {
        let fora = pontos(l.outerLips), dentro = pontos(l.innerLips)
        if fora.count > 2 { d["boca"] = caixa(fora) }
        if dentro.count > 2 { let c = caixa(dentro); d["abre"] = (c[3] - c[1]) / Double(b.height) }
        d["olhos"] = [l.leftEye, l.rightEye].map { pontos($0) }.filter { $0.count > 2 }.map { caixa($0) }
      }
      lista.append(d)
    }
  }
  try JSONSerialization.data(withJSONObject: ["w": W, "h": H, "fps": fps, "quadros": lista]).write(to: URL(fileURLWithPath: a[3]))
  exit(0)
}

if a[1] == "analisar" {
  let passo = max(1, Int(((a.count > 4 ? Double(a[4]) : nil) ?? 0.5) * fps + 0.5))
  var lista: [[String: Any]] = []
  var i = 0
  while let sb = out.copyNextSampleBuffer(), let px = CMSampleBufferGetImageBuffer(sb) {
    defer { i += 1 }
    if i % passo != 0 { continue }
    try autoreleasepool {
      let rostos = VNDetectFaceLandmarksRequest()
      let maos = VNDetectHumanHandPoseRequest(); maos.maximumHandCount = 2
      let seg = VNGeneratePersonSegmentationRequest(); seg.qualityLevel = .balanced; seg.outputPixelFormat = kCVPixelFormatType_OneComponent8
      try VNImageRequestHandler(cvPixelBuffer: px, options: [:]).perform([rostos, maos, seg])
      var item: [String: Any] = ["t": Double(i) / fps]
      var fs: [[String: Any]] = []
      for f in (rostos.results ?? []) {
        let b = f.boundingBox
        var d: [String: Any] = ["x": b.minX, "y": 1 - b.maxY, "w": b.width, "h": b.height]
        // para onde a cabeca esta virada: nariz em relacao ao meio do contorno (negativo = esquerda da imagem)
        if let l = f.landmarks, let n = l.nose, let c = l.faceContour {
          let nx = n.normalizedPoints.map { Double($0.x) }.reduce(0, +) / Double(max(1, n.pointCount))
          let xs = c.normalizedPoints.map { Double($0.x) }
          d["olhar"] = nx - ((xs.min() ?? 0) + (xs.max() ?? 1)) / 2
        }
        fs.append(d)
      }
      item["rostos"] = fs.sorted { ($0["w"] as! CGFloat) > ($1["w"] as! CGFloat) }
      var ms: [[String: Any]] = []
      for m in (maos.results ?? []) {
        if let p = try? m.recognizedPoints(.all) {
          let bons = p.values.filter { $0.confidence > 0.4 }
          if bons.count < 6 { continue }
          let ponta = p[.indexTip], punho = p[.wrist]
          var d: [String: Any] = ["x": bons.map { Double($0.location.x) }.reduce(0, +) / Double(bons.count),
                                  "y": 1 - bons.map { Double($0.location.y) }.reduce(0, +) / Double(bons.count)]
          if let t = ponta, let w = punho, t.confidence > 0.4, w.confidence > 0.4 {
            d["dx"] = Double(t.location.x - w.location.x); d["dy"] = Double(w.location.y - t.location.y)
          }
          ms.append(d)
        }
      }
      item["maos"] = ms
      if let m = seg.results?.first?.pixelBuffer {
        let mi = CIImage(cvPixelBuffer: m); let w = Int(mi.extent.width), h = Int(mi.extent.height)
        let d = cinza(mi, w, h)
        var x0 = w, y0 = h, x1 = -1, y1 = -1, n = 0
        for y in 0..<h { for x in 0..<w where d[y * w + x] > 128 { n += 1; x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y) } }
        item["area"] = Double(n) / Double(w * h)
        if x1 >= 0 { item["caixa"] = [Double(x0) / Double(w), Double(y0) / Double(h), Double(x1 + 1) / Double(w), Double(y1 + 1) / Double(h)] }
      }
      lista.append(item)
    }
  }
  let j = try JSONSerialization.data(withJSONObject: ["w": W, "h": H, "fps": fps, "quadros": i, "amostras": lista])
  try j.write(to: URL(fileURLWithPath: a[3]))
  exit(0)
}

// A mao que entra no quadro longe do corpo fica fora da instancia da pessoa e sumiria do video.
// Onde a segmentacao de pessoas ve um pedaco inteiro que a instancia nao tem, vale a segmentacao.
func comMaosSoltas(_ instancia: Data, _ segmentacao: Data, _ W: Int, _ H: Int) -> Data {
  let inst = [UInt8](instancia), seg = [UInt8](segmentacao)
  let c = max(4, max(W, H) / 240), w = W / c, h = H / c          // celulas de 8 px em 1920
  var falta = [Bool](repeating: false, count: w * h)
  for y in 0..<h { for x in 0..<w { let i = (y * c + c / 2) * W + x * c + c / 2; falta[y * w + x] = seg[i] > 150 && inst[i] < 25 } }
  var visto = falta.map { !$0 }, solto = [Bool](repeating: false, count: w * h), algum = false
  for s in 0..<(w * h) where !visto[s] {
    var fila = [s], k = 0, grosso = 0
    visto[s] = true
    while k < fila.count {
      let q = fila[k], x = q % w, y = q / w
      k += 1
      var viz = 0
      for (dx, dy) in [(1, 0), (-1, 0), (0, 1), (0, -1)] {
        let nx = x + dx, ny = y + dy
        if nx < 0 || ny < 0 || nx >= w || ny >= h { viz += 1; continue }
        let t = ny * w + nx
        if falta[t] { viz += 1 }
        if !visto[t] { visto[t] = true; fila.append(t) }
      }
      if viz == 4 { grosso += 1 }
    }
    if grosso * 1200 > w * h {                                     // um pedaco de verdade, e nao so a diferenca de borda entre as duas
      algum = true
      for q in fila { for dy in -3...3 { for dx in -3...3 {
        let nx = q % w + dx, ny = q / w + dy
        if nx >= 0 && ny >= 0 && nx < w && ny < h { solto[ny * w + nx] = true }
      } } }
    }
  }
  if !algum { return instancia }
  var fora = inst
  for y in 0..<H { for x in 0..<W where solto[min(h - 1, y / c) * w + min(w - 1, x / c)] { let i = y * W + x; fora[i] = max(fora[i], seg[i]) } }
  return Data(fora)
}

// mascara
let modo = a.count > 5 ? a[5] : "frente"
let p = Process(); let pipe = Pipe()
p.executableURL = URL(fileURLWithPath: a[4])
p.arguments = ["-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "\(W)x\(H)", "-r", "\(fps)", "-i", "-",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "8", "-pix_fmt", "yuv420p", "-color_range", "pc", a[3]]
p.standardInput = pipe; try p.run()
let req = VNGeneratePersonSegmentationRequest(); req.qualityLevel = .accurate; req.outputPixelFormat = kCVPixelFormatType_OneComponent8
let seq = VNSequenceRequestHandler()
var n = 0, caiu = 0
while let sb = out.copyNextSampleBuffer(), let px = CMSampleBufferGetImageBuffer(sb) {
  try autoreleasepool {
    try seq.perform([req], on: px)
    guard let m = req.results?.first?.pixelBuffer else { return }
    let frame = CIImage(cvPixelBuffer: px)
    let mask = CIImage(cvPixelBuffer: m)
    let f = CIFilter(name: "CIEdgePreserveUpsampleFilter")!
    f.setValue(frame, forKey: kCIInputImageKey); f.setValue(mask, forKey: "inputSmallImage")
    f.setValue(3.0, forKey: "inputSpatialSigma"); f.setValue(0.12, forKey: "inputLumaSigma")
    let pessoa = f.outputImage ?? esticar(mask)
    var buf = cinza(pessoa, W, H)
    if modo == "frente", #available(macOS 14.0, *) {
      let inst = VNGenerateForegroundInstanceMaskRequest()
      let h = VNImageRequestHandler(cvPixelBuffer: px, options: [:])
      try h.perform([inst])
      var ok = false
      if let r = inst.results?.first {
        // fica so a instancia que e a pessoa (ou esta agarrada nela)
        var escolhidas = IndexSet()
        for k in r.allInstances {
          let mk = try r.generateScaledMaskForImage(forInstances: IndexSet(integer: k), from: h)
          let d = cinza(CIImage(cvPixelBuffer: mk), W, H)
          var dentro = 0, total = 0
          var y = 0
          while y < H { var x = 0; while x < W { if d[y * W + x] > 128 { total += 1; if buf[y * W + x] > 128 { dentro += 1 } }; x += 4 }; y += 4 }
          if total > 0 && Double(dentro) / Double(total) > 0.35 { escolhidas.insert(k) }
        }
        if !escolhidas.isEmpty {
          let mk = try r.generateScaledMaskForImage(forInstances: escolhidas, from: h)
          buf = comMaosSoltas(cinza(CIImage(cvPixelBuffer: mk), W, H), buf, W, H); ok = true
        }
      }
      if !ok { caiu += 1 }
    }
    pipe.fileHandleForWriting.write(buf); n += 1
  }
}
pipe.fileHandleForWriting.closeFile(); p.waitUntilExit()
print("mascara \(modo): \(n) quadros \(W)x\(H)\(caiu > 0 ? ", \(caiu) sem instancia (usou a da pessoa)" : "")")
exit(p.terminationStatus)
