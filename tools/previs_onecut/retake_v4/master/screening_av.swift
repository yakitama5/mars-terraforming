// macOS 純正の読み取り経路で表示時刻と全コマの実画素を確認する。
import Foundation
import AVFoundation
import CoreVideo
import CryptoKit

enum Check: Error { case failed(String) }
func check(_ ok: Bool, _ message: String) throws {
    if !ok { throw Check.failed(message) }
}

func inspect(_ url: URL) async throws {
    let video = AVURLAsset(url: url)
    let duration = try await video.load(.duration)
    let tracks = try await video.loadTracks(withMediaType: .video)
    try check(tracks.count == 1, "映像トラック数")
    try check(CMTimeCompare(duration,CMTime(value:3235,timescale:30)) == 0, "ファイル尺")
    let track = tracks[0]
    let fps = try await track.load(.nominalFrameRate)
    try check(fps == 30,"フレームレート")
    let reader = try AVAssetReader(asset: video)
    let format = kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange
    let settings: [String:Any] = [kCVPixelBufferPixelFormatTypeKey as String:format]
    let output = AVAssetReaderTrackOutput(track:track,outputSettings:settings)
    output.alwaysCopiesSampleData = false
    try check(reader.canAdd(output),"出力経路")
    reader.add(output)
    let start = ProcessInfo.processInfo.systemUptime
    try check(reader.startReading(),reader.error?.localizedDescription ?? "読込開始")
    var count: Int64 = 0
    var hashes = Set<SHA256.Digest>()
    var last = CMTime.zero
    while let sample = output.copyNextSampleBuffer() {
        let pts = CMSampleBufferGetPresentationTimeStamp(sample)
        try check(CMTimeCompare(pts,CMTime(value:count,timescale:30)) == 0,"時刻 k=\(count)")
        guard let pixel = CMSampleBufferGetImageBuffer(sample) else { throw Check.failed("未復号") }
        try check(CVPixelBufferGetWidth(pixel)==1280 && CVPixelBufferGetHeight(pixel)==720,"解像度")
        try check(CVPixelBufferGetPixelFormatType(pixel)==format && CVPixelBufferGetPlaneCount(pixel)==2,"420v")
        try check(CVPixelBufferLockBaseAddress(pixel,.readOnly)==kCVReturnSuccess,"画素取得")
        defer { CVPixelBufferUnlockBaseAddress(pixel,.readOnly) }
        var hash = SHA256()
        for i in 0...1 {
            guard let address = CVPixelBufferGetBaseAddressOfPlane(pixel,i) else { throw Check.failed("空の画素") }
            let stride = CVPixelBufferGetBytesPerRowOfPlane(pixel,i)
            let height = CVPixelBufferGetHeightOfPlane(pixel,i)
            if stride == 1280 {
                hash.update(bufferPointer:UnsafeRawBufferPointer(start:address,count:1280*height))
            } else {
                for j in 0..<height {
                    hash.update(bufferPointer:UnsafeRawBufferPointer(start:address.advanced(by:stride*j),count:1280))
                }
            }
        }
        hashes.insert(hash.finalize())
        last=pts
        count+=1
    }
    let seconds = ProcessInfo.processInfo.systemUptime-start
    try check(reader.status == .completed,reader.error?.localizedDescription ?? "全編読込")
    try check(count==3235 && hashes.count==3235,"枚数と固有数")
    let result:[String:Any] = ["os":ProcessInfo.processInfo.operatingSystemVersionString,
        "count":count,"unique":hashes.count,"fps":fps,"last_pts":last.seconds,
        "duration_s":duration.seconds,"elapsed_s":seconds,"pixel_format":"420v","size":[1280,720]]
    print(String(decoding:try JSONSerialization.data(withJSONObject:result,options:[.prettyPrinted,.sortedKeys]),as:UTF8.self))
}
try await inspect(URL(fileURLWithPath:CommandLine.arguments[1]))
