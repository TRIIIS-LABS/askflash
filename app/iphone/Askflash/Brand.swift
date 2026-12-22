import SwiftUI

enum Brand {
    static let yellow=Color(red:1,green:214/255,blue:10/255)
    static let night=Color(white:11/255)
    static let paper=Color(white:245/255)
    static let orange=Color(red:1,green:138/255,blue:31/255)
    static let tangerine=Color(red:1,green:106/255,blue:0)
    static let front=Bundle.main.url(forResource:"front",withExtension:"webp").flatMap{try? Data(contentsOf:$0)}.flatMap{UIImage(data:$0)}
}

// The Askflash star: straight edges with a rounded stroke. runtime/draw.h draws the same one.
struct Bam:Shape {
    func path(in r:CGRect)->Path {
        let coords:[CGFloat]=[57.4,4,60.7,27.6,75.6,26.5,71.8,40.3,91,49.5,69.3,56.6,72.5,70.1,60.2,71,54.3,92.6,43,71.5,28.9,78.5,28.3,63.4,9,60.7,25,47.2,16.5,35.3,28.7,30.6,28.3,10.9,44.7,24.2]
        var p=Path()
        for i in stride(from:0,to:coords.count,by:2){
            let pt=CGPoint(x:r.minX+coords[i]*r.width/96,y:r.minY+coords[i+1]*r.height/96)
            if i==0 {p.move(to:pt)} else {p.addLine(to:pt)}
        }
        p.closeSubpath()
        return p
    }
}
struct Mark:View {
    var size:CGFloat
    var color=Brand.yellow
    var body:some View {
        Bam().fill(color).overlay(Bam().stroke(color,style:StrokeStyle(lineWidth:size/16,lineJoin:.round))).frame(width:size,height:size)
    }
}

struct BrandActivity:View {
    var listening=false
    var working=false
    var label=""
    @Environment(\.accessibilityReduceMotion) var still
    var body:some View {
        TimelineView(.animation(minimumInterval:1/30,paused:still || (!listening && !working))) { clock in
            let t=still ? 0 : clock.date.timeIntervalSinceReferenceDate.truncatingRemainder(dividingBy:120)
            ZStack {
                Brand.night
                if listening {
                    let travel=t*1.82+0.4
                    ForEach(0..<6,id:\.self) { i in
                        let step=5-i
                        let k=Double(step)+travel-floor(travel)
                        Mark(size:268*(k*0.42+0.30),color:(step-Int(travel)).isMultiple(of:2) ? Brand.orange:Brand.tangerine).offset(y:-19)
                    }
                    Mark(size:150+13*sin(t*13)*sin(t*4.3)).offset(y:-19)
                } else if working {
                    Circle().trim(from:0,to:0.23).stroke(Brand.yellow,style:StrokeStyle(lineWidth:5,lineCap:.round)).padding(14).rotationEffect(.radians(t*3))
                    Mark(size:135+7*sin(6*t)).rotationEffect(.degrees(sin(t*4)*6)).offset(y:-22)
                } else {
                    if label.isEmpty {Mark(size:184)} else {Mark(size:146).offset(y:-24)}
                }
                if !label.isEmpty {
                    Text(label).font(.system(size:20,weight:.semibold)).foregroundStyle(listening ? .black:.white)
                        .lineLimit(1).minimumScaleFactor(0.6).frame(width:180).offset(y:78)
                }
            }.frame(width:268,height:268).clipShape(Circle())
        }
    }
}

struct RoundDevice<Glass:View>:View {
    @ViewBuilder var glass:()->Glass
    var body:some View {
        ZStack {
            Circle().fill(.white).padding(10)
                .shadow(color:Color.black.opacity(0.18),radius:14,y:12)
                .shadow(color:Color.black.opacity(0.1),radius:4,y:3)
            if let img=Brand.front { Image(uiImage:img).resizable().accessibilityHidden(true) }
            glass().frame(width:268,height:268).clipShape(Circle())
        }.frame(width:322,height:322)
    }
}

struct Reveal:View {
    @Environment(\.accessibilityReduceMotion) var still
    @State private var scale=0.2
    @State private var opacity=1.0
    var body:some View {
        Mark(size:268).rotationEffect(.degrees(scale<1 ? -20:0)).scaleEffect(scale).opacity(still ? 0:opacity)
            .allowsHitTesting(false)
            .task {
                withAnimation(.linear(duration:0.22)) {scale=2.5}
                try? await Task.sleep(for:.milliseconds(220))
                withAnimation(.easeOut(duration:0.44)){opacity=0}
            }
    }
}

