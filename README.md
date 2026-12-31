<div align="center">

<img src="assets/logo.jpg" alt="win32-blood" width="760">

<p><strong>Native Windows API &amp; COM bindings for the Blood programming language (<code>x86_64</code>).</strong></p>

<p>
  <a href=".github/workflows/ci.yml"><img src="https://github.com/awsifying/win32-blood/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/Blood-0.0.28-D91E36?style=flat" alt="Blood 0.0.28">
  <img src="https://img.shields.io/badge/Platform-Windows%20x64-0078D6?style=flat" alt="Windows x64">
  <img src="https://img.shields.io/badge/ABI-Windows%20SDK%20Verified-2EA043?style=flat" alt="ABI Verified">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-555555?style=flat" alt="MIT License"></a>
</p>

<p>
  <a href="#highlights">Highlights</a> ·
  <a href="#quick-start">Quick Start</a> ·
  <a href="#packages">Packages</a> ·
  <a href="#status">Status</a> ·
  <a href="#prerequisites">Prerequisites</a>
</p>

</div>

---

`win32-blood` gives Blood direct, ABI-verified access to Windows system DLLs and COM interfaces — from windowing, Direct2D/DirectWrite, and Direct3D 11/12 to registry, networking, cryptography, and services — with zero external C wrapper libraries.

Use the focused packages below for everyday tasks, reach for [windows](packages/libs/windows/readme.md) and [windows_sys](packages/libs/sys/readme.md) for direct `Win32.*` and COM calls, or add new APIs with [bindgen](packages/tools/bindgen/readme.md).

## Highlights

| Metric | Details |
| --- | --- |
| **No guessed FFI** | Skip hand-writing (or letting AI hallucinate) Win32 structs, GUIDs, and COM vtable indices that crash with `0xC0000005` — everything is generated from metadata and already tested, so you and your coding agent go straight to building the app. |
| **SDK-verified ABI** | `91` `@repr(C)` structs, `584` constants, `64` COM interfaces (`174` `@indirect` vtable slots), and `281` functions across `20` DLLs — checked (`sizeof`, `alignof`, `offsetof`, GUIDs, exports) against Windows SDK `windows.h` via MSVC x64. |
| **Zero external C wrappers** | Talks directly to system Windows DLLs with typed Blood effects (`needs { ... } fails { ... }`). |
| **COM client &amp; server** | `IUnknown`, `@indirect` vtable dispatch, MSVC x64 struct-return (`sret`), and Blood-authored `@c_fn` COM objects (`create_com_object` / `create_file_dialog_events`). |
| **Layered workspace** | Clean split between generated raw bindings (`windows_sys`), safe idiomatic wrappers (`windows`), and focused domain packages (`window`, `canvas`, `text`, `pickers`, `registry`, `threading`, `services`, `version`). |

## Quick Start

Add the packages you need in `package.blood` (pointing to your local `win32-blood` checkout):

```blood
Package {
    name: "my_app"
    entry: "my_app.main"
    deps: [
        Dep { name: "windows_result", source: .Path { path: "../win32-blood/packages/libs/result" } },
        Dep { name: "windows_version", source: .Path { path: "../win32-blood/packages/libs/version" }, allow_ffi: true }
    ]
}
```

Then call the API inside `provide` in `src/main.blood`:

```blood
namespace my_app

pub fn main() -> u8 fails { std.sys.IoError, windows_result.Error } {
    provide { std.sys.Host, windows_version.NtDll } {
        let ver: windows_version.OsVersion = windows_version.OsVersion.current()?
        std.sys.Stdio.write_out("Windows $ver\n")?
        0
    }
}
```

Build with `blood build my_app.main -o build\my_app.exe` (or run `blood test --engine native` inside this repo).

> **Installing from Git:** All library manifests use bare workspace member names (no `.Path` sources) and propagate `allow_ffi: true` on `windows_core`, so external projects can fetch sub-packages directly with `blood pkg add github:awsifying/win32-blood --name windows --tag <tag> --path packages/libs/windows --allow-ffi` (Blood prints the exact transitive `Grant { ... }` blocks to paste into your manifest). Note that `v0.1.0` predates this fix — use the next tagged release after `v0.1.0` or this commit.

