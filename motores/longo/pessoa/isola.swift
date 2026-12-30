// isola <entrada.wav> <saida.wav>
// Passa a voz pela IA de isolamento que ja vem no macOS (AUSoundIsolation), fora do tempo real e sem internet.
// Usa o modelo de alta qualidade (macOS 15 ou mais novo) e, sem ele, o comum (macOS 13 e 14). A saida tem o tamanho e o tempo da entrada.
import AVFoundation
import AudioToolbox

func sair(_ t: String) -> Never { FileHandle.standardError.write((t + "\n").data(using: .utf8)!); exit(1) }
let a = CommandLine.arguments
guard a.count == 3 else { sair("uso: isola entrada.wav saida.wav") }
do {
    let ent = try AVAudioFile(forReading: URL(fileURLWithPath: a[1])), fmt = ent.processingFormat
    let desc = AudioComponentDescription(componentType: kAudioUnitType_Effect, componentSubType: 0x766f6973,          // 'vois'
                                         componentManufacturer: kAudioUnitManufacturer_Apple, componentFlags: 0, componentFlagsMask: 0)
    guard AudioComponentFindNext(nil, [desc]) != nil else { sair("este macOS nao tem o isolamento de voz (precisa do 13 ou mais novo)") }
    let motor = AVAudioEngine(), toca = AVAudioPlayerNode(), ia = AVAudioUnitEffect(audioComponentDescription: desc)
    motor.attach(toca); motor.attach(ia)
    motor.connect(toca, to: ia, format: fmt); motor.connect(ia, to: motor.mainMixerNode, format: fmt)
    try motor.enableManualRenderingMode(.offline, format: fmt, maximumFrameCount: 4096)
    let alta = AudioUnitSetParameter(ia.audioUnit, 1, kAudioUnitScope_Global, 0, 0, 0) == noErr                       // 0 = alta qualidade
    if !alta { AudioUnitSetParameter(ia.audioUnit, 1, kAudioUnitScope_Global, 0, 1, 0) }
    guard AudioUnitSetParameter(ia.audioUnit, 0, kAudioUnitScope_Global, 0, 100, 0) == noErr else { sair("o isolamento recusou o ajuste") }
    try motor.start()
    toca.scheduleFile(ent, at: nil); toca.play()
    var pular = Int64((ia.auAudioUnit.latency * fmt.sampleRate).rounded()), falta = ent.length                        // a IA atrasa o som: o atraso sai
    let cfg: [String: Any] = [AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: fmt.sampleRate, AVNumberOfChannelsKey: fmt.channelCount,
                              AVLinearPCMBitDepthKey: 32, AVLinearPCMIsFloatKey: true]
    let sai = try AVAudioFile(forWriting: URL(fileURLWithPath: a[2]), settings: cfg, commonFormat: .pcmFormatFloat32, interleaved: false)
    let buf = AVAudioPCMBuffer(pcmFormat: motor.manualRenderingFormat, frameCapacity: 4096)!
    while falta > 0 {
        guard try motor.renderOffline(4096, to: buf) == .success else { sair("o isolamento parou no meio") }
        let ini = min(pular, Int64(buf.frameLength)), n = min(Int64(buf.frameLength) - ini, falta)
        pular -= ini
        if n <= 0 { continue }
        let p = AVAudioPCMBuffer(pcmFormat: fmt, frameCapacity: AVAudioFrameCount(n))!
        p.frameLength = AVAudioFrameCount(n)
        for c in 0..<Int(fmt.channelCount) { memcpy(p.floatChannelData![c], buf.floatChannelData![c] + Int(ini), Int(n) * 4) }
        try sai.write(from: p)
        falta -= n
    }
    print(alta ? "alta" : "comum")
} catch { sair("\(error)") }
