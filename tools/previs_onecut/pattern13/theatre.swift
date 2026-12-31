// Macで1倍試写。AVPlayerが送る映像の時刻と、作品のトラックだけを音量調整の前に採取。
// 机のスピーカーは --room 指定時だけ使う。システム音量と他アプリの音声には触れない。
import AppKit
import AVFoundation
import MediaToolbox
import QuartzCore

private final class Ear {
    let size: Int
    let samples: UnsafeMutablePointer<Float>
    let coverage: UnsafeMutablePointer<UInt8>
    var format = AudioStreamBasicDescription()
    var error: OSStatus = 0
    var pulled = 0
    var speakers = false

    init(count: Int) {
        size = count
        samples = .allocate(capacity: size*2)
        coverage = .allocate(capacity: size)
        samples.initialize(repeating: 0, count: size*2)
        coverage.initialize(repeating: 0, count: size)
    }
    deinit {
        samples.deallocate()
        coverage.deallocate()
    }
    func process(_ list: UnsafeMutablePointer<AudioBufferList>, _ start: CMTime, _ n: Int) {
        guard start.isNumeric, n > 0 else { return }
        let planes = UnsafeMutableAudioBufferListPointer(list)
        guard format.mSampleRate == 48000, format.mBitsPerChannel == 32,
              format.mFormatFlags & kAudioFormatFlagIsFloat != 0,
              format.mChannelsPerFrame == 2, (planes.count == 1 || planes.count == 2) else {
            error = -50
            return
        }
        let base = Int((48000*start.seconds).rounded())
        let head = max(0,-base), end = min(n,size-base)
        if end <= head { return }
        let stride = planes.count == 1 ? 2 : 1
        for ch in 0..<2 {
            let buffer = planes[planes.count == 1 ? 0 : ch]
            guard let ptr = buffer.mData?.assumingMemoryBound(to:Float.self),
                  Int(buffer.mDataByteSize) >= n*stride*4 else { error = -51; return }
            let offset = stride == 2 ? ch : 0
            for i in head..<end { samples[2*(base+i)+ch] = ptr[i*stride+offset] }
        }
        coverage.advanced(by:base+head).update(repeating:1,count:end-head)
        pulled += end-head
    }
    func listen(to audio: AVAssetTrack) throws -> AVAudioMix {
        var callbacks = MTAudioProcessingTapCallbacks(
            version:kMTAudioProcessingTapCallbacksVersion_0,
            clientInfo:Unmanaged.passRetained(self).toOpaque(),
            init:{ _,raw,p in p.pointee = raw },
            finalize:{ tap in Unmanaged<Ear>.fromOpaque(MTAudioProcessingTapGetStorage(tap)).release() },
            prepare:{ tap,_,format in
                Unmanaged<Ear>.fromOpaque(MTAudioProcessingTapGetStorage(tap))
                    .takeUnretainedValue().format = format.pointee
            }, unprepare:nil, process:{ tap,n,_,list,count,flags in
                let ear = Unmanaged<Ear>.fromOpaque(MTAudioProcessingTapGetStorage(tap)).takeUnretainedValue()
                var range = CMTimeRange.invalid
                let code = MTAudioProcessingTapGetSourceAudio(tap,n,list,flags,&range,count)
                if code != noErr { ear.error = code; count.pointee = 0; return }
                ear.process(list,range.start,count.pointee)
                // AVPlayer 自体をミュートすると、先読み以降の検品用標本まで無音になる。
                // 作品の実標本を受けてから、机で鳴らさない場合だけスピーカーへの送りを止める。
                if !ear.speakers {
                    for channel in UnsafeMutableAudioBufferListPointer(list) {
                        if let p = channel.mData { memset(p,0,Int(channel.mDataByteSize)) }
                    }
                }
            })
        var holder: MTAudioProcessingTap?
        let status = MTAudioProcessingTapCreate(nil,&callbacks,kMTAudioProcessingTapCreationFlag_PreEffects,&holder)
        guard status == noErr, let tap = holder else { throw NSError(domain:"AudioTap",code:Int(status)) }
        let config = AVMutableAudioMixInputParameters(track:audio)
        config.audioTapProcessor = tap
        let mixer = AVMutableAudioMix()
        mixer.inputParameters = [config]
        return mixer
    }
}