## Status

> **Under construction:** `win32-blood` is actively being expanded. Everything listed under *Ready today* compiles cleanly, passes Windows SDK x64 ABI verification, and runs against live Windows (`31` VM tests + `91` native tests passing).

- **Core &amp; system services:** `windows_core` (23 distinct opaque handles including `Hmonitor`, `BOOL`/`BOOLEAN`, `Guid`, COM `IUnknown`, `@indirect` vtables, `@c_fn` COM servers), `windows_result`, `windows_strings`, `windows_link`, `windows_numerics`, `windows_time`, `windows_version`, `windows_threading` (`Event`, `Mutex`, Thread Pool with `@c_fn` callbacks), `windows_registry`, and `windows_services`.
- **UI, 2D &amp; 3D graphics:** `windows_window` (overlapped, `HWND_MESSAGE`, DWM click-through overlays, custom `@c_fn` `WndProc`, plus queued `WindowEvent` routing via `register_events` / `poll_event` / `decode_event`), `windows_pickers` (`comdlg32` + COM `IFileOpenDialog`/`IFileSaveDialog`), `windows_canvas` (Direct2D + WIC bridge + COM `sret`), `windows_text` (DirectWrite `TextFormat`/`TextLayout`), plus safe wrappers in `windows` for D3D11 (SwapChain + `D3DCompile` HLSL; raw `windows_sys` also includes Blend/DepthStencil/Rasterizer state objects), D3D12, DirectComposition, DXGI 1.4, OpenGL/WGL, DWM, GDI, and WIC.
- **Networking, security &amp; OS:** safe wrappers across `34` `Win32.*` modules including `BCrypt` (RNG, SHA-256/512, HMAC, AES-GCM), `WinHTTP`, `WinSock` (TCP/UDP/DNS/poll/nonblocking), Named/Anonymous Pipes, Async I/O &amp; IOCP, Memory &amp; FileMapping, Security tokens/privileges, ToolHelp (processes/modules/threads), Diagnostics.Debug, Console, Clipboard, ShellExecuteW &amp; TrayIcon, HiDPI, RawInput &amp; HotKeys, XInput, WASAPI audio, and COM init. Raw `windows_sys` (`47` modules) also covers `Win32.System.Environment` (`Get/SetEnvironmentVariableW`), `ReadDirectoryChangesW`, `SHGetKnownFolderPath`, `EnumWindows`, `Get/SetCursorPos`, `ScreenToClient`, `MonitorFromWindow`, `EnumDisplayMonitors`, and `Get/SetWindowLongPtrW`.
- **Partial / not yet covered:** `windows_webview` discovers Edge WebView2 Runtime and loads `WebView2Loader.dll` (full `ICoreWebView2*` projections need external metadata not present in `vendor/win32json`); WinRT async/collections, WinUI 3, and Vulkan (`vk.xml`) are not implemented yet.

## Packages

### Core types and interop

| Package | Status | Description |
| --- | --- | --- |
| [windows_core](packages/libs/core/readme.md) | Ready | Distinct opaque handle types, `BOOL`/`BOOLEAN` helpers, `Guid`, and COM `IUnknown` / vtable dispatch (`@indirect`). |
| [windows_result](packages/libs/result/readme.md) | Ready | `Hresult`, `ERROR_*`/`HRESULT` constants, and Win32 `Error` propagation. |
| [windows_strings](packages/libs/strings/readme.md) | Ready | `WideString`, UTF-8 ↔ UTF-16LE codec, and string pointer wrappers (`Pcwstr`, `Pwstr`, `Pcstr`, `Pstr`). |
| [windows_link](packages/libs/link/readme.md) | Ready | Runtime dynamic DLL loading and procedure lookup (`LoadLibraryW`, `GetProcAddress`). |

### Values and collections

