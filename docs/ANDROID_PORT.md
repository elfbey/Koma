# Android port status

This branch is the isolated Android-port workstream for Koma. The upstream
Windows desktop application and the `main` branch are intentionally unchanged.

## Verified upstream architecture

- Qt 6 Widgets / C++20 application.
- OCR is local: PP-OCR ONNX models + ONNX Runtime.
- OCR, translation, font matching and text export are loaded as Qt plugins.
- The existing dependency bootstrap downloads the Windows x64 ONNX Runtime
  NuGet package and places its DLL in `.deps/onnxruntime/bin`.
- The existing UI is a two-column desktop layout. The details pane has a
  660 px minimum width, so it cannot be used as-is on a phone.
- Windows-specific code exists for WIC image decoding and DPAPI-backed secret
  storage. The non-Windows secret-store fallback is only Base64, not encryption.

## Android port requirements

1. Add an Android CMake configuration that does not build desktop tests,
   Windows packaging targets, or Windows-only Qt deployment steps.
2. Supply Android ARM64 ONNX Runtime headers and shared library, and load the
   runtime using Android's native library search path.
3. Package OCR models as Android assets and copy them to an app-private,
   readable directory before creating ONNX sessions. The existing code expects
   filesystem model paths under `applicationDirPath()/models`.
4. Use Android's content picker / Qt Android file integration for image import
   and project export. Do not assume arbitrary filesystem paths.
5. Replace the desktop split-pane layout with a phone-first flow: image canvas,
   bottom navigation for Blocks / Text / Translate, large touch targets, and
   a dedicated settings screen. Preserve the existing editing and OCR logic.
6. Do not persist API secrets using the current Base64 fallback. Use Android
   Keystore-backed encryption or disable secret persistence until that is
   implemented.
7. Build and test a signed/unsigned ARM64 APK in GitHub Actions. Verify install,
   image import, OCR, editing, translation and export on an Android device.

## Implemented on `android-port`

- Added an Android-only four-tab workspace: Image, Blocks, Edit and Fonts.
  Desktop split-pane layout remains unchanged.
- Reduced the Android minimum window size and increased touch-target sizing.
- Added Qt Android JNI lookup for the installed native-library directory and
  restricted Android plugin discovery to the bundled `plugin_*.so` modules.
- Added Android OCR-model extraction from Qt resources into app-private storage.
- Added an Android ONNX Runtime AAR bootstrap option:
  `python tools/fetch_ocr_deps.py --android --abi arm64-v8a`.
- Added Android CMake rules for the ARM64 ONNX library, OCR model resources,
  native plugin packaging, package ID `org.koma.mobile`, and minimum SDK 23.
- On Android, secret persistence is deliberately rejected. The current branch
  does not claim to provide Android Keystore integration.

## Remaining work / verification

1. Verify the Android SDK + Qt toolchain CI run and fix compile/package errors.
2. Verify the APK on a real Android ARM64 device, including content-picker
   image import, OCR model loading, editing, translation and TXT export.
3. Replace the temporary refusal to persist API keys with Android Keystore.
4. Confirm the fonts and optional ONNX model resources are all packaged and
   memory usage is acceptable on a phone.

## Current status

The Android implementation and CI workflow are in progress on this branch.
The first GitHub Actions build has started; no installable APK has been
verified or released yet. This status must be updated after the CI result and
real-device testing.
