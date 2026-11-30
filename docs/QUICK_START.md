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

## Prepare a Raspberry Pi 5

The clean image and its Imager catalog are a qualification candidate until the
physical Pi checks are complete. Do not use a development image on your working
card without preserving that card first.

1. Open **Raspberry Pi Imager 2**. Load the supplied `pedalbridge-imager.json`
   as the custom content repository in **App Options**.
2. Choose **Raspberry Pi 5**, then the **PedalBridge** image, then the SD card.
   A card of at least 16 GB is suitable; larger cards also work. Writing erases
   the selected card.
3. Complete the normal setup pages: choose a device name, your own login,
   Wi-Fi country, optional home Wi-Fi, and enable SSH. Do not skip these pages.
   You do not need to edit or copy any extra configuration file.
4. Write and verify the card. Put it into the Pi and power it from the official
   supply. The helper starts automatically after first setup.
5. Connect the pedal to the Pi by USB. Choose the nearby Pi in the tablet app.
   There is no PedalBridge account, pairing link or code to enter.

Home Wi-Fi lets the Pi reach the internet and lets you use SSH with the login
you chose in Imager. Away from that network it can use its own hotspot. Normal
tablet control uses Bluetooth; you do not need to join the hotspot to edit pedals.
The app's **PedalBridge** settings show pedal status, allow changing home Wi-Fi,
and can restart the helper without restarting the Pi.

The web dashboard is off by default. Enable it from the tablet only when needed
for troubleshooting. SSH remains available using your Imager login and device
name, such as `pedalbridge.local`, when both computers can reach the Pi's network.

No personal login, saved Wi-Fi, SSH key or Codex account comes inside the image.
Each Pi creates its own helper identity, SSH host keys and hotspot credentials.
Pi Zero compatibility is a separate test; the current image targets Pi 5.

## If the app cannot connect

- Check that the helper is running and Bluetooth is on for both devices.
- Use a USB **data** cable and check that the pedal is powered on.
- Close other editors using that pedal, then reconnect in the tablet app.
- With multiple helpers nearby, select the one connected to the pedal you want.
- Stadium Matrix Mixer requires a USB connection to the tablet or helper.