@main @MainActor private struct Theatre {
    static func main() async throws {
        let args = CommandLine.arguments
        guard args.count >= 4, let first=Int(args[2]), first>0 else {
            throw NSError(domain:"movie first output [--window] [--room]",code:1)
        }
        let out = URL(fileURLWithPath:args[3],isDirectory:true)
        try FileManager.default.createDirectory(at:out,withIntermediateDirectories:false)
        let asset = AVURLAsset(url:URL(fileURLWithPath:args[1]))
        let duration = try await asset.load(.duration).seconds
        let frames = Int((duration*30).rounded())
        let tracks = try await asset.loadTracks(withMediaType:.audio)
        let item = AVPlayerItem(asset:asset)
        let ear = Ear(count:1600*frames)
        guard let track = tracks.first else { throw NSError(domain:"音声が必要",code:2) }
        ear.speakers=args.contains("--room")
        item.audioMix = try ear.listen(to:track)
        let output=AVPlayerItemVideoOutput(pixelBufferAttributes:nil)
        item.add(output)
        let player=AVPlayer(playerItem:item)
        if ear.speakers { player.volume=0.18 }
        player.automaticallyWaitsToMinimizeStalling=false
        var window: NSWindow?
        var layer: AVPlayerLayer?
        if args.contains("--window") {
            let app=NSApplication.shared
            app.setActivationPolicy(.accessory)
            let area=NSScreen.main?.visibleFrame ?? NSRect(x:0,y:0,width:960,height:540)
            let w=min(1280,min(area.width-32,(area.height-74)*16/9))
            let view=NSWindow(contentRect:NSRect(x:area.midX-w/2,y:area.midY-w*9/32,width:w,height:w*9/16),
                styleMask:[.titled,.nonactivatingPanel], backing:.buffered, defer:false)
            let video=AVPlayerLayer(player:player)
            view.backgroundColor = .black
            view.isReleasedWhenClosed=false
            view.title="Dear Mars    ／    1×"
            view.contentView?.wantsLayer=true
            view.contentView?.layer=video
            view.orderFront(nil)
            layer=video
            window=view
        }
        let begin=CACurrentMediaTime()
        while item.status == .unknown && CACurrentMediaTime()-begin<12 {
            try await Task.sleep(nanoseconds:8_000_000)
        }
        guard item.status == .readyToPlay,await player.preroll(atRate:1) else {
            throw item.error ?? NSError(domain:"AVPlayer",code:3)
        }
        let zero=CACurrentMediaTime()
        player.playImmediately(atRate:1)
        let rate=player.rate
        var base:Double?
        var stamps:[[Double]]=[]
        var failures:[String]=[]
        var visible = false
        while CACurrentMediaTime()-zero<duration+10 {
            let host=CACurrentMediaTime()
            let now=output.itemTime(forHostTime:host)
            if base == nil && now.isNumeric && now.seconds>0.003 { base=host-now.seconds }
            if now.isNumeric && output.hasNewPixelBuffer(forItemTime:now) {
                var pts=CMTime.invalid
                if let _=output.copyPixelBuffer(forItemTime:now,itemTimeForDisplay:&pts),pts.isNumeric {
                    let g=first+Int((pts.seconds*30).rounded())
                    stamps.append([Double(g),host-zero,pts.seconds,now.seconds])
                    if let layer=layer,layer.isReadyForDisplay { visible=true }
                }
            }
            if player.rate==0 && item.currentTime().seconds>=duration-0.001 { break }
            if let error=item.error { failures.append(error.localizedDescription); break }
            try await Task.sleep(nanoseconds:2_300_000)
        }
        let elapsed=CACurrentMediaTime()-(base ?? zero)
        let finalTime=item.currentTime().seconds
        player.pause()
        window?.orderOut(nil)
        window?.close()
        let seen=Set(stamps.map{Int($0[0])})
        let missing=Set(first..<(first+frames)).subtracting(seen).sorted()
        if abs(finalTime-duration)>0.001 { failures.append("未完走") }
        if ear.error != noErr { failures.append("音声処理 "+String(ear.error)) }
        let actual=UnsafeBufferPointer(start:ear.coverage,count:ear.size).reduce(0){$0+Int($1)}
        let peak=UnsafeBufferPointer(start:ear.samples,count:ear.size*2).reduce(Float(0)){max($0,abs($1))}
        let info:[String:Any]=["total":stamps.count,"unique":seen.count,"marks":stamps,"first":first,
            "missing":missing,"dropped":missing.count,"duration":duration,"elapsed":elapsed,"rate":rate,
            "sampleRate":ear.format.mSampleRate,"channels":ear.format.mChannelsPerFrame,"samples":actual,
            "pulled":ear.pulled,"peak":peak,"window":visible,"speakers":ear.speakers,"errors":failures]
        let log=try JSONSerialization.data(withJSONObject:info,options:[.sortedKeys])
        try log.write(to:out.appendingPathComponent("playback.json"),options:.withoutOverwriting)
        try Data(bytes:ear.samples,count:ear.size*8).write(to:out.appendingPathComponent("tap.f32"),options:.withoutOverwriting)
        print("Presented",stamps.count,"Dropped",missing.count,"Sample pairs",actual,"Elapsed",elapsed,failures)
    }
}
