# A generic PedalBridge setup card

The distribution card uses official **Raspberry Pi OS Lite (64-bit)**. It adds
four files to the readable boot partition:

- `ssh` — the standard empty file that enables SSH.
- `PedalBridge-Pi-Setup.zip` — the software installer.
- `SETUP-PEDALBRIDGE.sh` — the command the user runs when ready.
- `PEDALBRIDGE-READ-ME.txt` — short first-setup instructions.

It has **no saved home Wi-Fi, personal login, personal SSH key, Codex account,
pre-generated helper identity or shared password**. PedalBridge does not install
or run at first boot. The original OS, blank stock provisioning files and boot
settings are preserved. The earlier owner-only test card was personalized and
must not be distributed. Preparing this generic file does not change that
disconnected physical card.

## First setup

Start the Pi with a screen and keyboard, create your own login using the normal
OS first-start prompts, then run:

```sh
sudo bash /boot/firmware/SETUP-PEDALBRIDGE.sh
```

Setup asks for your **PedalBridge name**, **Wi-Fi country**, **Wi-Fi network** and
**Wi-Fi password**. Password typing is hidden. It joins the network, installs the
software, and sets PedalBridge to start automatically on later boots. An initial
working Wi-Fi connection is not required when running locally; installation
downloads start after you have joined the network.

For initial SSH access instead, create your own login in Raspberry Pi Imager and
use Ethernet. SSH being enabled does not create a login or network connection.
With no saved Wi-Fi and no Ethernet, you must use a local screen and keyboard.
This follows [Raspberry Pi's SSH setup](https://www.raspberrypi.com/documentation/computers/remote-access.html).

The existing plain installer ZIP can still be copied to any already-running
64-bit Raspberry Pi OS and installed normally; a prepared card is optional.

## Prepare a card with official Imager

Write official Raspberry Pi OS Lite (64-bit). Create the recipient's own login,
enable SSH, and leave Wi-Fi blank if the installer should configure it. Extract
`PedalBridge-Pi-Stock-Card-Files.zip` onto the card's **bootfs** partition, with
the four files above at its root. Safely eject the card. Do not clone a used Pi.
Do not copy the earlier personalized test card or any private provisioning folder.

## Build the generic image file

Maintainers can use the verified official image plus the same four-file kit:

```sh
python3 scripts/package_pi_card_files.py --output-dir build/StockPi
python3 scripts/build_stock_pi_card.py --base /path/to/official.img \
  --base-sha256 OFFICIAL_RAW_IMAGE_SHA256 \
  --kit build/StockPi/PedalBridge-Pi-Stock-Card-Files.zip \
  --output build/StockPi/PedalBridge-Pi-Stock-Setup.img
```

`mtools` is needed on the builder, not on the Pi. This tool operates only on
regular image files. It verifies the base checksum, reads back all four added
files and checks that every byte outside the FAT partition and the original
boot/provisioning settings match stock. It does not flash physical disks, inject
accounts, run a first-boot installer or copy a working Pi's filesystem.

File checks are not a physical boot test. Boot, SSH, first-user setup, Wi-Fi join,
Bluetooth and pedal USB must be checked on the Pi before calling the image ready
for public release. The original Pi Zero is unsupported; Zero 2 W needs separate
hardware qualification.
