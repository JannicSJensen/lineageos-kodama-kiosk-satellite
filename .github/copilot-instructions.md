# Copilot instructions

## Project shape

This repository is an experimental integration of the signed Kiosk Satellite APK into LineageOS 23.2 for Lenovo Kodama (initially sku16). It is not a full Android source tree: `overlay/Android.bp` defines the APK import and `overlay/kiosk.mk` adds it to the product packages. `prepare.py` stages those overlay files and the separately supplied APK into a prepared Lineage checkout, then replaces the device product file's Kukui symlink with a local copy that inherits `vendor/kodama-ks/kiosk.mk`.

The staging flow intentionally validates the pinned Kukui revision, clean tracked files, APK SHA-256, applied Kukui patches, and pre-existing staged contents before changing the build tree. Preserve its fail-closed behavior, idempotent reruns, and guarantee that it does not edit the Kukui checkout. The APK must remain unchanged and retain its upstream signature.

## Build and checks

- Host-side staging tests: `python3 -m unittest discover -s tests`
- Run one test: `python3 tests/test_prepare.py PrepareTests.test_stages_once_without_editing_upstream_and_can_rerun` (replace the method name with the test to run).
- Stage into a prepared tree: see the `python3 prepare.py --lineage ... --kukui ... --apk ...` invocation in `README.md`; it requires the pinned Kukui checkout, upstream patches, and the separately downloaded APK.
- Experimental Android image build, from the prepared Lineage checkout: `source build/envsetup.sh`, `lunch lineage_kukui-trunk_staging-userdebug`, then `m superimage`. One build used host-specific workarounds; a clean build and broad device compatibility remain unverified.

No repository lint or formatter command is configured.

## Repository-specific constraints

- Treat `README.md` as the source of truth for prerequisites, pinned upstream revision and APK hash, device safety, and the limited scope of the reported boot. Do not describe this integration as a broadly tested or supported release.
- Keep changes to `prepare.py` aligned with its tests: reject unexpected user data instead of overwriting it, validate inputs before staging, preserve safe reruns, and report errors rather than silently accepting invalid state.
- The Android overlay is intentionally minimal. Keep the APK import preprocessed, disable dex preoptimization, and retain the existing app override list unless the product requirements change.
