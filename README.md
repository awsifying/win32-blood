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
  <a href="#whats-included">What's Included</a> ·
  <a href="#packages">Packages</a> ·
  <a href="#prerequisites">Prerequisites</a>
</p>

</div>

---

`win32-blood` provides ABI-verified Windows API and COM bindings for Blood — covering windowing, Direct2D/DirectWrite, Direct3D 11/12, registry, networking, cryptography, audio, and system services.

Start with [windows](packages/libs/windows/readme.md) for safe idiomatic wrappers, use [windows_sys](packages/libs/sys/readme.md) for raw `Win32.*` bindings, or add new APIs with [bindgen](packages/tools/bindgen/readme.md).

## Highlights

| Feature | Details |
| --- | --- |
| **No guessed FFI** | Structs, constants, GUIDs, and COM vtables are generated from metadata so neither you nor your coding agent hits `0xC0000005` from guessed layouts. |
| **SDK-verified ABI** | `121` structs, `833` constants, `64` COM interfaces, and `430` functions across `25` DLLs checked against Windows SDK `windows.h` via MSVC x64. |
| **Direct Win32 &amp; COM** | Talks straight to Windows system DLLs with Blood's typed effects (`needs` / `fails`), including COM vtable dispatch and Win32 callbacks. |
| **Minimal permissions** | Core types require no FFI grants, standard wrappers require no callback permissions, and Win32 callbacks live only in opt-in packages. |

## Quick Start

Add the packages you need:

```sh
blood pkg add github:awsifying/win32-blood@v0.2.3 --name windows_core --path packages/libs/core
blood pkg add github:awsifying/win32-blood@v0.2.3 --name windows --path packages/libs/windows --allow-ffi
```

Then call Win32 APIs inside `provide` in `src/main.blood`:

```blood
namespace my_app

pub fn main() -> u8 fails { std.sys.IoError } {
    provide { std.sys.Host, windows_sys.Kernel32 } {
        let pid: u32 = windows.win32.system.threading.current_process_id()
        let now: windows.time.DateTime = windows.time.DateTime.now()
        std.sys.Stdio.write_out("PID: $pid\nUTC: $now\n")?
        0
    }
}
```

Build with `blood build my_app.main -o build\my_app.exe`.

## What's Included

> **Active development:** Ready to use today — every binding below compiles cleanly, passes Windows SDK x64 ABI verification, and is tested on live Windows (`27` VM + `91` native tests), while additional Win32 APIs continue to be added.

| Area | Ready to use |
| --- | --- |
| **3D Graphics &amp; GPU** | Direct3D 11 (`SwapChain`, HLSL `D3DCompile`, pipeline states), Direct3D 12, DXGI 1.4, DirectComposition, OpenGL / WGL |
| **2D, Text &amp; Imaging** | Direct2D (render targets, brushes, gradients, paths, layers, bitmaps), DirectWrite (`TextFormat`, `TextLayout`), WIC image decoding, GDI (`CreateDIBSection`, `GetDIBits`, `CreateBitmap`, `CreateFontW`, `DrawTextW`, `RedrawWindow`, `BitBlt`), DWM (`DwmGet/SetWindowAttribute`, colorization) |
| **Windowing &amp; UI** | Native windows (`overlapped`, `HWND_MESSAGE`), transparent click-through &amp; layered DWM overlays (`UpdateLayeredWindow`), timers (`SetTimer`/`KillTimer`), capture &amp; focus, DPI-aware window rect (`AdjustWindowRectExForDpi`), common controls &amp; subclassing (`InitCommonControlsEx`, `SetWindowSubclass`, `DefSubclassProc`), `SystemParametersInfoW`, WinEvent hooks (`SetWinEventHook`), monitors &amp; display modes (`GetMonitorInfoW`, `DEVMODEW`, `GetDpiForMonitor`, `GetSystemMetricsForDpi`), cursor info &amp; clip, queued input/resize events, custom `WndProc`, Open/Save &amp; folder dialogs (`comdlg32`, `SHBrowseForFolderW`, COM), Tray icons &amp; popup menus (`Shell_NotifyIconW`, `TrackPopupMenuEx`), `ShellExecuteW`/`ShellExecuteExW`, recycle bin &amp; file operations (`SHQueryRecycleBinW`, `SHFileOperationW`) |
| **Networking &amp; Security** | WinHTTP (system HTTPS/TLS), WinSock (TCP, UDP, DNS, non-blocking, `WSAPoll`), IP Helper (`GetBestInterface`), BCrypt CNG (RNG, SHA-256/512, HMAC, AES-GCM), DPAPI (`CryptProtectData`/`CryptUnprotectData`), Credential Manager (`CredReadW`/`CredWriteW`/`CredEnumerateW`/`CredDeleteW`), ACL/SID &amp; SDDL (`GetSecurityInfo`, `ConvertSidToStringSidW`), process tokens &amp; privileges |
| **System &amp; Storage** | OS version (`RtlGetVersion`), Time/`FILETIME`/`GetLocalTime`, Globalization (`MultiByteToWideChar`/`WideCharToMultiByte`), Power &amp; Awake (`GetSystemPowerStatus`, `SetThreadExecutionState`, `PowerCreateRequest`, `SetSuspendState`), Job Objects (`CreateJobObjectW`, limits), Process memory/handles/image path (`K32GetProcessMemoryInfo`, `GetProcessHandleCount`, `QueryFullProcessImageNameW`), Registry (`RegGetValueW`, `RegSetKeyValueW`, `RegDeleteKeyValueW`), Service Control Manager, Threading (`CreateThread`, SRW locks, `WaitForMultipleObjects`), dynamic DLL loading (`LoadLibraryExW`), ToolHelp, Memory/Heaps &amp; FileMapping, Pipes, Directories/Disks/Volumes/`DeviceIoControl` (`CreateDirectoryW`, `MulDiv`), Async I/O &amp; IOCP, Environment, Console (`AttachConsole`), Clipboard, Notification state (`SHQueryUserNotificationState`) |
| **Audio &amp; Input** | WASAPI audio, RawInput, global hotkeys, keyboard/mouse input, XInput controllers |
| **COM** | `IUnknown` client dispatch, `sret` struct returns, and opt-in Blood-authored COM servers |

