// macOS 標準プレーヤーで映像の提示時刻と、同じ再生中の音声デコード量を同時に記録する。
import Foundation
import AVFoundation
import MediaToolbox
import QuartzCore

private final class Meter {
    var samples: Int = 0
    var bytes: Int = 0
    var error: OSStatus = 0
    var sampleRate: Double = 0
}

private func meterMix(_ audio: AVAssetTrack, _ meter: Meter) throws -> AVAudioMix {
    var callbacks = MTAudioProcessingTapCallbacks(
        version: kMTAudioProcessingTapCallbacksVersion_0,
        clientInfo: Unmanaged.passRetained(meter).toOpaque(),
        init: { _, pointer, storage in storage.pointee = pointer },
        finalize: { tap in Unmanaged<Meter>.fromOpaque(MTAudioProcessingTapGetStorage(tap)).release() },
        prepare: { tap, _, format in
            Unmanaged<Meter>.fromOpaque(MTAudioProcessingTapGetStorage(tap))
                .takeUnretainedValue().sampleRate = format.pointee.mSampleRate
        },
        unprepare: nil,
        process: { tap, n, _, list, frames, flags in
            let info = Unmanaged<Meter>.fromOpaque(MTAudioProcessingTapGetStorage(tap)).takeUnretainedValue()
            let code = MTAudioProcessingTapGetSourceAudio(tap, n, list, flags, nil, frames)
            if code != noErr {
                info.error = code
                frames.pointee = 0
                return
            }
            info.samples += frames.pointee
            for buffer in UnsafeMutableAudioBufferListPointer(list) {
                info.bytes += Int(buffer.mDataByteSize)
            }
        })
    var output: MTAudioProcessingTap?
    let status = MTAudioProcessingTapCreate(nil, &callbacks, kMTAudioProcessingTapCreationFlag_PreEffects, &output)
    guard status == noErr, let tap = output else {
        throw NSError(domain: "AudioTap", code: Int(status))
    }
    let audioParams = AVMutableAudioMixInputParameters(track: audio)
    audioParams.audioTapProcessor = tap
    let mix = AVMutableAudioMix()
    mix.inputParameters = [audioParams]
    return mix
}

@main @MainActor private struct Observe {
    static func main() async throws {
        let args = CommandLine.arguments
        guard args.count == 3, let first = Int(args[2]) else {
            throw NSError(domain: "movie first", code: 1)
        }
        let url = URL(fileURLWithPath: args[1])
        let asset = AVURLAsset(url: url)
        let duration = try await asset.load(.duration).seconds
        let sound = try await asset.loadTracks(withMediaType: .audio)
        let item = AVPlayerItem(asset: asset)
        let meter = Meter()
        if let audio = sound.first { item.audioMix = try meterMix(audio, meter) }
        let output = AVPlayerItemVideoOutput(pixelBufferAttributes: nil)
        output.suppressesPlayerRendering = true
        item.add(output)
        let player = AVPlayer(playerItem: item)
        player.isMuted = true
        player.automaticallyWaitsToMinimizeStalling = false
        let begin = CACurrentMediaTime()
        while item.status == .unknown && CACurrentMediaTime() - begin < 10 {
            try await Task.sleep(nanoseconds: 8_000_000)
        }
        guard item.status == .readyToPlay, await player.preroll(atRate: 1) else {
            throw item.error ?? NSError(domain: "AVPlayerItem", code: 1)
        }
        var last = first-1
        var moving: Double?
        var stamps: [[Double]] = []
        var holes: [[Int]] = []
        var errors: [String] = []
        let zero = CACurrentMediaTime()
        player.playImmediately(atRate: 1)
        let rate = player.rate
        while CACurrentMediaTime() - zero < duration+8 {
            let host = CACurrentMediaTime()
            let now = output.itemTime(forHostTime: host)
            if moving == nil && now.isNumeric && now.seconds > 0.003 {
                // 起動時の音声デバイスの待ち時間を、再生そのものの所要時間と分ける。
                moving = host-now.seconds
            }
            if now.isNumeric && output.hasNewPixelBuffer(forItemTime: now) {
                var pts = CMTime.invalid
                if let _ = output.copyPixelBuffer(forItemTime: now, itemTimeForDisplay: &pts), pts.isNumeric {
                    let g = first + Int((pts.seconds * 30).rounded())
                    if last+1 != g { holes.append([last,g]) }
                    stamps.append([Double(g), host-zero, pts.seconds, now.seconds])
                    last = g
                }
            }
            if player.rate == 0 && item.currentTime().seconds >= duration - 0.001 { break }
            if let error = item.error { errors.append(error.localizedDescription); break }
            try await Task.sleep(nanoseconds: 2_500_000)
        }
        let wall = CACurrentMediaTime()-zero
        let startup = (moving ?? zero)-zero
        let elapsed = wall-startup
        let finalTime = item.currentTime().seconds
        player.pause()
        if abs(finalTime-duration) > 0.001 { errors.append("未完走") }
        if meter.error != noErr { errors.append("音声処理 \(meter.error)") }
        let expected = Int((duration * 30).rounded())
        let observed = Set(stamps.map { Int($0[0]) })
        let missing = Set(first..<(first+expected)).subtracting(observed).sorted()
        let results: [String:Any] = [
            "marks":stamps, "last":last, "holes":holes, "rate":rate, "duration":duration,
            "total":stamps.count, "dropped":missing.count, "missing":missing, "unique":observed.count,
            "audioBytes":meter.bytes, "samples":meter.samples, "sampleRate":meter.sampleRate,
            "wall":wall, "startup":startup, "elapsed":elapsed, "end":finalTime, "error":!errors.isEmpty, "errors":errors]
        let data = try JSONSerialization.data(withJSONObject: results,options:[.sortedKeys])
        FileHandle.standardOutput.write(data)
    }
}
