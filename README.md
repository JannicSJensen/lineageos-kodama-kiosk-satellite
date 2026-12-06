# Kodama Kiosk Satellite (experimental)

An **experimental** integration of [Kiosk Satellite][ks] into
[LineageOS 23.2 for Kukui][kukui] (Android 16). It targets the Lenovo
10e / Google Kodama, initially **sku16 only**.

One user reported booting LineageOS from USB and subsequently reported
that it worked after being given internal-install instructions. The exact
SKU, image written, installation details and individual hardware and app
tests were not recorded. This is not a broadly tested or supported release;
other devices and configurations remain unverified.

This is not a port of the Echo Show image. The [Echo edition][echo] is an
Android 11 project for different hardware; its Echo-specific services,
TWRP updater and hardware changes cannot be used on Kodama. This project
uses the Kukui hardware tree and includes the unmodified, signed KS app.
It omits a few ordinary apps, but retains the setup wizard, Settings,
keyboard, WebView, fallback launcher and upstream installer. Kiosk setup
and permissions are **manual**; automatic device-owner provisioning,
permission grants, updates and further minimization remain to be designed
and validated on Android 16.

## Safety and support

Do not install this on a device you depend on. Your Kodama SKU must be
identified first; `kukui-signed-mp-v13keys` is not a SKU. If Developer
Mode is **already** enabled, the upstream project recommends
`cat /proc/device-tree/model` in the ChromeOS shell to identify the SKU.
Do not enable it just for that check: enabling Developer Mode wipes local
data. Back up your data and make ChromeOS recovery media before any
experiment. Internal installation replaces ChromeOS; test from USB first.

Upstream reports that Kodama's camera and external display do not work,
SELinux is permissive, and wired USB ADB is unavailable in its USB-host
configuration. Booting an image requires Developer Mode and USB boot;
see the [upstream installation guide][install] for its prerequisites,
limitations and destructive steps. The upstream installer is included in
the image; internal installation for this integration has not been
independently verified.

## Prepare a build tree

These are **experimental developer instructions**. One image was built
using this process with the host-specific adjustments described below;
a clean build from these instructions has not been verified. A full
LineageOS 23.2 checkout, supported Linux host and substantial free disk
space and RAM are required. Follow the [upstream build guide][build] to
initialize a 23.2 tree, install its local manifest, sync the sources, and
apply the Kukui patches. Use this pinned Kukui revision:

```sh
git clone https://github.com/alpha-liu-01/android_device_google_kukui.git kukui
git -C kukui checkout 815516f7deb81f0694cc34e4fd8e836bbd19a5c3
```

Use the **arm64-v8a** APK from the official
[KS 2026.11.37 release][ks-release], unchanged. Its expected SHA-256 is
`e8d1c5c97ed711c57b85fd561a3bc536e3eac76325526560c73988be99b3ac7d`.
The APK is not in this repository. Do not re-sign or modify it: retaining
the upstream signature is necessary for compatible updates.

After the upstream patch script has prepared the tree, run:

```sh
python3 prepare.py --lineage /path/to/lineage-23.2 \
  --kukui /path/to/kukui \
  --apk /path/to/kiosk-satellite-2026.11.37.arm64-v8a.apk
cd /path/to/lineage-23.2
source build/envsetup.sh
lunch lineage_kukui-trunk_staging-userdebug
m superimage
```

The staging script verifies the Kukui revision, tracked changes, APK hash
and the upstream device-tree link. It refuses to overwrite an unrelated
vendor overlay or modified product file; rerunning it with the same inputs
is safe. It replaces the product file **link in the Lineage checkout** with
a local copy containing the additional product inheritance; it does not
edit the Kukui checkout. The `repo` sync is not fully pinned, and build
reproducibility has not been established.

The reported build ran with `m -j1 superimage` on a 3.8 GiB RAM VM with
substantial swap. It needed host `python3-mako` and `ninja-build`, and the
VM's Lineage `build/soong/java/droidstubs.go` was modified to pass
`-J-Xmx8g` to Metalava after a Java heap exhaustion failure. This was a
local build-tree workaround, not a change to the Kukui checkout or a
validated general-purpose fix; a machine with more RAM is recommended.

Run the host-side staging checks with `python3 -m unittest discover -s tests`.
These checks do not build Android or verify the image on hardware.

A `super.img` alone is not bootable. The upstream build guide requires
matching USB, eMMC and menu FIT images and describes packaging them. Do not
substitute Echo/TWRP artifacts.

The image prepared for that USB boot was assembled from the upstream
[lineage23-v7 release][kukui-release], whose tag points to the pinned
Kukui revision. Its USB, eMMC and menu boot payloads were retained, and
its 8 GiB `super` partition was replaced with the expanded image from
this build. The release archive was checked against GitHub's published
SHA-256, and the boot payload configurations and replaced partition were
checked during assembly. This does not establish reproducibility or
compatibility beyond the reported experience.