**Planned / not yet covered:** WebView2 COM interfaces, WinRT async/collections, WinUI 3, and Vulkan.

## Packages

### Libraries

| Package | Status | Description |
| --- | --- | --- |
| [windows](packages/libs/windows/readme.md) | Ready (expanding) | Safe idiomatic wrappers for Win32 APIs, Registry, Services, Time, OS Version, Direct2D, and DirectWrite. |
| [windows_sys](packages/libs/sys/readme.md) | Ready (expanding) | Generated raw `Win32.*` bindings and COM vtables across `25` system DLLs. |
| [windows_core](packages/libs/core/readme.md) | Ready | Shared handles, `BOOL`/`BOOLEAN`, `Guid`, `IUnknown`, `Error`/`Hresult`, and UTF-16 helpers. |
| [windows_window](packages/libs/window/readme.md) | Ready | Window registration, overlapped and DWM overlay windows, custom `WndProc`, and queued window events. |
| [windows_pickers](packages/libs/pickers/readme.md) | Ready | Open/Save common file dialogs (`comdlg32`) and COM `IFileOpenDialog` / `IFileSaveDialog`. |
| [windows_threading](packages/libs/threading/readme.md) | Ready | Safe wrappers over Win32 `Event`, `Mutex`, and the Windows thread pool. |
| [windows_com_server](packages/libs/com_server/readme.md) | Ready | Opt-in helpers for authoring `IUnknown` and `IFileDialogEvents` COM objects in Blood. |

### Code generation and metadata

| Package / Tool | Status | Description |
| --- | --- | --- |
| [bindgen](packages/tools/bindgen/readme.md) | Ready | Generates `windows_sys`, layout tests, and Windows SDK `_Static_assert` checks from JSON metadata. |
| [vendor/win32json](vendor/win32json/) | Ready | Pinned Win32 JSON API metadata submodule. |

### Samples

| Package | Description |
| --- | --- |
| [win32_sample_basic](packages/samples/basic/src/main.blood) | Prints OS version, UTC timestamp, PID, screen size, process count, resolved symbol, and desktop rect. |
| [win32_sample_pickers](packages/samples/pickers/src/main.blood) | Interactive `OpenFileDialog` example with `.txt` / `*.*` filters. |
| [win32_sample_demo](packages/samples/demo/src/main.blood) | Smoke demo exercising OS version, Registry, DXGI, Direct2D, DirectWrite, SCM, ThreadPool, custom `WndProc`, and optional `--popup` `MessageBoxW`. |

## Prerequisites

- **OS:** Windows 10/11 or Windows Server (`x86_64`)
- **Blood:** `0.0.28`
- **LLVM:** `clang.exe` and `lld-link.exe` on `PATH` or in `C:\Program Files\LLVM\bin`
- **Metadata &amp; ABI verification:** Python 3.10+, MSVC x64, and Windows 10/11 SDK