| Package | Status | Description |
| --- | --- | --- |
| [windows_numerics](packages/libs/numerics/readme.md) | Ready | Graphics vectors, matrices, quaternions, planes, points, sizes, and rectangles (`@repr(C)`). |
| [windows_time](packages/libs/time/readme.md) | Ready | Windows `DateTime` and `TimeSpan` types with `FILETIME`, `SYSTEMTIME`, and Unix epoch conversions. |

### Async and threading

| Package | Status | Description |
| --- | --- | --- |
| [windows_threading](packages/libs/threading/readme.md) | Ready | Safe wrappers over Win32 `Event`, `Mutex`, and the Windows thread pool (`CreateThreadpool`). |

### System services

| Package | Status | Description |
| --- | --- | --- |
| [windows_registry](packages/libs/registry/readme.md) | Ready | Safe Windows registry access (`RegOpenKeyExW`, `RegCreateKeyExW`, `RegQueryValueExW`, `RegSetValueExW`, enumeration, delete). |
| [windows_services](packages/libs/services/readme.md) | Ready | Windows Service Control Manager connection and `SERVICE_STATUS` queries. |
| [windows_version](packages/libs/version/readme.md) | Ready | Queries the true Windows OS version at runtime via `ntdll!RtlGetVersion`. |

### UI and graphics

| Package | Status | Description |
| --- | --- | --- |
| [windows_window](packages/libs/window/readme.md) | Ready | Window class registration, `HWND_MESSAGE`, overlapped, and DWM click-through transparent overlay windows, custom `@c_fn` `WndProc`, queued `WindowEvent` routing (`WM_SIZE`, keys, `WM_CHAR`, mouse, wheel, `WM_CLOSE`), message dispatch. |
| [windows_pickers](packages/libs/pickers/readme.md) | Ready | Windows Open/Save common file dialogs (`comdlg32`) and COM `IFileOpenDialog` / `IFileSaveDialog`. |
| [windows_canvas](packages/libs/canvas/readme.md) | Ready | Direct2D wrapper: `ID2D1Factory`, `ID2D1HwndRenderTarget`, solid/gradient brushes, ellipses, rounded rects, `PathGeometry`, transforms, clip, `Layer`, `Bitmap`, WIC bridge. |
| [windows_text](packages/libs/text/readme.md) | Ready | DirectWrite wrapper: `IDWriteFactory`, `IDWriteTextFormat`, and `IDWriteTextLayout` metrics &amp; word wrapping. |
| [windows_webview](packages/libs/webview/readme.md) | Partial | Edge WebView2 Runtime discovery via EdgeUpdate registry keys and dynamic `WebView2Loader.dll` loading. |

### Windows API bindings

| Package | Status | Description |
| --- | --- | --- |
| [windows](packages/libs/windows/readme.md) | Under construction | Idiomatic, validated wrappers for Win32 APIs (34 `Win32.*` modules ready, including `BCrypt`, `WinHTTP`, `WinSock`, `Pipes`, `IOCP`, `FileMapping`, `D3D11`, `D3D12`, `DirectComposition`, `OpenGL`, `WIC`, `DWM`, `WASAPI`, `XInput`, `HiDPI`, `RawInput`, `Security`, `Shell`, and `ToolHelp`). |
| [windows_sys](packages/libs/sys/readme.md) | Under construction | Raw generated bindings for C-style Win32 APIs and COM vtables (47 `Win32.*` modules / 281 functions across 20 DLLs / 64 COM interfaces ready). |

### Code generation and metadata

| Package / Tool | Status | Description |
| --- | --- | --- |
| [bindgen](packages/tools/bindgen/readme.md) | Ready | Generates `windows_sys`, layout tests, and Windows SDK `_Static_assert` checks from JSON metadata. |
| [vendor/win32json](vendor/win32json/) | Ready | Pinned Win32 JSON API metadata submodule. |

<details>
<summary><strong>Tests and samples (19 packages)</strong></summary>

<br>

