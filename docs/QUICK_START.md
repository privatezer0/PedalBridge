# Start using PedalBridge

Your tablet talks to PedalBridge over Bluetooth. The pedal stays connected to
the Mac or Pi, so the tablet can stay on its charger or move around freely.

## On a Mac

1. Open the signed PedalBridge installer and follow the screens.
2. Open **PedalBridge** in Applications. The short setup guide appears once.
3. Connect your pedal with a USB data cable. Allow Bluetooth and Local Network
   access when macOS asks.
4. Open QCPad or StadiumPad on your tablet. In Preferences, select PedalBridge
   and choose the Mac from the nearby helpers. The app remembers your choice.

Keep PedalBridge open while you play. **Setup guide** reopens the instructions.
Quad Cortex needs USB. Stadium can also use Wi-Fi, but Matrix Mixer needs USB.
Close other editors using the same pedal before connecting the tablet.

The Mac installer supports Apple silicon and macOS 14 or later. It keeps existing
helper settings and does not change studio audio or saved pedal presets.

## Prepare a Raspberry Pi

Use **official Raspberry Pi OS Lite (64-bit)**. Prepare it with Raspberry Pi
Imager and create your own login, SSH access and initial internet connection.
PedalBridge does not need a custom operating-system image.

Copy **PedalBridge-Pi-Setup.zip** onto the Pi, unzip it and run:

```sh
cd PedalBridge
sudo bash install.sh
```

The guide asks what to call this PedalBridge, which Wi-Fi to join and your Wi-Fi
country. Press Enter to keep a working network without re-entering its password.
It installs the helper and starts it automatically. Your login and SSH keys stay
unchanged. [Full simple instructions](PI_SETUP.md).

Choose the named helper in the tablet app. Home Wi-Fi provides internet and SSH;
away from home the Pi can use its own hotspot. Tablet control uses Bluetooth.
The web page is off by default and can be enabled from the tablet for troubleshooting.
No personal account, network password, Codex login or helper identity is bundled.
Use the official power supply. Smaller Pi models require separate testing.

## If the app cannot connect

- Check that the helper is running and Bluetooth is on for both devices.
- Use a USB **data** cable and check that the pedal is powered on.
- Close other editors using that pedal, then reconnect in the tablet app.
- With multiple helpers nearby, select the one connected to the pedal you want.
- Stadium Matrix Mixer requires a USB connection to the tablet or helper.
