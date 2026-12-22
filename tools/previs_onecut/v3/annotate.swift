// 画像検査用の縮小と注記だけを行う。レンダーされた原画は変更しない。
import AppKit
import Foundation

typealias Row = [String:Any]
let manifest = URL(fileURLWithPath:CommandLine.arguments[1])
let config = try JSONSerialization.jsonObject(with: Data(contentsOf: manifest)) as! Row
let cells = config["cells"] as! [Row]
let cols = config["columns"] as! Int
let rows = (cells.count + cols - 1)/cols
let w = config["width"] as! Int
let h = w * 9 / 16
let footer = 45
let inset = 12
let header = 82
let width = cols*(w + inset)+inset
let height = rows*(h + footer + inset)+inset+header
let canvas = NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:width,pixelsHigh:height,bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0)!
let graphics = NSGraphicsContext(bitmapImageRep:canvas)!
NSGraphicsContext.current=graphics
graphics.imageInterpolation = .high
func color(_ value:Int) -> NSColor {
    return NSColor(srgbRed:Double((value>>16)&255)/255,green:Double((value>>8)&255)/255,blue:Double(value&255)/255,alpha:1)
}
func label(_ text:String,_ x:Int,_ y:Int,_ size:Int,_ shade:Int,_ weight:NSFont.Weight) {
    let style:[NSAttributedString.Key:Any]=[.font:NSFont.systemFont(ofSize:CGFloat(size),weight:weight),.foregroundColor:color(shade)]
    (text as NSString).draw(at:NSPoint(x:x,y:y),withAttributes:style)
}
color(0x10191f).setFill()
NSBezierPath(rect:NSRect(x:0,y:0,width:width,height:height)).fill()
label(config["title"] as! String,inset+6,height-42,24,0xf7f6f2,.semibold)
label(config["note"] as! String,inset+6,height-70,15,0x8bc6c2,.regular)
for (i,cell) in cells.enumerated() {
    let x=inset+(i%cols)*(w+inset)
    let y=height-header-(i/cols+1)*(h+footer+inset)+footer
    let file=manifest.deletingLastPathComponent().appendingPathComponent(cell["image"] as! String)
    guard let image=NSImage(contentsOf:file) else { fatalError(file.path) }
    let bounds=NSRect(x:x,y:y,width:w,height:h)
    if let crop=cell["crop"] as? [Double] {
        let r=NSRect(x:image.size.width*crop[0],y:image.size.height*crop[1],
                     width:image.size.width*crop[2],height:image.size.height*crop[3])
        image.draw(in:bounds,from:r,operation:.copy,fraction:1)
    } else {
        image.draw(in:bounds)
    }
    if let points=cell["lines"] as? [[Double]] {
        let line=NSBezierPath()
        for (j,p) in points.enumerated() {
            let point=NSPoint(x:Double(x)+Double(w)*p[0],y:Double(y)+Double(h)*p[1])
            if j==0 { line.move(to:point) } else { line.line(to:point) }
            color(0xffce72).setFill()
            NSBezierPath(ovalIn:NSRect(x:point.x-4,y:point.y-4,width:8,height:8)).fill()
        }
        color(0xffce72).setStroke()
        line.lineWidth=2
        line.stroke()
    }
    label(cell["heading"] as! String,x+2,y-23,15,0xf8f7f2,.medium)
    label(cell["value"] as! String,x+2,y-43,13,0xb5c5cd,.regular)
}
NSGraphicsContext.current=nil
let file=manifest.deletingLastPathComponent().appendingPathComponent(config["output"] as! String)
try canvas.representation(using:.png,properties:[:])!.write(to:file,options:.atomic)