| Artifact | Size | SHA-256 |
| --- | ---: | --- |
| Sparse `super.img` | 1,421,459,900 bytes | `7c8b891837e63240620b0f77aa10b3578e025725fabd9a57fa25a271a72648e4` |
| Assembled USB disk image | 11,756,634,112 bytes | `b52014952e5d3e9fc967c6b70b0cb269840e68e7cf42818842bca94dafa2690c` |

These hashes identify that particular build, not all builds from this
repository. The complete Lineage source revisions have not been captured
for distribution, and the image used in the reported boot was not verified
against these hashes.

## Create a USB stick from the experimental release

The [v0.1.0 experimental prerelease][ks-image-release] contains a compressed
USB disk image, `lineageos-kodama-ks-usb.img.gz`, and `SHA256SUMS`. Download
these two files from the release page, or use GitHub CLI in an empty
directory:

```sh
gh release download v0.1.0-experimental \
  --repo JannicSJensen/lineageos-kodama-kiosk-satellite \
  --pattern lineageos-kodama-ks-usb.img.gz --pattern SHA256SUMS
```

The separately supplied `super.img` is a sparse Android partition image:
it is **not bootable** and is not needed to create this USB stick.

On Linux, verify the download, decompress it, and verify the resulting
disk image. These hashes apply specifically to `v0.1.0-experimental`.
Allow about 13 GiB of free space for the compressed and decompressed files.

```sh
printf 'b8e38f33c739759a08f7b1599affa37ce098ed097a8eabd9bc47d3d74773f1ef  lineageos-kodama-ks-usb.img.gz\n' | sha256sum -c - &&
gzip -dk lineageos-kodama-ks-usb.img.gz &&
printf 'b52014952e5d3e9fc967c6b70b0cb269840e68e7cf42818842bca94dafa2690c  lineageos-kodama-ks-usb.img\n' | sha256sum -c -
```

Both checks must report `OK`. If a check or decompression fails, **stop**;
do not write the image to a device.

The next step **erases the entire selected USB stick**. Use a stick of at
least 16 GiB and back up anything on it. Identify the whole USB disk by its
model, serial, size and transport; device names can change when devices
are connected or removed. Never choose the computer's internal disk or a
partition such as `/dev/sdX1`.

```sh
lsblk -o NAME,PATH,SIZE,MODEL,SERIAL,TRAN,RM,RO,FSTYPE,MOUNTPOINTS
```

Unmount every mounted partition on the chosen stick. Replace `/dev/sdX`
below with its **whole-disk** path, recheck its identity, and run:

```sh
DISK=/dev/sdX
if [ ! -b "$DISK" ] || [ "$(lsblk -dnro TYPE "$DISK")" != disk ] ||
   [ "$(lsblk -dnro TRAN "$DISK")" != usb ]; then
  echo "Choose the whole USB disk, not a partition." >&2
elif ! mounts=$(lsblk -nrpo MOUNTPOINTS "$DISK"); then
  echo "Could not check the disk's mount points." >&2
elif [ -n "$mounts" ]; then
  echo "Unmount all partitions on the USB disk first." >&2
elif ! [ "$(lsblk -bdnro SIZE "$DISK")" -ge 11756634112 ] 2>/dev/null; then
  echo "The disk is too small or its size could not be read." >&2
else
  sudo dd if=lineageos-kodama-ks-usb.img of="$DISK" bs=4M status=progress conv=fsync &&
  sudo cmp -n 11756634112 lineageos-kodama-ks-usb.img "$DISK" &&
  echo "USB read-back matches the image."
fi
```

Writing and reading back the 11 GiB image can take a while. Remove the
stick only after the command completes successfully; see the boot steps
below. The disk image's userdata partition is 2.4 GiB and does not
automatically grow to fill a larger stick.

## Boot and installation

On the tablet, enable USB boot in Developer Mode as described in the
[ChromeOS Developer Mode guide][developer-mode]. At the Developer Mode
screen, use **Ctrl+U** with a keyboard. On supported tablet firmware,
holding **Volume Up** for at least three seconds and releasing also selects
USB boot. ChromeOS Recovery Mode expects ChromeOS recovery media and is not
the Android USB boot path.

If `sudo` in Crosh reports that the `no new privileges` flag is set, use
the ChromeOS virtual terminal instead: with a physical keyboard, press
**Ctrl+Alt+F2**, log in as `chronos`, and run
`sudo crossystem dev_boot_usb=1`. Check with `crossystem dev_boot_usb`;
`1` indicates USB boot is enabled. Return to ChromeOS with **Ctrl+Alt+F1**.
The [ChromeOS button guide][buttons] describes tablet and keyboard shortcuts.

To try an internal installation on Kodama sku16, boot from USB first, open
**Install to eMMC**, and choose **Android only**. Confirm that the target
is `11230000.mmc`; this erases the internal disk. Wait for the installer
to finish before powering off and removing the stick. At the Developer
Mode screen, **Ctrl+D** or a long **Volume Down** press boots the internal
disk (hold for at least three seconds and release). Keep Developer Mode
enabled; switching it off causes a data wipe.
See the upstream guide for the full installer behavior and limitations.

