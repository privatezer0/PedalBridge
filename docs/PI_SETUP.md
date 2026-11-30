# PedalBridge on a Raspberry Pi

Start with **official Raspberry Pi OS Lite (64-bit)**. PedalBridge is a normal
software installation; you do not need a special OS image.

For cards supplied to other people, see [the generic stock-card setup](PI_STOCK_CARD.md).
That card has SSH enabled and the installer files on its boot partition. No
network, personal account/key or automatic PedalBridge installation is included.

Use Raspberry Pi Imager to prepare the card, create your own login, enable SSH
and give the Pi an initial internet connection. Use the official power supply.
Keep your working card aside when trying a new installation.

Copy **PedalBridge-Pi-Setup.zip** to the Pi, using a USB drive, its desktop or SSH.
Open a terminal in the folder where you copied it and run:

```sh
python3 -m zipfile -e PedalBridge-Pi-Setup.zip .
cd PedalBridge
sudo bash install.sh
```

The setup asks:

1. **What should this PedalBridge be called?** Give it a name you will recognise,
   such as `studio-rig` or `travel-rig`.
2. **Wi-Fi country.** Choose your two-letter country code.
3. **Which Wi-Fi should it join?** Press Enter to keep its current network, or
   enter another network name and its password. Password entry is hidden.

The first installation downloads what it needs and can take several minutes.
Your Pi login and SSH keys stay unchanged. Changing Wi-Fi over SSH can disconnect
that terminal; reconnect to the Pi and run the same command again to finish.

When setup says **Ready**, connect the pedal by USB. In QCPad or StadiumPad,
open **Preferences → PedalBridge** and choose the name you entered. The helper
starts automatically whenever the Pi starts. It supports Quad Cortex and Stadium;
Stadium can also use its network connection, while Matrix Mixer requires USB.

At home it prefers the saved Wi-Fi. Away from home it can use its own hotspot;
normal tablet control uses Bluetooth, so joining the hotspot is optional. The
tablet's PedalBridge settings let you change home Wi-Fi or restart the helper.
The troubleshooting web page is off unless you turn it on from the tablet.

To run setup again, repeat `sudo bash install.sh` from the extracted folder. Your
existing helper identity and settings are retained. No account, shared password,
home network, Codex login or signing key comes inside the downloaded ZIP.

The installer requires 64-bit Raspberry Pi OS. Pi 5 hardware qualification is
tracked separately; smaller Pi models need their own checks before support is
claimed. An original ARMv6 Pi Zero cannot run this ARM64 package.

For an unattended installation using an already configured network, administrators
can use `sudo bash install.sh --non-interactive --name travel-rig --country US --keep-wifi`.
The normal command above is the recommended first-time setup.
