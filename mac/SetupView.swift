import SwiftUI

/// The first-run guide never writes to a pedal or changes studio audio settings.
struct SetupView: View {
 @ObservedObject var model: BridgeModel
 var finish: () -> Void
 @State private var step = 0
 private let titles = ["Connect your pedal", "Allow Bluetooth", "Choose this Mac on your tablet"]
 var body: some View {
  VStack(alignment:.leading,spacing:22) {
   HStack {Text("Welcome to PedalBridge").font(.title.bold());Spacer();Text("\(step + 1) of 3").foregroundStyle(.secondary)}
   ProgressView(value:Double(step + 1),total:3).tint(.purple)
   Image(systemName:["cable.connector","antenna.radiowaves.left.and.right","ipad.and.arrow.forward"][step]).font(.system(size:44)).foregroundStyle(.purple).frame(maxWidth:.infinity)
   Text(titles[step]).font(.title2.bold())
   Group {
    if step == 0 {
     Text("Connect Stadium or Quad Cortex to this Mac with a USB data cable. You can connect both pedals.")
     Text("Stadium can also connect over your local Wi-Fi. Its Matrix Mixer needs USB. Quad Cortex always needs USB.").foregroundStyle(.secondary)
     Label(model.connected ? "Stadium connected" : "Waiting for Stadium",systemImage:model.connected ? "checkmark.circle.fill":"cable.connector").foregroundStyle(model.connected ? .green:.secondary)
     Label(model.qcConnected ? "Quad Cortex connected" : "Waiting for Quad Cortex",systemImage:model.qcConnected ? "checkmark.circle.fill":"cable.connector").foregroundStyle(model.qcConnected ? .green:.secondary)
    } else if step == 1 {
     Text("Allow Bluetooth and Local Network access when macOS asks. Your tablet talks to this Mac over Bluetooth and can stay connected to your home Wi-Fi.")
     Text("Keep PedalBridge open while you use the tablet. It starts its connection automatically when opened.").foregroundStyle(.secondary)
     Label(model.bluetoothStatus,systemImage:"antenna.radiowaves.left.and.right")
    } else {
     Text("Open QCPad or StadiumPad on your tablet. In Preferences, choose PedalBridge and select this Mac from the nearby helpers.")
     Text("Your app remembers the helper. There is no account, pairing link or code to enter. Each app can use a different helper.").foregroundStyle(.secondary)
     Text("Close other editors using the same pedal. You can reopen this guide with Setup guide.").foregroundStyle(.secondary)
    }
   }.fixedSize(horizontal:false,vertical:true)
   Spacer(minLength:0)
   HStack {
    if step > 0 {Button("Back"){step -= 1}}
    Spacer()
    if step < 2 {Button("Next"){step += 1}.buttonStyle(.borderedProminent)}
    else {Button("Done",action:finish).buttonStyle(.borderedProminent)}
   }
  }.padding(28).frame(width:520,height:480).preferredColorScheme(.dark)
 }
}