## On-device setup and outstanding work

Complete Android setup, open Kiosk Satellite, connect it to Home Assistant
and enable its home-screen option and requested permissions. These
individual steps and the included APK's installation path have not been
separately verified in the reported test. Device owner, silent updates
and Echo-specific controls are not supplied by this overlay.

Before a supported release: identify the SKU, check the installed APK
signature and system contents, test Wi-Fi, display, touch, audio,
microphone, home/boot behavior and recovery, and develop and test a safe
provisioning and update path.

## Sharing images on GitHub

Use [GitHub Releases][github-releases] rather than committing images to
Git. Each release asset must be **under 2 GiB**. Compress the full USB
image, check its size, and publish its checksum alongside it. The sparse
`super.img` may be included separately, clearly marked as not bootable.
Only package a clean build image, never an image copied from a used device
or stick containing account data, credentials or other personal information.

For example, with GNU tools and GitHub CLI:

```sh
mkdir release-assets
gzip -n -1 -c /path/to/lineageos-kodama-ks-usb.img > release-assets/lineageos-kodama-ks-usb.img.gz
cp /path/to/super.img release-assets/super.img
cd release-assets
stat -c '%n %s bytes' lineageos-kodama-ks-usb.img.gz super.img
sha256sum lineageos-kodama-ks-usb.img.gz super.img > SHA256SUMS
sha256sum -c SHA256SUMS
gzip -t lineageos-kodama-ks-usb.img.gz
sha256sum /path/to/lineageos-kodama-ks-usb.img
```

If an asset is 2 GiB or larger, compress it further or split it into parts
smaller than 2 GiB, and document how to reassemble and verify it. After
checking licensing, preparing required notices and source, and committing
the corresponding project source and release notes (including the raw USB
image hash), upload the assets to a **draft prerelease**:

```sh
gh release create TAG --draft --prerelease --title "Experimental Kodama KS" \
  --notes-file /path/to/release-notes.md \
  lineageos-kodama-ks-usb.img.gz super.img SHA256SUMS
```

Replace `TAG` and the notes path. Before uploading or sharing, verify
redistribution rights, supply required third-party notices and corresponding
source, and record the actual source revisions, build changes, APK version
and hashes.
Kiosk Satellite's CC BY-NC-ND terms and the Kukui project's mixed
GPL, Apache, LGPL and firmware terms apply; see its [NOTICE][kukui-notice].
An image must not be shared until those obligations are satisfied.
While the original Lineage checkout is available, `repo manifest -r` can
capture its project revisions; also preserve and review the applied
patches, staging changes and local build-tree modifications. A manifest
alone does not capture those changes or fulfill source-license obligations.

For the published experimental image, see the USB creation instructions
above. Other releases may have different image names and hashes.

## Licenses and credits

This project's original overlay and staging code are MIT licensed. Kukui
is by its respective authors and has its own Apache-2.0, GPL and firmware
licenses; see its `LICENSE` and `NOTICE`. Kiosk Satellite is by Xavier
Larrea and is licensed CC BY-NC-ND 4.0, with separate terms for its plugin
interfaces. The APK is downloaded separately and is not modified or included
in this repository. Its license and noncommercial and no-derivatives terms
are at [its repository][ks-license]. No upstream endorsement is implied.

[kukui]: https://github.com/alpha-liu-01/android_device_google_kukui
[install]: https://github.com/alpha-liu-01/android_device_google_kukui/blob/815516f7deb81f0694cc34e4fd8e836bbd19a5c3/docs/install.md
[build]: https://github.com/alpha-liu-01/android_device_google_kukui/blob/815516f7deb81f0694cc34e4fd8e836bbd19a5c3/docs/build.md
[kukui-release]: https://github.com/alpha-liu-01/android_device_google_kukui/releases/tag/lineage23-v7
[kukui-notice]: https://github.com/alpha-liu-01/android_device_google_kukui/blob/815516f7deb81f0694cc34e4fd8e836bbd19a5c3/NOTICE
[developer-mode]: https://www.chromium.org/chromium-os/developer-library/guides/device/developer-mode/#booting-from-usb-or-sd-card
[buttons]: https://www.chromium.org/chromium-os/developer-library/guides/debugging/debug-buttons/#firmware-menu-interface
[github-releases]: https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases#storage-and-bandwidth-quotas
[ks-image-release]: https://github.com/JannicSJensen/lineageos-kodama-kiosk-satellite/releases/tag/v0.1.0-experimental
[ks]: https://github.com/jxlarrea/kiosk-satellite
[ks-release]: https://github.com/jxlarrea/kiosk-satellite/releases/tag/2026.11.37
[ks-license]: https://github.com/jxlarrea/kiosk-satellite/blob/main/LICENSE
[echo]: https://github.com/jxlarrea/lineageos-echo-kiosk-satellite