| Package | Description |
| --- | --- |
| [windows_core_tests](packages/tests/core/package.blood) | Pure VM unit tests for handles, `BOOL`/`BOOLEAN`, and `Guid`. |
| [windows_result_tests](packages/tests/result/package.blood) | Pure VM unit tests for `HRESULT`, `from_win32`, and `Error`. |
| [windows_strings_tests](packages/tests/strings/package.blood) | Pure VM unit tests for `wide`, `WideString`, and string pointers. |
| [windows_link_tests](packages/tests/link/package.blood) | Live Windows dynamic DLL loading smoke tests (`@tag("ffi")`). |
| [windows_numerics_tests](packages/tests/numerics/package.blood) | Pure VM layout and math tests for vectors, matrices, quaternions, and rects. |
| [windows_time_tests](packages/tests/time/package.blood) | Pure VM conversion tests and live Windows `DateTime`/`SYSTEMTIME` tests. |
| [windows_threading_tests](packages/tests/threading/package.blood) | Live Windows tests for `Event`, `Mutex`, and `Pool` (`@tag("ffi")`). |
| [windows_registry_tests](packages/tests/registry/package.blood) | Live Windows tests reading `HKLM` and round-tripping values under `HKCU`. |
| [windows_services_tests](packages/tests/services/package.blood) | Pure VM state decoding tests and live SCM query against `EventLog`. |
| [windows_version_tests](packages/tests/version/package.blood) | Pure VM version comparison tests and live `RtlGetVersion` test. |
| [windows_window_tests](packages/tests/window/package.blood) | Pure `decode_event` tests plus live `HWND_MESSAGE` registration, title, message dispatch, and `events WndProc` queue tests. |
| [windows_pickers_tests](packages/tests/pickers/package.blood) | Pure VM filter encoding tests, `CommDlgExtendedError`, and live COM `IFileOpenDialog` test. |
| [windows_canvas_tests](packages/tests/canvas/package.blood) | Live Windows Direct2D tests: `ID2D1Factory`, COM sret, `HwndRenderTarget`, solid/gradient brushes, ellipses, rounded rects, `PathGeometry`, transforms, clip, `Layer`, `Bitmap`, `TextLayout` (`@tag("ffi")`). |
| [windows_text_tests](packages/tests/text/package.blood) | Live Windows DirectWrite `IDWriteFactory`, system font collection, `IDWriteTextFormat`, and `IDWriteTextLayout` tests (`@tag("ffi")`). |
| [windows_sys_tests](packages/tests/sys/package.blood) | Auto-generated `size_of` / `align_of` layout tests for core interop types and structs. |
| [windows_tests](packages/tests/windows/package.blood) | Live Windows DLL smoke tests (`D3D11`+`SwapChain`+HLSL, `D3D12`, `OpenGL`/WGL, `WIC`, `DXGI`, `FileSystem`, `WinSock` loopback TCP, `GDI`, `Raw Input`, `Memory`, `Debug`, `Console`, `CreateProcessW`, `ShellExecuteW`, `Clipboard`, `OpenThread`, `COM`). |
| [win32_sample_basic](packages/samples/basic/src/main.blood) | Runnable sample printing OS version, UTC timestamp, PID, screen size, process count, resolved symbol, and desktop rect. |
| [win32_sample_pickers](packages/samples/pickers/src/main.blood) | Interactive sample demonstrating `OpenFileDialog` with `.txt` / `*.*` filters. |
| [win32_sample_demo](packages/samples/demo/src/main.blood) | Live smoke demo exercising OS version, Registry, DXGI, Direct2D, DirectWrite, SCM, ThreadPool, custom `WndProc`, and optional `--popup` `MessageBoxW`. |

</details>

## Prerequisites

- **OS:** Windows 10/11 or Windows Server (`x86_64`)
- **Blood:** `0.0.28`
- **LLVM:** `clang.exe` and `lld-link.exe` on `PATH` or in `C:\Program Files\LLVM\bin`
- **Metadata &amp; ABI verification:** Python 3.10+, MSVC x64, and Windows 10/11 SDK
