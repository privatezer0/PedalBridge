import Foundation
import CoreBluetooth
import Network
import Security
import CryptoKit

private final class BluetoothGate:@unchecked Sendable {
    private let lock=NSLock();private var finished=false
    func once(_ body:()->Void){lock.lock();guard !finished else{lock.unlock();return};finished=true;lock.unlock();body()}
}
/// Advertises the same service as the Pi; each CoC channel has one local relay socket.
@MainActor final class MacBluetoothController:NSObject,@preconcurrency CBPeripheralManagerDelegate {
    private var manager:CBPeripheralManager!
    private var configuration:(UInt16,String,String)?
    private var psm:CBL2CAPPSM?
    private var info:CBMutableCharacteristic?
    private var clients:[UUID:Task<Void,Never>]=[:]
    private(set) var message="Bluetooth starting"
    func update(port:UInt16,pin:String,name:String) {
        guard configuration?.0 != port || configuration?.1 != pin else{return}
        stop();configuration=(port,pin,name)
        if manager==nil {manager=CBPeripheralManager(delegate:self,queue:.main)}else{peripheralManagerDidUpdateState(manager)}
    }
    func stop() {
        manager?.stopAdvertising();manager?.removeAllServices()
        if let psm {manager?.unpublishL2CAPChannel(psm)};psm=nil
        for task in clients.values{task.cancel()};clients=[:];configuration=nil
    }
    func peripheralManagerDidUpdateState(_ peripheral:CBPeripheralManager) {
        guard configuration != nil else{return}
        guard peripheral.state == .poweredOn else{message="Bluetooth unavailable (state \(peripheral.state.rawValue), permission \(CBManager.authorization.rawValue))";return}
        message="Opening Bluetooth editor channel"
        peripheral.publishL2CAPChannel(withEncryption:false)
    }
    func peripheralManager(_ peripheral:CBPeripheralManager,didPublishL2CAPChannel PSM:CBL2CAPPSM,error:Error?) {
        guard error==nil,configuration != nil else{message="Bluetooth editor unavailable";return}
        psm=PSM
        let service=CBMutableService(type:BluetoothEditorHub.service,primary:true)
        let characteristic=CBMutableCharacteristic(type:CBUUID(string:"8DFB7001-24EA-4C52-B28C-684E04572AD1"),properties:.read,value:nil,permissions:.readable)
        info=characteristic;service.characteristics=[characteristic];peripheral.add(service)
    }
    func peripheralManager(_ peripheral:CBPeripheralManager,didAdd service:CBService,error:Error?) {
        guard error==nil,let config=configuration else{message="Bluetooth discovery unavailable";return}
        peripheral.startAdvertising([CBAdvertisementDataServiceUUIDsKey:[BluetoothEditorHub.service],CBAdvertisementDataLocalNameKey:"Mac PedalBridge "+String(config.1.prefix(4))]);message="Bluetooth ready — choose this Mac in your tablet app"
    }
    func peripheralManager(_ peripheral:CBPeripheralManager,didReceiveRead request:CBATTRequest) {
        guard request.characteristic.uuid==info?.uuid,let config=configuration,let psm,
              let data=try? JSONSerialization.data(withJSONObject:["protocol":2,"psm":Int(psm),"pin":config.1,"name":config.2]) else{peripheral.respond(to:request,withResult:.unlikelyError);return}
        guard request.offset<=data.count else{peripheral.respond(to:request,withResult:.invalidOffset);return}
        request.value=Data(data.dropFirst(request.offset));peripheral.respond(to:request,withResult:.success)
    }
    func peripheralManager(_ peripheral:CBPeripheralManager,didOpen channel:CBL2CAPChannel?,error:Error?) {
        guard error==nil,let channel,let config=configuration,clients.count<12 else{channel?.inputStream.close();channel?.outputStream.close();return}
        let id=UUID(),server=MacBluetoothMultiplexer(BluetoothPhysicalStream(channel),port:config.0,pin:config.1)
        clients[id]=Task {await server.run();clients[id]=nil}
    }
}

