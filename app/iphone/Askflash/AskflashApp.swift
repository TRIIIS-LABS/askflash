import SwiftUI

@main struct AskflashApp:App {
    var body: some Scene { WindowGroup { Studio().preferredColorScheme(.light) } }
}

struct Studio:View {
    @StateObject private var mic=Dictation()
    @StateObject private var player=Player()
    @Environment(\.scenePhase) private var phase
    @State private var helper=Helper()
    @State private var pair=Pair.load()
    @State private var link=Link()
    @State private var connected=false
    @State private var settings=false
    @State private var library=false
    @State private var code:String?
    @State private var engines:[String]=[]
    @AppStorage("engine") private var engine="claude"
    @State private var projects:[Project]=[]
    @State private var current:Project?
    @State private var version=0
    @State private var idea=""
    @State private var note=""
    @State private var sending=false
    // From handing over an idea until the Mac has started on it.
    @State private var asking=false
    @State private var connecting=false
    @State private var hold:Task<Void,Never>?
    @GestureState private var held=false
    @State private var follower:Task<Void,Never>?
    // "project/version" that was last sent, or "project" when read back from the device.
    @State private var onDevice=""
    @FocusState private var typing:Bool

    private var listening:Bool {mic.state == .starting || mic.state == .listening}
    private var building:Bool {current?.building ?? false}
    // Everything between letting go and the finished device looks the same.
    private var working:Bool {building || asking || mic.state == .finishing}
    private var locked:Bool {working || sending || listening || connecting}
    private var words:String {idea.trimmingCharacters(in:.whitespacesAndNewlines)}
    private var sent:Bool {current.map{onDevice=="\($0.id)/\(version)"} ?? false}

    private func signal(_ command:String) {
        guard let pair else {return}
        Task {
            do {try await link.signal(command,to:pair);connected=true} catch {connected=false}
        }
    }
    // The Mac and the display are asked side by side, so one being away never holds up the other.
    private func refresh(resume:Bool=true) async {
        async let display:Void=reach()
        do {
            engines=try await helper.status().engines
            if !engines.contains(engine),let first=engines.first {engine=first}
            projects=try await helper.projects()
            if resume,current==nil,let active=projects.first(where:{$0.building}) {follow(active)}
        } catch {note=error.localizedDescription}
        await display
    }
    private func reach() async {
        guard let pair else {return}
        do {
            let id=try await link.hello(pair)
            connected=true
            if !onDevice.hasPrefix(id+"/") {onDevice=id}
        } catch {connected=false}
    }
    private func show(_ project:Project,_ n:Int) async {
        do {
            let data=try await helper.program(project.id,n)
            current=project;version=n
            player.load(data,project:project.id)
        } catch {note=error.localizedDescription}
    }
    private func open(_ project:Project) {
        leave();library=false;note="";idea=""
        if project.building {follow(project)}
        else {Task {await show(project,project.versions.count)}}
    }
    // A build keeps going on the Mac while another device is open here.
    private func leave() {
        follower?.cancel();follower=nil
        if building {signal("idle")}
    }
    private func fresh() {
        leave();typing=false;library=false;current=nil;version=0;idea="";note="";player.clear()
    }
    private func submit(spoken:Bool=false) {
        let request=words,base=version
        guard !request.isEmpty,!asking else {return}
        typing=false;note="";asking=true
        Task {
            defer {asking=false}
            do {
                let started=if let current {try await helper.change(current.id,request,engine:engine,base:base,spoken:spoken)}
                    else {try await helper.create(request,engine:engine,spoken:spoken)}
                idea=""
                follow(started)
            } catch {note=error.localizedDescription;signal("idle")}
        }
    }
    private func follow(_ started:Project) {
        follower?.cancel()
        current=started
        follower=Task {
            var told=Date.distantPast,misses=0
            while !Task.isCancelled {
                do {
                    let now=try await helper.project(started.id)
                    if Task.isCancelled {return}
                    misses=0;current=now
                    if !now.building {
                        signal("idle")
                        if now.versions.count>started.versions.count {await show(now,now.versions.count)}
                        else {
                            // Stopped or failed: put the words back so they can be corrected.
                            if now.versions.isEmpty {current=nil;player.clear()} else {await show(now,max(1,min(version,now.versions.count)))}
                            idea=started.idea;note=now.error
                        }
                        projects=(try? await helper.projects()) ?? projects
                        return
                    }
                    if Date().timeIntervalSince(told)>20 {told=Date();signal("work Working on it")}
                } catch {
                    if Task.isCancelled {return}
                    misses+=1
                    if misses>8 {current=nil;player.clear();note=error.localizedDescription;return}
                }
                try? await Task.sleep(for:.seconds(1))
            }
        }
    }
    private func send() {
        typing=false
        guard let pair,let current else {settings=true;return}
        let n=version
        sending=true;note=""
        Task {
            defer {sending=false}
            do {
                try await link.install(try await helper.program(current.id,n),id:current.id,to:pair)
                onDevice="\(current.id)/\(n)";connected=true
            } catch {note=error.localizedDescription}
        }
    }
    // Speaking is the whole request: letting go starts the build.
    private func listen() async {
        typing=false;note=""
        let helper=helper,id=current?.id
        await mic.begin(recognize:{try await helper.hear($0,about:id)},heard:{idea=$0;submit(spoken:true)},failure:{note=$0;signal("idle")})
    }
    private func speak() {
        if mic.state == .listening {mic.stop()} else {Task {await listen()}}
    }

