// macOS の実デコーダで全コマを読み、画素、PTS、音声のサンプル数を対照する。
import AVFoundation
import AudioToolbox
import CoreVideo
import CryptoKit
import Foundation

enum ReviewError: Error { case failed(String) }
func check(_ value: Bool, _ tag: String) throws {
    guard value else { throw ReviewError.failed(tag) }
}
func digest(_ sequence: [SHA256.Digest]) -> String {
    var hash = SHA256()
    for item in sequence { item.withUnsafeBytes { hash.update(bufferPointer: $0) } }
    return hash.finalize().map { String(format: "%02x", $0) }.joined()
}

func decodeAudio(_ asset: AVURLAsset, _ track: AVAssetTrack, _ frames: Int64) async throws -> [String:Any] {
    let range = try await track.load(.timeRange)
    let reader = try AVAssetReader(asset:asset)
    let settings:[String:Any] = [AVFormatIDKey:kAudioFormatLinearPCM, AVLinearPCMIsFloatKey:true,
        AVLinearPCMBitDepthKey:32, AVLinearPCMIsBigEndianKey:false, AVLinearPCMIsNonInterleaved:false]
    let output = AVAssetReaderTrackOutput(track:track,outputSettings:settings)
    try check(reader.canAdd(output),"音声の復号設定")
    reader.add(output)
    try check(reader.startReading(),reader.error?.localizedDescription ?? "音声読取")
    var count:Int64 = 0
    var maxPeak:Float = 0
    var clipping = 0
    var begin:Double = -1
    var stop:Double = -1
    var channels = 0
    while let buffer = output.copyNextSampleBuffer() {
        guard let fmt=CMSampleBufferGetFormatDescription(buffer),
              let stream=CMAudioFormatDescriptionGetStreamBasicDescription(fmt)?.pointee,
              let block=CMSampleBufferGetDataBuffer(buffer) else {throw ReviewError.failed("PCMの取得")}
        channels=Int(stream.mChannelsPerFrame)
        try check(stream.mSampleRate==48000 && channels==2 && stream.mBitsPerChannel==32,"PCMの仕様")
        let n = CMSampleBufferGetNumSamples(buffer)
        let t = CMSampleBufferGetPresentationTimeStamp(buffer).seconds
        if begin<0 { begin=t }
        stop=t+Double(n)/48000
        var pcm=Array(repeating: Float(0),count:n*channels)
        let status=pcm.withUnsafeMutableBytes { blockData in
            CMBlockBufferCopyDataBytes(block,atOffset:0,dataLength:blockData.count,destination:blockData.baseAddress!)
        }
        try check(status==kCMBlockBufferNoErr,"PCMの読み出し")
        for value in pcm {
            try check(value.isFinite,"非数")
            maxPeak=max(maxPeak,abs(value))
            if abs(value)>=1 {clipping+=1}
        }
        count+=Int64(n)
    }
    try check(reader.status == .completed,reader.error?.localizedDescription ?? "音声読取")
    try check(clipping==0 && maxPeak>0 && abs(count-frames*1600)<1024,"音声ピークと末尾")
    return ["duration":range.duration.seconds,"start":range.start.seconds,"pcm_start":begin,"pcm_end":stop,
       "pcm_frames":count,"sample_rate":48000,"channels":channels,"peak":maxPeak,"clipped":clipping]
}

func inspect(_ url: URL, _ count: Int64, _ wantSound: Bool) async throws -> [String:Any] {
    let asset=AVURLAsset(url:url)
    let duration=try await asset.load(.duration)
    let videos=try await asset.loadTracks(withMediaType:.video)
    let audio=try await asset.loadTracks(withMediaType:.audio)
    try check(videos.count==1 && audio.count==(wantSound ? 1:0),"トラック数")
    try check(CMTimeCompare(duration,CMTime(value:count,timescale:30))==0,"ファイルの長さ")
    let track=videos[0]
    let fps=try await track.load(.nominalFrameRate)
    try check(fps==30,"フレームレート")
    let reader=try AVAssetReader(asset:asset)
    let format=kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange
    let output=AVAssetReaderTrackOutput(track:track,outputSettings:[kCVPixelBufferPixelFormatTypeKey as String:format])
    output.alwaysCopiesSampleData=false
    try check(reader.canAdd(output),"出力経路")
    reader.add(output)
    try check(reader.startReading(),reader.error?.localizedDescription ?? "映像読取")
    var hashes=[SHA256.Digest]()
    var last=CMTime.zero
    while let sample=output.copyNextSampleBuffer() {
        let pts=CMSampleBufferGetPresentationTimeStamp(sample)
        try check(CMTimeCompare(pts,CMTime(value:Int64(hashes.count),timescale:30))==0,"表示時刻 k=\(hashes.count)")
        guard let pixel=CMSampleBufferGetImageBuffer(sample) else { throw ReviewError.failed("未復号") }
        try check(CVPixelBufferGetWidth(pixel)==1280 && CVPixelBufferGetHeight(pixel)==720,"解像度")
        try check(CVPixelBufferGetPixelFormatType(pixel)==format && CVPixelBufferGetPlaneCount(pixel)==2,"420v")
        try check(CVPixelBufferLockBaseAddress(pixel,.readOnly)==kCVReturnSuccess,"画素取得")
        defer { CVPixelBufferUnlockBaseAddress(pixel,.readOnly) }
        var hash=SHA256()
        for i in 0...1 {
            guard let address=CVPixelBufferGetBaseAddressOfPlane(pixel,i) else { throw ReviewError.failed("空の画素") }
            let stride=CVPixelBufferGetBytesPerRowOfPlane(pixel,i)
            let height=CVPixelBufferGetHeightOfPlane(pixel,i)
            if stride==1280 {
                hash.update(bufferPointer:UnsafeRawBufferPointer(start:address,count:1280*height))
            } else {
                for j in 0..<height {
                    hash.update(bufferPointer:UnsafeRawBufferPointer(start:address.advanced(by:stride*j),count:1280))
                }
            }
        }
        hashes.append(hash.finalize())
        last=pts
    }
    try check(reader.status == .completed,reader.error?.localizedDescription ?? "全編読取")
    try check(Int64(hashes.count)==count && Set(hashes).count==hashes.count,"枚数と固有数")
    var summary:[String:Any]=["name":url.lastPathComponent,"os":ProcessInfo.processInfo.operatingSystemVersionString,
           "count":count,"unique":Set(hashes).count,"fps":fps,"last_pts":last.seconds,
           "duration_s":duration.seconds,"pixel_format":"420v","size":[1280,720],"raster_digest":digest(hashes)]
    if let sound=audio.first { summary["audio"]=try await decodeAudio(asset,sound,count) }
    return summary
}

let args=CommandLine.arguments
guard let n=Int64(args[1]),(3...4).contains(args.count) else {throw ReviewError.failed("枚数・本編・任意のSE版")}
var info=[[String:Any]]()
for i in 2..<args.count {
    info.append(try await inspect(URL(fileURLWithPath:args[i]),n,i==3))
}
try check(Set(info.compactMap{$0["raster_digest"] as? String}).count==1,"音声の有無で映像が変化")
print(String(decoding:try JSONSerialization.data(withJSONObject:info,options:[.prettyPrinted,.sortedKeys]),as:UTF8.self))
