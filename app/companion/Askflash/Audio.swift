import SwiftUI
import AVFoundation

// Holding records, and letting go hands the recording over exactly once.
enum Ear {case idle,starting,listening,finishing}

// The phone only records. The Mac turns the recording into words.
@MainActor final class Dictation:ObservableObject {
    @Published private(set) var state=Ear.idle
    private var recorder:AVAudioRecorder?
    private var timer:Task<Void,Never>?
    private var finish:(()->Void)?

    func begin(recognize:@escaping(Data) async throws->String,heard:@escaping(String)->Void,failure:@escaping(String)->Void) async {
        guard state == .idle else {return}
        state = .starting
        defer {if state == .starting {state = .idle}}
        guard await AVAudioApplication.requestRecordPermission() else {
            failure("Allow microphone access in Settings or type an idea.");return
        }
        let path=FileManager.default.temporaryDirectory.appendingPathComponent("request-\(UUID()).wav")
        do {
            let session=AVAudioSession.sharedInstance()
            try session.setCategory(.record,mode:.default)
            try session.setActive(true)
            let settings:[String:Any]=[AVFormatIDKey:kAudioFormatLinearPCM,AVSampleRateKey:16000.0,AVNumberOfChannelsKey:1,AVLinearPCMBitDepthKey:16,AVLinearPCMIsFloatKey:false]
            let capture=try AVAudioRecorder(url:path,settings:settings)
            guard capture.record() else {throw Issue("The microphone is busy. Try again.")}
            recorder=capture
        } catch {
            quiet()
            try? FileManager.default.removeItem(at:path)
            failure(error.localizedDescription);return
        }
        finish={ [weak self] in
            Task {
                defer {
                    try? FileManager.default.removeItem(at:path)
                    self?.state = .idle
                }
                do {heard(try await recognize(try Data(contentsOf:Self.rehearsal ?? path)))}
                catch {failure(error.localizedDescription)}
            }
        }
        state = .listening
        timer=Task {
            try? await Task.sleep(for:.seconds(25))
            if !Task.isCancelled {stop()}
        }
    }
    func stop() {
        guard state == .listening else {return}
        quiet()
        state = .finishing
        finish?();finish=nil
    }
    private func quiet() {
        timer?.cancel();timer=nil
        recorder?.stop();recorder=nil
        try? AVAudioSession.sharedInstance().setActive(false,options:.notifyOthersOnDeactivation)
    }
    // A recorded sentence stands in for the microphone in simulator tests.
    private static var rehearsal:URL? {
        #if targetEnvironment(simulator) && DEBUG
        return Bundle.main.url(forResource:"Request",withExtension:"wav")
        #else
        return nil
        #endif
    }
}
