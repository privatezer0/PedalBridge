# Clean Pi image — qualification candidate, not a beta download

The distribution recipe under `pi/distribution` starts from an unprovisioned
**official 64-bit Raspberry Pi OS Lite** image. It does not clone the running
studio Pi or use the older owner-specific `pi/build-image.sh`. It builds an image
file on an isolated ARM64 Linux host; it never flashes a block device or changes
the current Pi. The base must match its official SHA256 and public installer source
must match every manifest entry. The marked offline installer refuses a base with
an existing regular owner login. Root is expanded offline within the 8 GiB image,
then checked offline; physical first boot must not resize it.

No owner login, password, Wi-Fi network, SSH key, Codex account, helper certificate,
token or saved preset is supplied. Imager/cloud-init provisioning stays enabled;
users create their own login/SSH/network settings. Bluetooth is the tablet control
path. The troubleshooting dashboard remains off. Home Wi-Fi is optional for pedal
control; an existing independently configured Wi-Fi connection is preserved.
Hotspot credentials are generated separately on each destination, never in Git.

## Guided user setup flow

1. Choose the verified PedalBridge image in Raspberry Pi Imager.
2. Use Imager's setup pages to choose a Pi name, your own username, SSH method and
   (optionally) home Wi-Fi. Do not reuse a sample/shared password.
3. Save the wizard's `pedalbridge-setup.json` to the card's boot partition. It contains
   only schema version, your chosen username and Wi-Fi country, for example:

   ```json
   {"schema":1,"admin":"player","country":"US"}
   ```

4. Boot on the official Pi power supply. Keep the initial card after setup; the
   first-boot helper checks that Imager created the chosen login, applies the chosen
   regulatory country and generates this unit's hotspot. A missing/invalid setup
   file stops initialization with a clear journal message; it does not guess an
   account, expose a shared credential or replace existing networks.
5. Connect a pedal by USB. Select the nearby Pi from the tablet's PedalBridge page.
   Use that page for home Wi-Fi, status and service restart. SSH uses your Imager
   login. Enable the web dashboard only for troubleshooting.

## Remaining gates

The source policy tests and shell syntax checks pass. **A new image has not yet
been built or boot-qualified from this recipe.** The downloadable setup-file wizard,
ARM64 build execution, Imager customization receipt, secret audit of the complete
image, actual Pi5 boot/SSH/radio/USB tests and reboot persistence are still required.
A spare card is needed for physical acceptance; the owner's working card must not
be rewritten. A VM boot cannot qualify Pi firmware or its Bluetooth/Wi-Fi radio.
Do not publish a candidate as a ready-to-use image before these checks pass.

Official starting points:
[Raspberry Pi Imager](https://www.raspberrypi.com/documentation/computers/imager.html),
[headless setup](https://www.raspberrypi.com/documentation/computers/getting-started.html).
