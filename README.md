# Kodama Kiosk Satellite (experimental)

An **unbuilt, untested** experiment to add [Kiosk Satellite][ks] to
[LineageOS 23.2 for Kukui][kukui] (Android 16). It targets the Lenovo
10e / Google Kodama, initially **sku16 only**. The upstream port has been
tested on one sku16; this integration has not been built or tested on any
device. There is no flashable release.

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
limitations and destructive steps. No installation has been verified for
this project, and this repository does not provide an installer.

## Prepare a build tree

These are **experimental developer instructions**, not a tested build
recipe. A full LineageOS 23.2 checkout, supported Linux host and substantial
free disk space and RAM are required. Follow the [upstream build guide][build]
to initialize a 23.2 tree, install its local manifest, sync the sources, and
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
compatibility has not been established.

Run the host-side staging checks with `python3 -m unittest discover -s tests`.
These checks do not build Android or verify the image on hardware.

A `super.img` alone is not bootable. The upstream build guide requires
matching USB, eMMC and menu FIT images and describes packaging them; their
availability and compatibility with this experiment have not been verified.
Do not substitute Echo/TWRP artifacts.

## On-device setup and outstanding work

Once an image has actually been built and booted safely, complete Android
setup, open Kiosk Satellite, connect it to Home Assistant and enable its
home-screen option and requested permissions. These steps and the included
APK's installation path have **not** been validated on Kodama. Device owner,
silent updates and Echo-specific controls are not supplied by this overlay.

Before any release: build the image, check its APK signature and system
contents, verify the upstream FITs, boot the correct SKU from USB, test
Wi-Fi, display, touch, audio, microphone, home/boot behavior and recovery,
and develop and test a safe provisioning and update path. Check
redistribution rights and include required third-party notices before
publishing any image.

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
[ks]: https://github.com/jxlarrea/kiosk-satellite
[ks-release]: https://github.com/jxlarrea/kiosk-satellite/releases/tag/2026.11.37
[ks-license]: https://github.com/jxlarrea/kiosk-satellite/blob/main/LICENSE
[echo]: https://github.com/jxlarrea/lineageos-echo-kiosk-satellite
