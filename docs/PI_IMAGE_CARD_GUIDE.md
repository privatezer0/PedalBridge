# Put PedalBridge on a microSD card

This guide is for the custom PedalBridge Pi image. The separate software ZIP is
for people who already have Raspberry Pi OS installed.

The image is currently a test candidate for Raspberry Pi 5. Card writing and Pi
startup are separate checks. Do not describe the image as ready for distribution
until the physical Pi and tablet setup checks pass.

## Before you begin

You need a Raspberry Pi 5, its power supply, a microSD card and reader, a computer,
Raspberry Pi Imager, and the PedalBridge image file. Back up anything you want to
keep on the card. Writing the image erases the card.

Download Raspberry Pi Imager from https://www.raspberrypi.com/software/ and open
it. These steps were recorded using Imager 2.0.12 on macOS. Other versions may
look slightly different.

## 1. Choose your Pi

Insert the microSD card into the computer's reader. In Imager, select
**Raspberry Pi 5**, then click **Next**.

## 2. Choose the PedalBridge image

On the OS screen, scroll to **Use custom**. Select the downloaded PedalBridge
`.img.gz` file and click **Open**, then **Next**. Imager opens this compressed
file itself; you do not need to unzip it first.

For the current test, the file is `PedalBridge-Pi-0.5.4-candidate.img.gz`.
Use the image file, not the separate installer ZIP.

## 3. Choose the card

Select your microSD card by its name and capacity, then click **Next**. Card
readers may show a generic name. The reader in these screenshots reports
268.4 GB for the test card. Your card's name and displayed size may differ.

Double-check that you selected the card, not your computer's drive or another
external drive. Leave **Exclude system drives** checked.

## 4. Review and write

The summary should show your Pi, the PedalBridge image and the card you selected.
With this custom image, Imager skips its OS customization pages. You set the
PedalBridge name and Wi-Fi later from your tablet.

Click **Write**. Read the card's name in the erase warning. If it is correct,
click **I understand, erase and write**. If macOS asks for disk access, approve
it on the Mac with your normal administrator login. This grants Imager access
to write the selected card; it does not set a Pi login.

## 5. Wait for writing and verification

Keep the reader connected. Let Imager finish both writing and verification.
Do not skip verification. Verification checks that the card matches the image.

If Imager reports a failure, the card is not ready. Save the exact error and
stop. A failed verification must not be treated as success or followed by
undocumented repair commands in the user instructions.

## 6. Eject and boot

Continue only after Imager reports a successful write and verification. Follow
its remove/eject instruction; if it has not ejected the card automatically,
eject it using your computer before removing the reader.

With the Pi powered off, insert the card. Connect the Pi's power supply. No
monitor, keyboard or existing Wi-Fi connection is intended to be required.

## First connection from your tablet

The owner confirmed discovery and live connection on all three test tablets
after independently flashing the image. The naming, Wi-Fi and SSH setup flows
still need their own first-time setup checks:

1. Open the current QCPad or StadiumPad app and choose PedalBridge.
2. Find nearby bridges and select your new Pi.
3. In the PedalBridge settings, give it a name.
4. If wanted, choose your Wi-Fi country and network and enter the Wi-Fi password.
5. Connect your pedal to the Pi by USB and check that the app reports it online.

The tablet talks to the Pi over Bluetooth. Home Wi-Fi is optional for that
connection. The updated tablet setup controls are required; older installed
apps may not show the naming and first-time SSH fields.

SSH is enabled on the Ethernet/LAN port. To use it, create your own SSH login in
the tablet's PedalBridge settings, connect Ethernet and use the Pi's displayed
LAN address. The image contains no shared owner login or saved home Wi-Fi.

## Recorded card-write result

On November 30, 2026, Raspberry Pi Imager 2.0.12 on macOS wrote the 0.5.4
candidate to the confirmed Generic test microSD. Verification was left enabled
and completed without being skipped. Imager then displayed **Write complete!**
and **The storage device was ejected automatically. You can now remove it
safely.** No custom raw-disk writer or repair step was used.

After subsequent client recovery fixes, the owner independently flashed the
same image again and confirmed all three tablets found the Pi, connected and
loaded the live grid and controls. This confirms the fresh-flash discovery and
connection workflow on those devices. It does not qualify every edit command,
first-time name/Wi-Fi/SSH setup, or Pi Zero 2 compatibility.
