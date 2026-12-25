// 各列で時刻をそろえ、異なる単位の量を重ねない。
import AppKit
import Foundation

struct Sample: Decodable { let title:String, samples:[Double] }
struct Plot: Decodable {
    let title:String, units:String, lo:Double, hi:Double, events:[Double], lines:[Sample]
}
struct Row: Decodable { let name:String, note:String, plots:[Plot] }
struct Page: Decodable { let rows:[Row] }
let file=URL(fileURLWithPath:CommandLine.arguments[1])
let page=try JSONDecoder().decode(Page.self,from:Data(contentsOf:file))
let w=1860,h=1220
let canvas=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:w,pixelsHigh:h,bitsPerSample:8,
                          samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0)!
NSGraphicsContext.current=NSGraphicsContext(bitmapImageRep:canvas)!
func col(_ hex:Int)->NSColor {
    NSColor(srgbRed:Double((hex>>16)&255)/255,green:Double((hex>>8)&255)/255,blue:Double(hex&255)/255,alpha:1)
}
let textColor=0xF6F2EA, secondary=0xB2C4CE
let colors=[0xFFBB6B,0x60DED0,0xF793AC,0xBFA1FF]
func label(_ s:String,_ x:Double,_ y:Double,_ size:Double,_ c:Int,_ bold:Bool=false) {
    let style:[NSAttributedString.Key:Any]=[.font:NSFont.systemFont(ofSize:size,weight:bold ? .semibold:.regular),
                                           .foregroundColor:col(c)]
    (s as NSString).draw(at:.init(x:x,y:y),withAttributes:style)
}
func line(_ a:Double,_ b:Double,_ x:Double,_ y:Double,_ c:Int,_ width:Double=1) {
    let p=NSBezierPath()
    p.move(to:.init(x:a,y:b))
    p.line(to:.init(x:x,y:y))
    p.lineWidth=width
    col(c).setStroke()
    p.stroke()
}
col(0x10191F).setFill()
NSBezierPath(rect:NSRect(x:0,y:0,width:w,height:h)).fill()
label("DEAR MARS      /      SCENE 02",32,1162,19,0x7CDBD1,true)
label("追走のリズムと牽制",32,1110,34,textColor,true)
label("F0640 – F0718      /      30 fps      /      1コマにつき4標本",1320,1120,18,secondary)
line(32,1091,1828,1091,0x455965,1.5)
for (i,row) in page.rows.enumerated() {
    let top=1060.0-246.0*Double(i)
    label(row.name,32,top-96,24,textColor,true)
    label(row.note,32,top-128,17,secondary)
    for (j,plot) in row.plots.enumerated() {
        let x=214.0+555.0*Double(j), y=top-174.0
        let width=479.0, height=132.0
        func px(_ f:Double)->Double { x+width*(f-640)/78 }
        func py(_ q:Double)->Double { y+height*(q-plot.lo)/(plot.hi-plot.lo) }
        label(plot.title,x,top-16,19,textColor,true)
        for value in [plot.lo,0.0,plot.hi] {
            let mark=py(value)
            line(x,mark,x+width,mark,value==0 ? 0x657C89:0x37434C)
            label(String(Int(value))+plot.units,x-49,mark-9,14,secondary)
        }
        for f in [640,660,680,700,718] {
            let at=px(Double(f))
            label(String(f),at-12,y-28,15,secondary)
        }
        for f in plot.events {
            guard f>=640 && f<=718 else {continue}
            let at=px(f)
            line(at,y,at,y+height,0x3B515B,1.5)
            line(at,y,at,y+6,0xD0DADF,2.5)
        }
        var keyX=x+172.0
        for (k,item) in plot.lines.enumerated() {
            let c=colors[k]
            line(keyX,top-5,keyX+16,top-5,c,3)
            label(item.title,keyX+21,top-15,15,c)
            keyX+=Double(item.title.count)*15+40
            let p=NSBezierPath()
            p.lineWidth=2.6
            p.lineJoinStyle = .round
            for (n,value) in item.samples.enumerated() {
                let pt=NSPoint(x:px(640.0+Double(n)/4),y:py(value))
                if n==0 { p.move(to:pt) } else { p.line(to:pt) }
            }
            col(c).setStroke()
            p.stroke()
        }
    }
    line(32,top-222,1828,top-222,0x34424C)
}
label("縦線はマンモスの前脚、各走者の左右いずれかの着地。頭蓋は進行方向基準、鼻は各節の親に対する角度。捻りと上下動は各自の区間平均からの差。",32,50,17,secondary)
label("狩人の頭と腰は足元の地面を基準に測定。手と槍の実測値、各周期の振れ幅と着地時刻は acting.json と skin_motion.json に記録。",32,20,17,secondary)
NSGraphicsContext.current=nil
let url=file.deletingPathExtension().appendingPathExtension("png")
try canvas.representation(using:.png,properties:[:])!.write(to:url,options:.atomic)
