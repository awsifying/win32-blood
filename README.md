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

`win32-blood` gives Blood direct, ABI-verified access to Windows system DLLs and COM interfaces — from windowing, Direct2D/DirectWrite, and Direct3D 11/12 to registry, networking, cryptography, and services — organized into **4 trust-boundary layers** (`7` library packages total, zero extra `.Path` or unnecessary callback grants).

Use [windows_core](packages/libs/core/readme.md) for pure Blood types, [windows](packages/libs/windows/readme.md) for idiomatic Win32 wrappers (including `registry`, `services`, `time`, `version`, `canvas`, and `text`), [windows_sys](packages/libs/sys/readme.md) for raw generated bindings, and opt into the isolated C-shim packages only when you need Win32 callbacks.

## Highlights

| Metric | Details |
| --- | --- |
| **No guessed FFI** | Skip hand-writing (or letting AI hallucinate) Win32 structs, GUIDs, and COM vtable indices that crash with `0xC0000005` — everything is generated from metadata and already tested, so you and your coding agent go straight to building the app. |
| **SDK-verified ABI** | `91` `@repr(C)` structs, `584` constants, `64` COM interfaces (`174` `@indirect` vtable slots), and `281` functions across `20` DLLs — checked (`sizeof`, `alignof`, `offsetof`, GUIDs, exports) against Windows SDK `windows.h` via MSVC x64. |
| **4-layer Blood trust model** | `windows_core` is 100% pure Blood (`0` grants). `windows_sys` and `windows` need `allow_ffi: true` with `0` `allow_callbacks`. Callback permissions live exclusively in `windows_window`, `windows_threading`, and `windows_com_server`. |
| **COM client &amp; server** | `IUnknown`, generated `com_query_interface` / `com_add_ref` / `com_release` helpers, `@indirect` vtable dispatch, MSVC x64 struct-return (`sret`), and opt-in `@c_fn` COM servers in `windows_com_server`. |
| **Native in-package tests** | Sibling `*_tests.blood` files live directly inside each library package — no duplicate test workspace members, and external consumers never fetch `test_deps`. |

## Quick Start

Add the packages you need via Git:

```sh
blood pkg add github:awsifying/win32-blood@v0.2.0 --name windows_core --path packages/libs/core
blood pkg add github:awsifying/win32-blood@v0.2.0 --name windows --path packages/libs/windows --allow-ffi
```

Blood prints the single transitive `Grant` block for `windows_sys` (`allow_ffi: true`, **zero** `allow_callbacks`).

Then call Win32 APIs inside `provide` in `src/main.blood`:

```blood
namespace my_app

pub fn main() -> u8 fails { std.sys.IoError, windows_core.Error } {
    provide { std.sys.Host, std.Unsafe, windows_sys.Kernel32, windows_sys.ComVtbl } {
        let ver: windows.version.OsVersion = windows.version.OsVersion.current()?
        std.sys.Stdio.write_out("Windows $ver\n")?
        0
    }
}
```

Build with `blood build my_app.main -o build\my_app.exe` (or run `blood test --engine native` inside this repo). Note: `v0.1.0` predates the 4-layer architecture and Git install fixes — use `v0.2.0` or the latest commit.

## Status

> **Under construction:** `win32-blood` is actively being expanded. Everything listed under *Ready today* compiles cleanly, passes Windows SDK x64 ABI verification, and runs against live Windows (`27` VM tests + `87` native tests passing).

