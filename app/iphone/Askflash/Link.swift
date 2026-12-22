import Foundation
import CryptoKit

struct Pair: Codable, Equatable {
    let host: String
    let key: String
    func checkedKey() throws -> SymmetricKey {
        let ip = host.split(separator:".").compactMap { UInt8($0) }
        guard ip.count == 4, ip.map({String($0)}).joined(separator:".") == host,
              ip[0] == 10 || (ip[0] == 192 && ip[1] == 168) || (ip[0] == 172 && (16...31).contains(ip[1])) else {
            throw Issue("Use the local Wi-Fi address shown on your display.")
        }
        let bytes = stride(from:0,to:key.utf8.count,by:2).compactMap { UInt8(key.dropFirst($0).prefix(2),radix:16) }
        guard key.count == 64, bytes.count == 32 else { throw Issue("Paste the 64-character pairing key from USB setup.") }
        return SymmetricKey(data: Data(bytes))
    }
}
final class NoRedirect: NSObject, URLSessionTaskDelegate {
    func urlSession(_ session: URLSession, task: URLSessionTask, willPerformHTTPRedirection response: HTTPURLResponse, newRequest request: URLRequest, completionHandler: @escaping (URLRequest?) -> Void) { completionHandler(nil) }
}
@MainActor final class Link {
    private static func session(_ seconds:Double)->URLSession {
        let config=URLSessionConfiguration.ephemeral
        config.timeoutIntervalForRequest=min(seconds,20)
        config.timeoutIntervalForResource=seconds
        config.waitsForConnectivity=false
        return URLSession(configuration:config,delegate:NoRedirect(),delegateQueue:nil)
    }
    private let quick=Link.session(8), slow=Link.session(120)
    private var last:Task<Void,Never>?
    // One request at a time, because every request spends a challenge.
    private func send(_ payload:Data,_ path:String,to pair:Pair) async throws -> String {
        let before=last
        let current=Task {
            await before?.value
            let key=try pair.checkedKey()
            let base=URL(string:"http://\(pair.host):8080/")!
            let (challenge,response)=try await quick.data(from:base.appendingPathComponent("challenge"))
            guard (response as? HTTPURLResponse)?.statusCode==200,challenge.count==16 else {throw Issue("Check the device address.")}
            var req=URLRequest(url:base.appendingPathComponent(path))
            req.httpMethod="POST"
            req.setValue("application/octet-stream",forHTTPHeaderField:"Content-Type")
            req.httpBody=try AES.GCM.seal(payload,using:key,authenticating:challenge).combined
            let (data,reply)=try await (path=="install" ? slow:quick).data(for:req)
            guard (reply as? HTTPURLResponse)?.statusCode==200 else {throw Issue("Check pairing and try again.")}
            return String(decoding:try AES.GCM.open(AES.GCM.SealedBox(combined:data),using:key,authenticating:challenge+Data([1])),as:UTF8.self)
        }
        last=Task {_=try? await current.value}
        return try await current.value
    }
    // "listen", "work Painting koi" and "idle" drive the display while the app is busy.
    func signal(_ command:String,to pair:Pair) async throws {
        guard try await send(Data(command.utf8),"app",to:pair)=="ok" else {throw Issue("The device did not understand the app. Update its firmware.")}
    }
    func hello(_ pair:Pair) async throws -> String {
        try await signal("time \(Int(Date().timeIntervalSince1970)) \(TimeZone.current.secondsFromGMT())",to:pair)
        return try await send(Data("info".utf8),"app",to:pair)
    }
    func install(_ program:Data,id:String,to pair:Pair) async throws {
        var header=Data(id.utf8.prefix(23))
        header.append(Data(count:24-header.count))
        withUnsafeBytes(of:Int32(TimeZone.current.secondsFromGMT()).littleEndian){header.append(contentsOf:$0)}
        withUnsafeBytes(of:UInt32(Date().timeIntervalSince1970).littleEndian){header.append(contentsOf:$0)}
        let answer=try await send(header+program,"install",to:pair)
        guard answer=="installed" else {throw Issue("The device refused it: "+answer)}
    }
}
