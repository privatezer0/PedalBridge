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
guard args.count==3,let channel=Int(args[1]),(1...16).contains(channel),let value=Int(args[2]) else{fail()}
let toggles:[String:UInt8]=["looperRecord":53,"looperPlay":54,"looperUndo":56,"looperDuplicate":49,"looperOneShot":50,"looperHalf":51,"looperPunch":52,"looperReverse":55]
let switches:[String:UInt8]=["tap":44,"tuner":45,"looperEditor":48]
var cc:UInt8=0,encoded:UInt8=127
if (args[0]=="looperRecordRelease" || args[0]=="looperPunchRelease"),value==0{cc=args[0]=="looperRecordRelease" ? 53:52;encoded=0}else if let selected=toggles[args[0]],value==1{cc=selected}else if let selected=switches[args[0]],(0...1).contains(value){cc=selected;encoded=value==1 ? 127:0}else{fail()}
var client=MIDIClientRef(),port=MIDIPortRef();guard MIDIClientCreateWithBlock("PedalBridge QC" as CFString,&client,{_ in})==0,MIDIOutputPortCreate(client,"QCPad performance" as CFString,&port)==0 else{fail()};defer{MIDIPortDispose(port);MIDIClientDispose(client)}
let bytes:[UInt8]=[UInt8(0xb0+channel-1),cc,encoded];var list=MIDIPacketList();let status=withUnsafeMutablePointer(to:&list){p->OSStatus in let packet=MIDIPacketListInit(p);return bytes.withUnsafeBufferPointer{b in _ = MIDIPacketListAdd(p,MemoryLayout<MIDIPacketList>.size,packet,0,3,b.baseAddress!);return MIDISend(port,found[0],p)}};guard status==0 else{fail()};Thread.sleep(forTimeInterval:0.03);print("sent")