- **Layer 1 — Pure Blood:** `windows_core` (`23` distinct opaque handles including `Hmonitor`, `BOOL`/`BOOLEAN`, `Guid`, `IUnknown`, `Error`/`Hresult`, `ERROR_*`/`WAIT_*`/`S_*`/`E_*` constants, `wide` UTF-8 ↔ UTF-16LE codec, and `WideString`). Zero FFI, zero C, zero callbacks.
- **Layer 2 — Raw generated FFI:** `windows_sys` (`47` `Win32.*` modules, `281` functions across `20` DLLs, `64` COM interfaces with `174` `@indirect` vtable slots, `com_vtable_slot`/`com_query_interface`/`com_add_ref`/`com_release`, and `Win32.System.Environment`, `ReadDirectoryChangesW`, `SHGetKnownFolderPath`, `EnumWindows`, `Get/SetCursorPos`, `ScreenToClient`, `MonitorFromWindow`, `EnumDisplayMonitors`, `Get/SetWindowLongPtrW`, D3D11 Blend/DepthStencil/Rasterizer state objects).
- **Layer 3 — Safe Win32 wrappers (zero C, zero callbacks):** `windows` covers `34` `Win32.*` modules (`BCrypt`, `WinHTTP`, `WinSock`, Pipes, IOCP, Memory &amp; `FileMapping`, `Library` / `resolve` in `library_loader`, Security tokens/privileges, `ToolHelp`, `Diagnostics.Debug`, Console, Clipboard, `ShellExecuteW` &amp; TrayIcon, `HiDPI`, `RawInput` &amp; HotKeys, `XInput`, `WASAPI`, COM init, `D3D11`, `D3D12`, `DirectComposition`, `DXGI 1.4`, `OpenGL`/WGL, `DWM`, `GDI`, `WIC`) plus folded submodules `windows.registry`, `windows.services`, `windows.time`, `windows.version`, `windows.canvas`, and `windows.text`.
- **Layer 4 — Opt-in C shims &amp; `@c_fn` callbacks:** `windows_window` (overlapped, `HWND_MESSAGE`, DWM click-through overlays, custom `@c_fn` `WndProc`, queued `WindowEvent` routing via `register_events`/`poll_event`/`decode_event`), `windows_pickers` (`comdlg32` + COM `IFileOpenDialog`/`IFileSaveDialog`, zero callbacks), `windows_threading` (`Event`, `Mutex`, Thread Pool with `@c_fn` callbacks), and `windows_com_server` (Blood-authored `IUnknown` and `IFileDialogEvents` COM servers).
- **Not yet covered:** `ICoreWebView2*` projections (need external metadata not present in `vendor/win32json`), WinRT async/collections, WinUI 3, and Vulkan (`vk.xml`).

## Packages

### 4-Layer Library Architecture (7 packages)

| Package | Layer / Trust Boundary | Status | Description |
| --- | --- | --- | --- |
| [windows_core](packages/libs/core/readme.md) | Pure Blood (`0` FFI, `0` grants) | Ready | Distinct opaque handles, `BOOL`/`BOOLEAN`, `Guid`, `IUnknown`, `Error`/`Hresult`, `wide` codec, and `WideString`. |
| [windows_sys](packages/libs/sys/readme.md) | `allow_ffi: true` (`0` C, `0` callbacks) | Under construction | Auto-generated raw Win32 bindings and COM vtables (`47` modules / `281` funcs / `20` DLLs / `64` COM interfaces). |
| [windows](packages/libs/windows/readme.md) | `windows_sys` (`0` C, `0` callbacks) | Under construction | Safe idiomatic wrappers across `34` `Win32.*` modules plus `registry`, `services`, `time`, `version`, `canvas`, and `text`. |
| [windows_window](packages/libs/window/readme.md) | C shim + `3` `@c_fn` callbacks | Ready | Window registration, `HWND_MESSAGE`, overlapped &amp; DWM overlay windows, custom `WndProc`, queued `WindowEvent` routing. |
| [windows_pickers](packages/libs/pickers/readme.md) | C shim (`0` callbacks) | Ready | Open/Save common file dialogs (`comdlg32`) and COM `IFileOpenDialog` / `IFileSaveDialog`. |
| [windows_threading](packages/libs/threading/readme.md) | C shim + `1` `@c_fn` callback | Ready | Safe wrappers over Win32 `Event`, `Mutex`, and the Windows thread pool (`CreateThreadpool`). |
| [windows_com_server](packages/libs/com_server/readme.md) | C shim + `10` `@c_fn` callbacks | Ready | Opt-in Blood-authored COM servers (`IUnknown` and `IFileDialogEvents`). |

### Code generation and metadata

| Package / Tool | Status | Description |
| --- | --- | --- |
| [bindgen](packages/tools/bindgen/readme.md) | Ready | Generates `windows_sys`, `layout_tests.blood`, and Windows SDK `_Static_assert` checks from JSON metadata. |
| [vendor/win32json](vendor/win32json/) | Ready | Pinned Win32 JSON API metadata submodule. |

### Samples (3 packages)

| Package | Description |
| --- | --- |
| [win32_sample_basic](packages/samples/basic/src/main.blood) | Runnable sample printing OS version, UTC timestamp, PID, screen size, process count, resolved symbol, and desktop rect. |
| [win32_sample_pickers](packages/samples/pickers/src/main.blood) | Interactive sample demonstrating `OpenFileDialog` with `.txt` / `*.*` filters. |
| [win32_sample_demo](packages/samples/demo/src/main.blood) | Live smoke demo exercising OS version, Registry, DXGI, Direct2D, DirectWrite, SCM, ThreadPool, custom `WndProc`, and optional `--popup` `MessageBoxW`. |

## Prerequisites

- **OS:** Windows 10/11 or Windows Server (`x86_64`)
- **Blood:** `0.0.28`
- **LLVM:** `clang.exe` and `lld-link.exe` on `PATH` or in `C:\Program Files\LLVM\bin`
- **Metadata &amp; ABI verification:** Python 3.10+, MSVC x64, and Windows 10/11 SDK
