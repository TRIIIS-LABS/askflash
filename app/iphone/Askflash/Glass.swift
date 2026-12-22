import SwiftUI
import CoreMotion

// The moving picture is its own object. If the player published it, every frame
// would redraw the whole page and rebuild an open menu under the finger.
@MainActor final class Picture:ObservableObject {@Published var frame:UIImage?}

@MainActor final class Player:ObservableObject {
    let picture=Picture()
    @Published private(set) var error=""
    @Published private(set) var tilts=false
    @Published private(set) var shakes=false
    @Published var lean=CGSize.zero
    let hasMotion:Bool
    private let motion=CMMotionManager()
    private var machine:Machine?
    private var key=""
    private var start=0.0
    private var touchBegan:(at:Double,point:CGPoint)?
    private var moved=false
    private var jolts:[Double]=[]
    private var rgb=[UInt32](repeating:0,count:466*466)
    init() {
        hasMotion=motion.isDeviceMotionAvailable
        if hasMotion {motion.deviceMotionUpdateInterval=1/50;motion.startDeviceMotionUpdates()}
    }
    private var now:Double {ProcessInfo.processInfo.systemUptime}
    // Saved values live with the device idea, as they do on the real display.
    func load(_ data:Data,project:String) {
        key="values-"+project;error="";lean = .zero;touchBegan=nil
        do {
            machine=try Machine(data,values:UserDefaults.standard.data(forKey:key))
            start=now;render()
            tilts=machine?.usesTilt ?? false;shakes=machine?.usesShake ?? false
        } catch {machine=nil;self.error=error.localizedDescription}
    }
    func clear() {machine=nil;picture.frame=nil;error="";tilts=false;shakes=false}
    func shake() {machine?.shake()}
    private func sense() {
        guard let machine else {return}
        if hasMotion,let m=motion.deviceMotion {
            machine.tilt(m.gravity.x,-m.gravity.y,-m.gravity.z)
            let a=m.userAcceleration
            if sqrt(a.x*a.x+a.y*a.y+a.z*a.z)>1.2 {
                jolts=jolts.filter{now-$0<0.7}
                if jolts.last.map({now-$0>0.08}) ?? true {jolts.append(now)}
                if jolts.count>=3 {jolts=[];machine.shake()}
            }
        } else {
            let x=lean.width,y=lean.height
            machine.tilt(x,y,sqrt(max(0,1-x*x-y*y)))
        }
    }
    func render() {
        guard let machine,error.isEmpty else {return}
        do {
            sense()
            try machine.frame(now-start)
            if let values=machine.newValues() {UserDefaults.standard.set(values,forKey:key)}
            if machine.usesTilt != tilts {tilts=machine.usesTilt}
            for (i,p) in machine.pixels.enumerated() {
                let p=UInt32(p)
                rgb[i]=0xFF000000 | ((p&31)*255/31)<<16 | ((p>>5&63)*255/63)<<8 | (p>>11)*255/31
            }
            let data=rgb.withUnsafeBytes{Data($0)}
            if let provider=CGDataProvider(data:data as CFData),
               let image=CGImage(width:466,height:466,bitsPerComponent:8,bitsPerPixel:32,bytesPerRow:1864,space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGBitmapInfo(rawValue:CGImageAlphaInfo.noneSkipLast.rawValue),provider:provider,decode:nil,shouldInterpolate:true,intent:.defaultIntent) {
                picture.frame=UIImage(cgImage:image)
            }
        } catch {self.error=error.localizedDescription}
    }
    private func pixel(_ p:CGPoint)->(Int,Int) {
        (max(0,min(465,Int(p.x*466/268))),max(0,min(465,Int(p.y*466/268))))
    }
    func touch(_ p:CGPoint) {
        let (x,y)=pixel(p)
        if let begun=touchBegan {
            if hypot(p.x-begun.point.x,p.y-begun.point.y)>9 {moved=true}
            machine?.drag(x,y)
        } else {touchBegan=(now,p);moved=false;machine?.press(x,y)}
    }
    func lift(_ p:CGPoint) {
        guard let begun=touchBegan else {return}
        let (x,y)=pixel(p)
        machine?.release(x,y,tapped:!moved && now-begun.at<0.65)
        touchBegan=nil
    }
}

private struct Pixels:View {
    @ObservedObject var picture:Picture
    var body:some View {if let frame=picture.frame {Image(uiImage:frame).resizable()}}
}

struct Glass:View {
    @ObservedObject var player:Player
    var body:some View {
        ZStack {
            Circle().fill(.black)
            Pixels(picture:player.picture)
        }
        .frame(width:268,height:268).clipShape(Circle()).contentShape(Circle())
        .highPriorityGesture(DragGesture(minimumDistance:0,coordinateSpace:.local).onChanged{player.touch($0.location)}.onEnded{player.lift($0.location)})
        .accessibilityElement(children:.ignore).accessibilityLabel("Device preview").accessibilityAddTraits(.isButton)
        .accessibilityAction {player.touch(CGPoint(x:134,y:134));player.lift(CGPoint(x:134,y:134))}
        .task {
            while !Task.isCancelled {
                player.render()
                try? await Task.sleep(for:.milliseconds(33))
            }
        }
    }
}

// Stands in for the motion sensor on a Mac.
struct MotionPad:View {
    @ObservedObject var player:Player
    var body:some View {
        HStack(spacing:12) {
            if player.tilts {
                ZStack {
                    Circle().fill(.white)
                    Circle().stroke(Color.black.opacity(0.12),lineWidth:1).padding(13)
                    Circle().fill(Brand.night).frame(width:16,height:16).offset(x:player.lean.width*19,y:player.lean.height*19)
                }.frame(width:56,height:56).contentShape(Circle())
                .highPriorityGesture(DragGesture(minimumDistance:0).onChanged { g in
                    let x=(g.location.x-28)/19,y=(g.location.y-28)/19,r=max(1,hypot(x,y))
                    player.lean=CGSize(width:x/r,height:y/r)
                }.onEnded { _ in withAnimation(.easeOut(duration:0.2)){player.lean = .zero} })
                .accessibilityLabel("Tilt")
                Text("Tilt").font(.subheadline.weight(.medium)).foregroundStyle(.secondary)
            }
            Spacer()
            if player.shakes {
                Button {player.shake()} label:{Label("Shake",systemImage:"iphone.radiowaves.left.and.right").font(.subheadline.weight(.semibold)).padding(.horizontal,16).frame(height:42).background(.white,in:Capsule())}
            }
        }
    }
}