@MainActor private final class MacBluetoothMultiplexer {
    let physical:BluetoothPhysicalStream
    let port:UInt16
    let pin:String
    var channels:[UInt32:MacBluetoothLocalChannel]=[:]
    init(_ physical:BluetoothPhysicalStream,port:UInt16,pin:String){self.physical=physical;self.port=port;self.pin=pin}
    func frame(_ kind:UInt8,_ id:UInt32,_ data:Data=Data())async throws {
        let (wireKind,wireData)=BluetoothFrameCodec.pack(kind,data);let size=UInt32(wireData.count);var frame=Data([wireKind])
        for value in [id,size]{frame.append(contentsOf:[UInt8((value>>24)&255),UInt8((value>>16)&255),UInt8((value>>8)&255),UInt8(value&255)])};frame.append(wireData);try await physical.send(frame)
    }
    func close(){physical.close();for c in channels.values{c.close()};channels=[:]}
    func run()async {
        await withTaskCancellationHandler {
            defer{close()};var buffer=Data()
            do {while !Task.isCancelled {
                buffer.append(try await physical.receive(maximum:65536,timeout:3600))
                while buffer.count>=9 {
                    let bytes=[UInt8](buffer.prefix(9)),kind=bytes[0]
                    let id=bytes[1...4].reduce(UInt32(0)){($0<<8)|UInt32($1)},size=bytes[5...8].reduce(UInt32(0)){($0<<8)|UInt32($1)}
                    guard [1,2,3,4].contains(kind),id>0,size<=16384,kind==2 || kind==4 || size==0 else{throw NSError(domain:"Bluetooth",code:1)}
                    guard buffer.count>=9+Int(size) else{break}
                    let data=Data(buffer.dropFirst(9).prefix(Int(size)));buffer=Data(buffer.dropFirst(9+Int(size)))
                    if kind==1 {
                        guard channels[id]==nil,channels.count<12 else{throw NSError(domain:"Bluetooth",code:2)}
                        channels[id]=MacBluetoothLocalChannel(port:port,pin:pin,received:{[weak self] data in try await self?.frame(2,id,data)},ended:{[weak self] in self?.channels[id]=nil;try? await self?.frame(3,id)})
                    }else if kind==2 || kind==4 {try await channels[id]?.send(BluetoothFrameCodec.unpack(kind,data))}else{channels.removeValue(forKey:id)?.close()}
                }
            }}catch{}
        } onCancel:{Task{@MainActor in self.close()}}
    }
}

@MainActor private final class MacBluetoothLocalChannel {
    let connection:NWConnection
    let ready:Task<Void,Error>
    var reader:Task<Void,Never>?
    init(port:UInt16,pin:String,received:@escaping(Data)async throws->Void,ended:@escaping()async->Void) {
        let tls=NWProtocolTLS.Options()
        sec_protocol_options_set_verify_block(tls.securityProtocolOptions,{_,trust,complete in
            let value=sec_trust_copy_ref(trust).takeRetainedValue()
            guard let chain=SecTrustCopyCertificateChain(value) as? [SecCertificate],let cert=chain.first else{complete(false);return}
            complete(SHA256.hash(data:SecCertificateCopyData(cert) as Data).map{String(format:"%02x",$0)}.joined()==pin)
        },.main)
        let tcp=NWProtocolTCP.Options();tcp.noDelay=true
        let c=NWConnection(host:"127.0.0.1",port:NWEndpoint.Port(rawValue:port)!,using:NWParameters(tls:tls,tcp:tcp));connection=c
        let open=Task<Void,Error> {
            try await withCheckedThrowingContinuation {(continuation:CheckedContinuation<Void,Error>) in
                let gate=BluetoothGate();c.stateUpdateHandler={state in
                    switch state{case .ready:gate.once{continuation.resume()};case .failed(let error):gate.once{continuation.resume(throwing:error)};case .cancelled:gate.once{continuation.resume(throwing:NSError(domain:"Bluetooth",code:1))};default:break}
                };c.start(queue:.main)
                DispatchQueue.main.asyncAfter(deadline:.now()+5){gate.once{c.cancel();continuation.resume(throwing:NSError(domain:"Bluetooth",code:2))}}
            }
        };ready=open
        reader=Task {
            do {try await open.value;while !Task.isCancelled {
                let data:Data=try await withCheckedThrowingContinuation {continuation in c.receive(minimumIncompleteLength:1,maximumLength:16384){data,_,_,error in if let data,!data.isEmpty{continuation.resume(returning:data)}else{continuation.resume(throwing:error ?? NSError(domain:"Bluetooth",code:3))}}}
                try await received(data)
            }}catch{};c.cancel();await ended()
        }
    }
    func send(_ data:Data)async throws {try await ready.value;try await withCheckedThrowingContinuation {(c:CheckedContinuation<Void,Error>) in connection.send(content:data,completion:.contentProcessed{error in if let error{c.resume(throwing:error)}else{c.resume()}})}}
    func close(){connection.cancel();ready.cancel();reader?.cancel()}
}
