import Foundation
import CoreMIDI
func endpoints()->[MIDIEndpointRef] {
 var result:[MIDIEndpointRef]=[]
 for i in 0..<MIDIGetNumberOfDevices(){let device=MIDIGetDevice(i);var p:Unmanaged<CFPropertyList>?;guard MIDIObjectGetProperties(device,&p,true)==0,let p,let v=p.takeRetainedValue() as? [String:Any],(v["offline"] as? Int ?? 1)==0,(v["name"] as? String ?? "").localizedCaseInsensitiveContains("Quad Cortex"),(v["driver"] as? String ?? "").localizedCaseInsensitiveContains("USB"),let product=v["USBVendorProduct"] as? UInt32,product==0x152a880a else{continue};for j in 0..<MIDIDeviceGetNumberOfEntities(device){let entity=MIDIDeviceGetEntity(device,j);for k in 0..<MIDIEntityGetNumberOfDestinations(entity){result.append(MIDIEntityGetDestination(entity,k))}}}
 return result
}
let args=Array(CommandLine.arguments.dropFirst())
func fail()->Never{FileHandle.standardError.write(Data("Matching Quad Cortex USB MIDI unavailable. Nothing was retried.\n".utf8));exit(1)}
let found=endpoints();guard found.count==1 else{fail()}
if args==["inspect"]{print("available");exit(0)}
guard args.count==3,let channel=Int(args[1]),(1...16).contains(channel),let value=Int(args[2]),(0...1).contains(value),args[0]=="tuner" || args[0]=="tap" else{fail()}
var client=MIDIClientRef(),port=MIDIPortRef();guard MIDIClientCreateWithBlock("PedalBridge QC" as CFString,&client,{_ in})==0,MIDIOutputPortCreate(client,"QCPad performance" as CFString,&port)==0 else{fail()};defer{MIDIPortDispose(port);MIDIClientDispose(client)}
let bytes:[UInt8]=[UInt8(0xb0+channel-1),args[0]=="tap" ? 44:45,value==1 ? 127:0];var list=MIDIPacketList();let status=withUnsafeMutablePointer(to:&list){p->OSStatus in let packet=MIDIPacketListInit(p);return bytes.withUnsafeBufferPointer{b in _ = MIDIPacketListAdd(p,MemoryLayout<MIDIPacketList>.size,packet,0,3,b.baseAddress!);return MIDISend(port,found[0],p)}};guard status==0 else{fail()};Thread.sleep(forTimeInterval:0.03);print("sent")
