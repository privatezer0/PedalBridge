import SwiftUI
import AppKit
import CoreImage.CIFilterBuiltins

@MainActor final class BridgeModel:ObservableObject {
 @Published var address=UserDefaults.standard.string(forKey:"StadiumHost") ?? ""
 @Published var route=UserDefaults.standard.string(forKey:"StadiumRoute") ?? "automatic"
 @Published var devices:[[String:Any]]=[]
 @Published var searching=false
 @Published var running=false
 @Published var connected=false
 @Published var qcConnected=false
 @Published var qcStatus="Waiting for Quad Cortex USB"
 @Published var qcEditor=false
 @Published var matrix=false
 @Published var editor=false
 @Published var status="Choose your Stadium, then start PedalBridge."
 @Published var upstream="—"
 @Published var link=""
 private let bluetooth=MacBluetoothController()
 @Published var bluetoothStatus="Bluetooth starting"
 private var process:Process?
 private var didStartOnLaunch=false
 func startOnLaunch(){guard !CommandLine.arguments.contains("--setup-preview"),!didStartOnLaunch else{return};didStartOnLaunch=true;start()}
 let state=FileManager.default.urls(for:.applicationSupportDirectory,in:.userDomainMask)[0].appendingPathComponent("PedalBridge")
 var server:URL {Bundle.main.resourceURL!.appendingPathComponent("Server/pedalbridge-server")}
 func search(connectIfUnique:Bool=false){guard !searching else{return};searching=true;Task{do{let executable=server;let result=try await Task.detached{let p=Process();p.executableURL=executable;p.arguments=["--discover"];let pipe=Pipe();p.standardOutput=pipe;p.standardError=FileHandle.nullDevice;try p.run();let data=pipe.fileHandleForReading.readDataToEndOfFile();p.waitUntilExit();return data}.value;devices=(try JSONSerialization.jsonObject(with:result)) as? [[String:Any]] ?? [];status=devices.isEmpty ? "No Stadium found. Enable Remote Access or enter its address.":"Choose a Stadium below.";if connectIfUnique && devices.count==1,let host=devices[0]["host"] as? String {address=host;route=(devices[0]["route"] as? String)=="USB" ? "usb":"automatic";start()}}catch{status="Could not search. You can enter Stadium’s hostname or address."};searching=false}}
 func start(){guard !running else{return};UserDefaults.standard.set(address,forKey:"StadiumHost");UserDefaults.standard.set(route,forKey:"StadiumRoute");let p=Process();p.executableURL=server;p.arguments=["--state",state.path,"--local-pairing","--route",route,"--midi-helper",Bundle.main.resourceURL!.appendingPathComponent("pedalbridge-midi").path,"--qc-midi-helper",Bundle.main.resourceURL!.appendingPathComponent("pedalbridge-qc-midi").path];if !address.trimmingCharacters(in:.whitespacesAndNewlines).isEmpty {p.arguments! += ["--stadium-host",address.trimmingCharacters(in:.whitespacesAndNewlines)]};p.standardOutput=FileHandle.nullDevice;p.standardError=FileHandle.nullDevice;p.terminationHandler={[weak self] _ in Task{@MainActor in self?.bluetooth.stop();self?.process=nil;self?.running=false;self?.connected=false;self?.matrix=false;self?.qcConnected=false;self?.qcEditor=false;self?.qcStatus="PedalBridge stopped.";self?.link="";self?.status="PedalBridge stopped."}};do{try p.run();process=p;running=true;status="Starting PedalBridge…"}catch{status="Could not start PedalBridge."}}
 func stop(){bluetooth.stop();guard let p=process else{return};status="Stopping PedalBridge…";p.terminate();DispatchQueue.global().asyncAfter(deadline:.now()+8){if p.isRunning{Darwin.kill(p.processIdentifier,SIGKILL)}}}
 func shutdown(_ completion:@escaping()->Void){let p=process;stop();DispatchQueue.global().async{p?.waitUntilExit();DispatchQueue.main.async{completion()}}}
 func refresh(){guard running,let data=try? Data(contentsOf:state.appendingPathComponent("status.json")),let s=(try? JSONSerialization.jsonObject(with:data)) as? [String:Any] else{return};connected=s["connected"] as? Bool ?? false;matrix=s["matrix"] as? Bool ?? false;editor=s["editorConnected"] as? Bool ?? false;status=s["message"] as? String ?? "Starting…";upstream=s["upstream"] as? String ?? "—";link=s["pairingLink"] as? String ?? "";let qc=s["quadCortex"] as? [String:Any] ?? [:];qcConnected=qc["connected"] as? Bool ?? false;qcStatus=qc["message"] as? String ?? "Waiting for Quad Cortex USB";qcEditor=s["qcEditorConnected"] as? Bool ?? false
 if let components=URLComponents(string:link),let pin=components.queryItems?.first(where:{$0.name=="pin"})?.value,let port=s["port"] as? Int,let value=UInt16(exactly:port){bluetooth.update(port:value,pin:pin,name:Host.current().localizedName ?? "Mac PedalBridge");bluetoothStatus=bluetooth.message}
 }
 func resetPairing(){guard !running else{return};let p=Process();p.executableURL=server;p.arguments=["--state",state.path,"--reset-pairing"];p.standardOutput=FileHandle.nullDevice;p.standardError=FileHandle.nullDevice;do{try p.run();p.waitUntilExit();status=p.terminationStatus==0 ? "Pairing reset. Start the bridge and pair your tablets again.":"Stop the other running bridge before resetting pairing.";link=""}catch{status="Could not reset pairing."}}
 func copy(){NSPasteboard.general.clearContents();NSPasteboard.general.setString(link,forType:.string)}
 func qr()->NSImage? {guard !link.isEmpty else{return nil};let f=CIFilter.qrCodeGenerator();f.message=Data(link.utf8);f.correctionLevel="M";guard let output=f.outputImage?.transformed(by:CGAffineTransform(scaleX:5,y:5)),let image=CIContext().createCGImage(output,from:output.extent) else{return nil};return NSImage(cgImage:image,size:NSSize(width:220,height:220))}
}
final class AppDelegate:NSObject,NSApplicationDelegate {static var shutdown:((@escaping()->Void)->Void)?;func applicationShouldTerminate(_ sender:NSApplication)->NSApplication.TerminateReply{guard let shutdown=Self.shutdown else{return .terminateNow};shutdown{sender.reply(toApplicationShouldTerminate:true)};return .terminateLater}}
@main struct PedalBridgeApp:App {
 @NSApplicationDelegateAdaptor(AppDelegate.self) var delegate
 @StateObject private var model=BridgeModel()
 @AppStorage("SetupCompleted") private var setupCompleted=false
 @State private var showingSetup=false
 var body:some Scene {WindowGroup("PedalBridge"){VStack(alignment:.leading,spacing:18){
  HStack {Image(nsImage:NSImage(contentsOf:Bundle.main.url(forResource:"pedalbridge-icon",withExtension:"png")!)!).resizable().frame(width:64,height:64).clipShape(RoundedRectangle(cornerRadius:14));VStack(alignment:.leading){Text("PedalBridge").font(.largeTitle.bold());Text("Your pedals stay plugged in. Your tablet stays free.").foregroundStyle(.secondary)}}
  HStack {TextField("Stadium hostname or address",text:$model.address).textFieldStyle(.roundedBorder).disabled(model.running);Picker("Pedal connection",selection:$model.route){Text("Automatic").tag("automatic");Text("USB").tag("usb");Text("Wi-Fi / LAN").tag("wifi")}.frame(width:220).disabled(model.running)}
  HStack {Button(model.searching ? "Searching…":"Find Stadium"){model.search()}.disabled(model.searching || model.running);Button("Setup guide"){showingSetup=true};Spacer();if model.running {Button("Stop Bridge"){model.stop()}}else{Button("Start Bridge"){model.start()}.buttonStyle(.borderedProminent)}}
  if !model.devices.isEmpty && !model.running {ScrollView{VStack(alignment:.leading){ForEach(Array(model.devices.enumerated()),id:\.offset){_,d in Button{model.address=d["host"] as? String ?? "";model.route=(d["route"] as? String)=="USB" ? "usb":"automatic"}label:{HStack{Image(systemName:"hifispeaker");Text(d["name"] as? String ?? "Stadium");Spacer();Text(d["route"] as? String ?? "Network").foregroundStyle(.secondary)}}}}.padding(8)}.frame(maxHeight:90)}
  Divider()
  HStack(alignment:.top,spacing:24){VStack(alignment:.leading,spacing:12){Label(model.status,systemImage:model.connected ? "checkmark.circle.fill":"network.slash").foregroundStyle(model.connected ? .green:.orange);Text("Pedal route: "+model.upstream);Label(model.matrix ? "Matrix available through matching USB MIDI":"Matrix unavailable — connect Stadium to this Mac by USB",systemImage:"slider.vertical.3");Text(model.editor ? "StadiumPad connected":"Waiting for StadiumPad").foregroundStyle(.secondary);Divider();Label(model.qcStatus,systemImage:model.qcConnected ? "checkmark.circle.fill":"cable.connector").foregroundStyle(model.qcConnected ? .green:.orange);Text(model.qcEditor ? "QCPad connected":"Waiting for QCPad").foregroundStyle(.secondary);Text("In StadiumPad, choose PedalBridge and tap this Mac. It connects automatically. Quad Cortex connects to this Mac by USB; close other editors using the pedal.").fixedSize(horizontal:false,vertical:true);Text(model.bluetoothStatus).font(.callout)}.frame(maxWidth:.infinity,alignment:.leading)

  }
  Spacer(minLength:0)
  Text("Tablet → Bluetooth → PedalBridge → USB or Stadium Wi-Fi. No login, link or pairing code.").font(.caption).foregroundStyle(.secondary)
 }.padding(26).frame(minWidth:740,minHeight:630).preferredColorScheme(.dark).onReceive(Timer.publish(every:1,on:.main,in:.common).autoconnect()){_ in model.refresh()}.onAppear{AppDelegate.shutdown={done in model.shutdown(done)};model.startOnLaunch();if !setupCompleted {showingSetup=true}}.sheet(isPresented:$showingSetup){SetupView(model:model){setupCompleted=true;showingSetup=false}}}
 .commands{CommandGroup(replacing:.newItem){}}
 MenuBarExtra("PedalBridge",systemImage:"point.3.connected.trianglepath.dotted"){Text(model.status);Button("Show PedalBridge"){NSApp.activate(ignoringOtherApps:true);NSApp.windows.first?.makeKeyAndOrderFront(nil)};Button("Quit"){NSApp.terminate(nil)}}
 }
}
