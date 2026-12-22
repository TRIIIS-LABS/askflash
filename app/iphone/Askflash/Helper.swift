import Foundation
import CryptoKit

struct Version:Codable,Equatable,Identifiable {
    let n:Int
    let idea:String
    let engine:String
    let about:String
    var id:Int {n}
}
struct Project:Codable,Equatable,Identifiable {
    let id:String
    let name:String
    let status:String
    let error:String
    let idea:String
    let versions:[Version]
    var building:Bool {status=="building"}
}

struct Away:LocalizedError {var errorDescription:String? {"Can't reach your Mac. Open Askflash there and use the same Wi-Fi."}}

// Trusts exactly one certificate: the one whose fingerprint was in the code on the Mac's screen.
private final class Pinned:NSObject,URLSessionTaskDelegate {
    let seal:Data
    init(_ seal:Data) {self.seal=seal}
    func urlSession(_ session:URLSession,didReceive challenge:URLAuthenticationChallenge,completionHandler:@escaping(URLSession.AuthChallengeDisposition,URLCredential?)->Void) {
        guard challenge.protectionSpace.authenticationMethod==NSURLAuthenticationMethodServerTrust,let trust=challenge.protectionSpace.serverTrust,
              let leaf=(SecTrustCopyCertificateChain(trust) as? [SecCertificate])?.first,
              Data(SHA256.hash(data:SecCertificateCopyData(leaf) as Data))==seal else {return completionHandler(.cancelAuthenticationChallenge,nil)}
        completionHandler(.useCredential,URLCredential(trust:trust))
    }
    func urlSession(_ session:URLSession,task:URLSessionTask,willPerformHTTPRedirection response:HTTPURLResponse,newRequest request:URLRequest,completionHandler:@escaping(URLRequest?)->Void) {completionHandler(nil)}
}

// Talks to the Askflash helper on the Mac, which runs the person's own
// Claude Code or Codex. No AI account details pass through this app.
struct Helper {
    struct Status:Codable {let engines:[String];let building:[String]}
    // Without a host and a seal, it is the simulator talking to the Mac it runs on.
    private struct Access:Codable {var host:String?;let port:Int;var token:String;var seal:Data?}
    private struct Refusal:Codable {let error:String}
    private struct Welcome:Codable {let token:String;let display:Pair?}
    private let access:Access?
    private let session:URLSession
    var overWiFi:Bool {access?.host != nil}
    private init(_ access:Access?) {
        self.access=access
        session=access?.seal.map{URLSession(configuration:.ephemeral,delegate:Pinned($0),delegateQueue:nil)} ?? .shared
    }
    init() {self.init(Vault.read("mac",Access.self) ?? Vault.bundled("SimulatorStudio",Access.self))}
    // Opened from the code on the Mac's screen, which works once.
    static func connect(_ link:URL) async throws -> Helper {
        let parts=Dictionary((URLComponents(url:link,resolvingAgainstBaseURL:false)?.queryItems ?? []).map{($0.name,$0.value ?? "")},uniquingKeysWith:{a,_ in a})
        let seal=(parts["f"] ?? "").replacingOccurrences(of:"-",with:"+").replacingOccurrences(of:"_",with:"/")+"="
        guard link.host()=="connect",let host=parts["h"],host.hasSuffix(".local"),let port=parts["p"].flatMap({Int($0)}),let code=parts["c"],
              let print=Data(base64Encoded:seal),print.count==32 else {throw Issue("That code isn't from Askflash. Open Connect iPhone on your Mac.")}
        var access=Access(host:host,port:port,token:"",seal:print)
        // The first request on a new phone fails while iOS is still asking about the local network.
        var welcome:Welcome?
        let knock=Helper(access),end=Date.now.addingTimeInterval(45)
        while welcome==nil {
            do {welcome=try await knock.read("connect",["code":code])}
            catch let error as Away {
                if Date.now>end {throw error}
                try await Task.sleep(for:.seconds(1))
            }
        }
        guard let welcome else {throw Away()}
        access.token=welcome.token
        try Vault.save("mac",access)
        if let display=welcome.display {try display.save()}
        return Helper(access)
    }
    static func forget() {Vault.forget("mac")}
    private func call(_ path:String,_ body:[String:Any]?=nil,sound:Data?=nil) async throws -> Data {
        guard let access else {throw Issue("Open Connect iPhone on your Mac, then scan the code with your Camera.")}
        guard let url=URL(string:access.host.map{"https://\($0):\(access.port)/"} ?? "http://127.0.0.1:\(access.port)/")?.appending(path:path) else {throw Issue("Connect this phone to your Mac again.")}
        var req=URLRequest(url:url)
        req.timeoutInterval=12
        req.setValue("Bearer "+access.token,forHTTPHeaderField:"Authorization")
        if let body {req.httpMethod="POST";req.httpBody=try JSONSerialization.data(withJSONObject:body)}
        if let sound {req.httpMethod="POST";req.httpBody=sound;req.timeoutInterval=60;req.setValue("audio/wav",forHTTPHeaderField:"Content-Type")}
        do {
            let (data,response)=try await session.data(for:req)
            guard (response as? HTTPURLResponse)?.statusCode==200 else {
                throw Issue((try? JSONDecoder().decode(Refusal.self,from:data).error) ?? "The helper on your Mac had a problem.")
            }
            return data
        } catch let error as URLError where !Task.isCancelled {
            // The pinned certificate check ends a request this way.
            if error.code == .cancelled {throw Issue("That isn't the Mac this phone was connected to. Open Connect iPhone on your Mac again.")}
            throw Away()
        }
    }
    private func read<T:Decodable>(_ path:String,_ body:[String:Any]?=nil) async throws -> T {
        try JSONDecoder().decode(T.self,from:await call(path,body))
    }
    func status() async throws -> Status {try await read("status")}
    func projects() async throws -> [Project] {try await read("projects")}
    func project(_ id:String) async throws -> Project {try await read("projects/"+id)}
    func create(_ idea:String,engine:String,spoken:Bool) async throws -> Project {try await read("projects",["idea":idea,"engine":engine,"spoken":spoken])}
    func change(_ id:String,_ idea:String,engine:String,base:Int,spoken:Bool) async throws -> Project {
        try await read("projects/\(id)/change",["idea":idea,"engine":engine,"base":base,"spoken":spoken])
    }
    func hear(_ sound:Data,about id:String?) async throws -> String {
        struct Words:Codable {let text:String}
        return try JSONDecoder().decode(Words.self,from:await call(id.map{"projects/\($0)/listen"} ?? "listen",sound:sound)).text
    }
    func stop(_ id:String) async throws {_=try await call("projects/\(id)/stop",[:])}
    func program(_ id:String,_ n:Int) async throws -> Data {try await call("projects/\(id)/\(n)")}
    func icon(_ id:String,_ n:Int) async throws -> Data {try await call("projects/\(id)/\(n)/icon")}
    func source(_ id:String,_ n:Int) async throws -> String {String(decoding:try await call("projects/\(id)/\(n)/source"),as:UTF8.self)}
}
