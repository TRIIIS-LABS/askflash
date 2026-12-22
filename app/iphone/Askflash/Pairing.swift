import Foundation
import Security

// What this phone was given when it was connected: the display's key and the Mac's key.
enum Vault {
    private static func query(_ name:String)->[String:Any] {
        [kSecClass as String:kSecClassGenericPassword,kSecAttrService as String:"Askflash.local",kSecAttrAccount as String:name]
    }
    static func read<T:Decodable>(_ name:String,_ type:T.Type)->T? {
        var ask=query(name)
        ask[kSecReturnData as String]=true
        var item:CFTypeRef?
        guard SecItemCopyMatching(ask as CFDictionary,&item)==errSecSuccess,let data=item as? Data else {return nil}
        return try? JSONDecoder().decode(type,from:data)
    }
    static func save<T:Encodable>(_ name:String,_ value:T) throws {
        let attrs=[kSecValueData as String:try JSONEncoder().encode(value) as Any,kSecAttrAccessible as String:kSecAttrAccessibleWhenUnlockedThisDeviceOnly as Any]
        var status=SecItemUpdate(query(name) as CFDictionary,attrs as CFDictionary)
        if status==errSecItemNotFound {status=SecItemAdd(query(name).merging(attrs){_,b in b} as CFDictionary,nil)}
        guard status==errSecSuccess else {throw Issue("Couldn't save pairing in Keychain.")}
    }
    static func forget(_ name:String) {SecItemDelete(query(name) as CFDictionary)}
    // A simulator build carries this Mac's own keys, so it works without connecting.
    static func bundled<T:Decodable>(_ file:String,_ type:T.Type)->T? {
        #if targetEnvironment(simulator) && DEBUG
        return Bundle.main.url(forResource:file,withExtension:"json").flatMap{try? Data(contentsOf:$0)}.flatMap{try? JSONDecoder().decode(type,from:$0)}
        #else
        return nil
        #endif
    }
}
extension Pair {
    static func load()->Pair? {Vault.read("display",Pair.self) ?? Vault.bundled("SimulatorPair",Pair.self)}
    func save() throws {try Vault.save("display",self)}
}
