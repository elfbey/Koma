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

## Current status

Repository audit and isolated branch are complete. This file is a porting
checklist, not a claim that an APK has been built. The current upstream CMake
configuration and Windows-only dependency bootstrap are not yet Android-ready.
