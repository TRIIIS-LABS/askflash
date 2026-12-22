import Foundation

struct Issue: LocalizedError {
    let message: String
    init(_ message: String) { self.message = message }
    var errorDescription: String? { message }
}

// One running program, on the same runtime as the display.
final class Machine {
    private let vm:OpaquePointer
    private let program:UnsafeMutableRawPointer
    private(set) var pixels=[UInt16](repeating:0,count:466*466)
    init(_ data:Data,values:Data?) throws {
        program=UnsafeMutableRawPointer.allocate(byteCount:max(1,data.count),alignment:16)
        data.copyBytes(to:program.assumingMemoryBound(to:UInt8.self),count:data.count)
        guard let vm=af_open(program,data.count,UInt32.random(in:1...UInt32.max)) else {
            program.deallocate();throw Issue("Not enough memory for this preview.")
        }
        self.vm=vm
        if let values {values.withUnsafeBytes{af_restore(vm,$0.bindMemory(to:UInt8.self).baseAddress,values.count)}}
        try check()
    }
    deinit {af_destroy(vm);program.deallocate()}
    private func check() throws {
        let text=String(cString:af_error(vm))
        if !text.isEmpty {throw Issue(text)}
    }
    func frame(_ time:Double) throws {
        af_clock(vm,Int64(Date().timeIntervalSince1970)+Int64(TimeZone.current.secondsFromGMT()))
        af_draw(vm,&pixels,time)
        try check()
    }
    func press(_ x:Int,_ y:Int) {af_press(vm,Int32(x),Int32(y))}
    func drag(_ x:Int,_ y:Int) {af_drag(vm,Int32(x),Int32(y))}
    func release(_ x:Int,_ y:Int,tapped:Bool) {af_release(vm,Int32(x),Int32(y),tapped ? 1:0)}
    func shake() {af_shake(vm)}
    func tilt(_ x:Double,_ y:Double,_ z:Double) {af_tilt(vm,Float(x),Float(y),Float(z))}
    var usesTilt:Bool {af_uses(vm)&1 != 0}
    var usesShake:Bool {af_uses(vm)&2 != 0}
    func newValues()->Data? {
        guard af_dirty(vm) != 0 else {return nil}
        var out=[UInt8](repeating:0,count:Int(AF_SAVE_MAX))
        let n=af_saved(vm,&out)
        return Data(out.prefix(n))
    }
}
