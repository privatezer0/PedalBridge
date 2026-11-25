import Foundation
import CoreMIDI
import CryptoKit
func hash(_ s:String)->String {SHA256.hash(data:Data(s.utf8)).map{String(format:"%02x",$0)}.joined()}
func matches()->[(MIDIEndpointRef,String)] {
 var matches:[(MIDIEndpointRef,String)]=[]
 for i in 0..<MIDIGetNumberOfDevices() {let device=MIDIGetDevice(i);var p:Unmanaged<CFPropertyList>?
  guard MIDIObjectGetProperties(device,&p,true)==0,let p,let v=p.takeRetainedValue() as? [String:Any],(v["offline"] as? Int ?? 1)==0,(v["name"] as? String ?? "").localizedCaseInsensitiveContains("Helix Stadium"),let serial=v["SerialNumber"] as? String,!serial.isEmpty,(v["driver"] as? String ?? "").localizedCaseInsensitiveContains("USB") || v["USBVendorProduct"] != nil else{continue}
  for j in 0..<MIDIDeviceGetNumberOfEntities(device) {let e=MIDIDeviceGetEntity(device,j);for k in 0..<MIDIEntityGetNumberOfDestinations(e){matches.append((MIDIEntityGetDestination(e,k),hash(serial)))}}
 };return matches
}
var client=MIDIClientRef(),port=MIDIPortRef()
guard MIDIClientCreateWithBlock("PedalBridge" as CFString,&client,{_ in})==0,MIDIOutputPortCreate(client,"PedalBridge Matrix" as CFString,&port)==0 else{exit(1)}
func run(_ bytes:Data)throws->[String:Any] {
 guard bytes.count<=8192,let request=try JSONSerialization.jsonObject(with:bytes) as? [String:Any] else{throw NSError(domain:"MIDI",code:1)}
 let found=matches();guard found.count==1 else{return ["online":false]}
 if request["action"] as? String=="inspect" {return ["online":true,"device":found[0].1]}
 guard request["action"] as? String=="send",request["device"] as? String==found[0].1,let packets=request["packets"] as? [[Int]],(1...2).contains(packets.count) else{throw NSError(domain:"MIDI",code:3)}
 for b in packets {guard b.count==3,(0xB0...0xBF).contains(b[0]),(0...127).contains(b[1]),(0...127).contains(b[2]) else{throw NSError(domain:"MIDI",code:4)}}
 for b in packets {var list=MIDIPacketList();let status=withUnsafeMutablePointer(to:&list){p->OSStatus in let packet=MIDIPacketListInit(p);let bytes=b.map{UInt8($0)};return bytes.withUnsafeBufferPointer{buffer in _ = MIDIPacketListAdd(p,MemoryLayout<MIDIPacketList>.size,packet,0,3,buffer.baseAddress!);return MIDISend(port,found[0].0,p)}};guard status==0 else{throw NSError(domain:"MIDI",code:Int(status))}}
 return ["sent":true]
}
// Keep CoreMIDI and the main run loop alive. Device enumeration is refreshed
// beside every send; no audio device/default/input settings are changed.
DispatchQueue.global(qos:.userInitiated).async {
 while let line=readLine() {
  let result:[String:Any];do{result=try run(Data(line.utf8))}catch{result=["error":"Stadium USB MIDI send failed. Nothing was retried."]}
  if var data=try? JSONSerialization.data(withJSONObject:result){data.append(10);FileHandle.standardOutput.write(data)}
 }
 MIDIPortDispose(port);MIDIClientDispose(client);exit(0)
}
RunLoop.main.run()