    private func holdBegan() {
        guard hold==nil,!locked,!engines.isEmpty else {return}
        hold=Task {
            try? await Task.sleep(for:.milliseconds(250))
            if Task.isCancelled {return}
            await listen()
            // Let go while the microphone was still starting.
            if Task.isCancelled {mic.stop()}
        }
    }
    private func holdEnded() {
        hold?.cancel();hold=nil
        mic.stop()
    }

    private func pill(_ label:String,_ icon:String,_ run:@escaping()->Void)->some View {
        Button(action:run) {
            Label(label,systemImage:icon).font(.headline).frame(maxWidth:.infinity).padding(.vertical,17).background(Brand.yellow,in:Capsule())
        }.buttonStyle(.plain)
    }
    private var header:some View {
        HStack(spacing:7) {
            Mark(size:33)
            Text("Askflash").font(.system(size:26,weight:.bold)).tracking(-1.3)
            Spacer()
            Button {settings=true} label:{
                HStack(spacing:6){
                    Circle().fill(connected ? .green:.gray).frame(width:8,height:8)
                    Text(connected ? "Connected":(pair==nil ? "Pair":"Offline")).font(.system(size:13,weight:.semibold))
                }.padding(.horizontal,13).frame(height:38).background(.white,in:Capsule())
            }
            Button {library=true} label:{Image(systemName:"square.stack").font(.system(size:16,weight:.medium)).frame(width:38,height:38).background(.white,in:Circle())}
                .accessibilityLabel("My devices").disabled(sending)
        }.disabled(listening)
    }
    private var device:some View {
        RoundDevice {
            if listening {BrandActivity(listening:true,label:mic.state == .listening ? "Listening":"")}
            else if connecting {BrandActivity(working:true,label:"Connecting")}
            else if sending {BrandActivity(working:true,label:"Sending")}
            else if working {BrandActivity(working:true,label:"Working on it")}
            else if current != nil {Glass(player:player).overlay {Reveal().id("\(current?.id ?? "")-\(version)")}}
            else {BrandActivity(label:engines.isEmpty ? "":"Hold to ask")}
        }
        // Hold the glass and talk, as on the first demo.
        // Gesture state also resets when a permission question interrupts the hold.
        .gesture(DragGesture(minimumDistance:0).updating($held){_,held,_ in held=true},including:current==nil && !sending && !working ? .all:.subviews)
        .onChange(of:held) {_,on in if on {holdBegan()} else {holdEnded()}}
        .frame(maxWidth:.infinity)
    }
    private var progress:some View {
        VStack(spacing:16) {
            let request=building ? current?.idea ?? "":words
            if !request.isEmpty {
                Text("“\(request)”").font(.system(size:20,weight:.medium)).tracking(-0.3).multilineTextAlignment(.center).lineLimit(6)
            }
            if building {
                Button("Stop") {if let id=current?.id {Task {try? await helper.stop(id)}}}
                    .font(.subheadline.weight(.semibold)).padding(.horizontal,20).frame(height:40).background(.white,in:Capsule())
            }
        }.padding(.horizontal,12).frame(maxWidth:.infinity)
    }
    private var input:some View {
        let changing=current != nil
        return VStack(spacing:13) {
            HStack(alignment:.bottom,spacing:10) {
                TextField(changing ? "What should change?":"Describe any device…",text:$idea,axis:.vertical)
                    .focused($typing).lineLimit(1...6).disabled(locked).padding(.bottom,12).accessibilityLabel(changing ? "Change request":"Your idea")
                Button(action:speak){
                    Image(systemName:mic.state == .listening ? "stop.fill":"mic.fill").font(.system(size:18))
                        .frame(width:44,height:44).background(mic.state == .listening ? Brand.tangerine:Brand.night,in:Circle()).foregroundStyle(.white)
                }.disabled(sending || mic.state == .starting).accessibilityLabel(mic.state == .listening ? "Stop listening":"Speak")
            }.padding(.leading,19).padding(.trailing,8).padding(.vertical,8).background(.white,in:RoundedRectangle(cornerRadius:29))
            if !listening && !sending {
                if changing && words.isEmpty {
                    // Off once it is there: with the screen on the back facing you, fingers rest on this button.
                    pill(sent ? "On your device":"Send to device",sent ? "checkmark":"arrow.up.circle.fill",send).disabled(!player.error.isEmpty || sent)
                } else {
                    if !words.isEmpty {pill(changing ? "Change it":"Build it","sparkles",{submit()}).disabled(engines.isEmpty)}
                    if engines.count>1 {
                        Picker("Built by",selection:$engine) {
                            Text("Claude").tag("claude")
                            Text("Codex").tag("codex")
                        }.pickerStyle(.segmented)
                    }
                }
            }
        }.id("entry")
    }
    private func title(_ project:Project)->some View {
        HStack(alignment:.firstTextBaseline) {
            Text(project.name).font(.system(size:26,weight:.bold)).tracking(-0.9)
            Spacer()
            Menu {
                Picker("Version",selection:Binding(get:{version},set:{n in Task {await show(project,n)}})) {
                    ForEach(project.versions.reversed()) {Text("\($0.n). \($0.idea)").tag($0.n)}
                }
                Button("Start over",systemImage:"arrow.clockwise") {Task {await show(project,version)}}
                Button("See the code",systemImage:"chevron.left.forwardslash.chevron.right") {
                    Task {do {code=try await helper.source(project.id,version)} catch {note=error.localizedDescription}}
                }
                if sent {Button("Send again",systemImage:"arrow.up.circle",action:send)}
                Button("New device",systemImage:"plus",action:fresh)
            } label:{
                HStack(spacing:4) {Text("Version \(version)");Image(systemName:"chevron.down").font(.system(size:10,weight:.bold))}
                    .font(.subheadline.weight(.medium)).padding(.horizontal,13).frame(height:36).background(.white,in:Capsule())
            }
        }.disabled(locked)
    }
    private var screen:some View {
        VStack(spacing:18) {
            device
            if working {progress}
            else {
                if let current {
                    title(current)
                    if !player.error.isEmpty {Text(player.error).font(.footnote).foregroundStyle(.red).frame(maxWidth:.infinity,alignment:.leading)}
                    else if let about=current.versions.first(where:{$0.n==version})?.about,!about.isEmpty {
                        Text(about).font(.callout).foregroundStyle(.secondary).frame(maxWidth:.infinity,alignment:.leading)
                    }
                    if player.shakes || (player.tilts && !player.hasMotion) {MotionPad(player:player)}
                } else if !listening {
                    Text("What should it be?").font(.system(size:32,weight:.bold)).tracking(-1.2)
                }
                input
            }
        }
    }
    var body:some View {
        ScrollViewReader { reader in
            ScrollView {
                VStack(alignment:.leading,spacing:18) {
                    header.id("top")
                    if !note.isEmpty {Text(note).foregroundStyle(.red).font(.callout)}
                    screen
                }.padding(22)
            }.scrollDismissesKeyboard(.interactively).background(Brand.paper).tint(.black)
            .toolbar {
                ToolbarItemGroup(placement:.keyboard) {
                    Button("Done"){typing=false}
                    Spacer()
                    Button(current==nil ? "Build it":"Change it",action:{submit()}).disabled(locked || words.isEmpty || engines.isEmpty)
                }
            }
            .onChange(of:typing) { _,active in
                guard active else {return}
                Task {
                    try? await Task.sleep(for:.milliseconds(340))
                    withAnimation {reader.scrollTo("entry",anchor:.bottom)}
                }
            }
            .onChange(of:working) { _,start in if start {withAnimation {reader.scrollTo("top",anchor:.top)}} }
        }
        .sheet(isPresented:$library) {
            Shelf(helper:helper,projects:$projects,onDevice:$onDevice,open:open,fresh:fresh)
                .task {
                    await refresh(resume:false)
                    while !Task.isCancelled {
                        try? await Task.sleep(for:.seconds(3))
                        if let now=try? await helper.projects() {projects=now}
                    }
                }
        }
        .sheet(isPresented:Binding(get:{code != nil},set:{if !$0 {code=nil}})) {
            NavigationStack {
                ScrollView([.vertical,.horizontal]) {Text(code ?? "").font(.system(size:12,design:.monospaced)).textSelection(.enabled).padding()}
                    .navigationTitle("main.lua").navigationBarTitleDisplayMode(.inline).toolbar {Button("Done"){code=nil}}
            }
        }
        .sheet(isPresented:$settings) {
            SettingsView(pair:pair,link:link,helper:$helper) { new in pair=new;connected=true;note="";settings=false }
        }
        .onOpenURL { link in
            settings=false;library=false;note="";connecting=true
            Task {
                defer {connecting=false}
                do {
                    helper=try await Helper.connect(link)
                    pair=Pair.load();note=""
                    await refresh()
                } catch {note=error.localizedDescription}
            }
        }
        .onChange(of:mic.state) { _,now in
            if now == .listening {signal("listen")} else if now == .finishing {signal("work Working on it")}
        }
        // A locked phone would pause the app halfway through a build.
        .onChange(of:working) { _,busy in UIApplication.shared.isIdleTimerDisabled=busy }
        .onChange(of:phase) { _,p in
            if p == .background {mic.stop()}
            if p == .active {Task {await refresh()}}
        }
        .task {await refresh()}
    }
}
// Its own view, so that it redraws when the list arrives while it is already open.
struct Shelf:View {
    @Environment(\.dismiss) private var dismiss
    let helper:Helper
    @Binding var projects:[Project]
    @Binding var onDevice:String
    let open:(Project)->Void
    let fresh:()->Void
    var body:some View {
        NavigationStack {
            List {
                Button(action:fresh) {Label("New device",systemImage:"plus")}
                ForEach(projects) { item in
                    Button {open(item)} label:{
                        HStack(spacing:13) {
                            Thumb(helper:helper,project:item)
                            VStack(alignment:.leading,spacing:4) {
                                HStack {
                                    Text(item.name).font(.headline)
                                    Spacer()
                                    if item.building {Text("Working on it").font(.caption.weight(.semibold)).foregroundStyle(.secondary)}
                                    else if onDevice==item.id || onDevice.hasPrefix(item.id+"/") {Text("On your device").font(.caption.weight(.semibold)).foregroundStyle(.secondary)}
                                }
                                Text(item.versions.first?.idea ?? item.idea).font(.subheadline).foregroundStyle(.secondary).lineLimit(2)
                            }
                        }
                    }
                }
            }.navigationTitle("My devices").toolbar {Button("Done"){dismiss()}}
        }
    }
}
// The newest version of a device, or the star while the first one is being built.
struct Thumb:View {
    let helper:Helper
    let project:Project
    @State private var picture:UIImage?
    var body:some View {
        ZStack {
            Circle().fill(Brand.night)
            if let picture {Image(uiImage:picture).resizable()} else {Mark(size:28)}
        }.frame(width:52,height:52).clipShape(Circle())
        .task(id:project.versions.count) {
            guard let n=project.versions.last?.n else {return}
            picture=(try? await helper.icon(project.id,n)).flatMap{UIImage(data:$0)}
        }
    }
}
struct SettingsView:View {
    @Environment(\.dismiss) private var dismiss
    var pair:Pair?
    let link:Link
    @Binding var helper:Helper
    let paired:(Pair)->Void
    @State private var address=""
    @State private var errorText=""
    @State private var testing=false
    var body:some View {
        NavigationStack {
            Form {
                Section("Mac") {
                    if helper.overWiFi {
                        Button("Disconnect",role:.destructive) {Helper.forget();helper=Helper()}
                    } else {Text("Scan the code from Connect iPhone")}
                }
                if let pair {
                    Section("Round screen") {
                        TextField("Address",text:$address).keyboardType(.decimalPad)
                        Button(testing ? "Checking…":"Save") {
                            testing=true;errorText=""
                            Task {
                                defer {testing=false}
                                do {
                                    let candidate=Pair(host:address.trimmingCharacters(in:.whitespacesAndNewlines),key:pair.key)
                                    _=try await link.hello(candidate)
                                    try candidate.save()
                                    paired(candidate)
                                } catch {errorText=error.localizedDescription}
                            }
                        }.disabled(testing)
                        if !errorText.isEmpty {Text(errorText).foregroundStyle(.red)}
                    }
                }
            }.navigationTitle("Connections").toolbar {Button("Close"){dismiss()}}
                .onAppear {address=pair?.host ?? ""}
        }
    }
}
