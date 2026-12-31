<div align="center">

<img src="assets/logo.jpg" alt="win32-blood" width="760">

<p><strong>Native Windows API &amp; COM bindings for the <a href="https://blood-lang.org">Blood</a> programming language (<code>x86_64</code>).</strong></p>

<p>
  <a href=".github/workflows/ci.yml"><img src="https://github.com/awsifying/win32-blood/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/Blood-0.0.28-D91E36?style=flat" alt="Blood 0.0.28">
  <img src="https://img.shields.io/badge/Platform-Windows%20x64-0078D6?style=flat" alt="Windows x64">
  <img src="https://img.shields.io/badge/ABI-Windows%20SDK%20Verified-2EA043?style=flat" alt="ABI Verified">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-555555?style=flat" alt="MIT License"></a>
</p>

<p>
  <a href="#why-this-exists">Why This Exists</a> ·
  <a href="#quick-start">Quick Start</a> ·
  <a href="#what-blood-doesnt-ship-on-windows">What Blood Doesn't Ship</a> ·
  <a href="#whats-included">What's Included</a> ·
  <a href="#visual-proof">Visual Proof</a> ·
  <a href="#packages">Packages</a> ·
  <a href="#prerequisites">Prerequisites</a>
</p>

</div>

---

Blood ships `pkg/objc` and `pkg/jni`, but has no Windows system SDK layer yet. Without a shared package, coding agents and developers typically fall back to ad-hoc workarounds: writing a one-off `.c` shim around `windows.h`, hand-rolling `extern` structs and magic flags, duplicating COM vtables and UTF-16 helpers per project, or hitting `Unsupported` walls in cross-platform packages. `win32-blood` replaces those with ABI-verified Win32 and COM bindings.

Start with [windows](packages/libs/windows/readme.md) for safe idiomatic wrappers, use [windows_sys](packages/libs/sys/readme.md) for raw `Win32.*` bindings, or add missing APIs with [bindgen](packages/tools/bindgen/readme.md).

## Why This Exists

| Approach | What happens |
| --- | --- |
| **Writing a `.c` shim around `windows.h`** | A common shortcut agents generate to get a Win32 call working quickly. It drags C build glue and manual ABI/UTF-16 maintenance into every repo, hides APIs from `blood map`, and bypasses Blood's typed `needs` / `fails` effects. |
| **Hand-rolling `extern` FFI** | Agents rewrite DLL declarations, constants, COM vtables, UTF-16 conversions, and struct layouts per project — one wrong field offset causes silent memory corruption or `0xC0000005`. |
| **Staying on stock `pkg/ui` &amp; `pkg/*`** | Covers cross-platform windows, `OverlayHud`, `IFileOpenDialog`, image decoding, and in-memory audio, but leaves out Registry writes, SCM, Job Objects, DPAPI/CredMan (`CredentialHost.Live` returns `Unsupported` on Windows), tray icons, WinEvent hooks, WASAPI, WinHTTP/IOCP, and raw D3D11/12/DXGI. |
| **`win32-blood`** | `553` functions across `35` DLLs, `132` `@repr(C)` structs, `885` constants, and `64` COM interfaces generated from `win32json` and `_Static_assert`-checked against Windows SDK `windows.h` via MSVC x64. `windows_core`, `windows_sys`, and `windows` have **0 lines of C**; C only lives in 4 opt-in packages (`418` lines total) for callbacks, `OPENFILENAMEW`, and COM servers. Every API is typed with `needs` / `fails` and visible in `blood map`. |

## Quick Start

Add the packages you need:

```sh
blood pkg add github:awsifying/win32-blood@v0.3.0 --name windows_core --path packages/libs/core
blood pkg add github:awsifying/win32-blood@v0.3.0 --name windows --path packages/libs/windows --allow-ffi
```

Read the Windows Registry (`HKLM`) and current PID inside `provide` — something stock Blood (`std` / `pkg/*`) doesn't expose:

```blood
namespace my_app

pub fn main() -> u8 fails { std.sys.IoError, std.Malformed, windows_core.Error } {
    provide { std.sys.Host, windows_sys.Kernel32, windows_sys.Advapi32 } {
        let pid: u32 = windows.win32.system.threading.current_process_id()
        let key: windows.registry.Key = windows.registry.local_machine().open(
            "HARDWARE\\DESCRIPTION\\System\\CentralProcessor\\0",
        )?
        let cpu: str = key.get_string("ProcessorNameString")?
        key.close()?
        std.sys.Stdio.write_out("PID: $pid\nCPU: $cpu\n")?
        0
    }
}
```

Build with `blood build my_app.main -o build\my_app.exe`.

For a richer runnable sample in this repo, see [win32_sample_demo](packages/samples/demo/src/main.blood) (native window, Direct2D, DirectWrite, DXGI, Registry, SCM, ThreadPool, and custom `WndProc`).

To inspect available APIs directly (handy for both you and coding agents):

```sh
blood map 'windows.*' --docs
blood map 'windows_sys.win32.graphics.direct3d11.*' --sig
```

> **Missing an API for your Windows app?** Open an issue with the DLL and function name — new bindings are generated from `win32json` and `_Static_assert`-verified against MSVC x64 `windows.h`.

## What Blood Doesn't Ship on Windows

Verified against `anomalyco/blood` (`dev`): stock `pkg/*` already covers parts of desktop apps; this table separates what Blood provides from the OS layers that require `win32-blood`.

| Use case | Key `win32-blood` APIs | What `pkg/ui` &amp; `pkg/*` don't expose |
| --- | --- | --- |
| **Native shell utilities &amp; OS management** | `Shell_NotifyIconW`, `TrackPopupMenuEx`, `SHBrowseForFolderW`, `SHQueryRecycleBinW`, `RegSetKeyValueW` / `RegDeleteKeyValueW`, Service Control Manager, Job Objects, `K32GetProcessMemoryInfo`, `QueryFullProcessImageNameW`, `SetThreadExecutionState`, `InitCommonControlsEx` / `SetWindowSubclass` | `pkg/ui.desktop` already wraps `IFileOpenDialog`/`IFileSaveDialog`, URL open, reveal, and clipboard PNG/files — it does not expose tray icons, folder picker, recycle bin, registry writes, SCM, Job Objects, process memory/paths, sleep prevention, or Win32 subclassing. |
| **Windows secrets, IPC, live audio &amp; input** | DPAPI (`CryptProtectData` / `CryptUnprotectData`), Credential Manager (`CredReadW` / `CredWriteW`), ACL/SID/SDDL, WinHTTP (OS TLS), WinSock + `WSAPoll`, IOCP / async I/O, BCrypt CNG, WASAPI, RawInput, XInput | `pkg/ui.desktop`'s `CredentialHost.Live` is macOS Keychain only (`Unsupported` on Windows), and `pkg/audio` is in-memory DSP/WAV without device output — `win32-blood` exposes native Windows DPAPI/CredMan, OS TLS/IOCP, live WASAPI audio, RawInput, XInput, and opt-in COM servers. |
| **System monitors, capture &amp; custom overlays** | `SetWinEventHook`, `UpdateLayeredWindow`, `DwmGetWindowAttribute`, `GetDIBits`, `DXGI` `EnumAdapters`, `ToolHelp` (`CreateToolhelp32Snapshot`), Direct2D &amp; DirectWrite | `pkg/ui` already covers `OverlayHud` (`WS_EX_LAYERED`, `WS_EX_TRANSPARENT`, `WS_EX_TOPMOST`), `RegisterHotKey`, `SetWindowDisplayAffinity`, and DPI — `win32-blood` adds global WinEvent hooks, per-pixel layered bitmaps, DWM queries, `GetDIBits`, GPU/process enumeration, and raw Direct2D/DirectWrite. |
| **Custom GPU renderers &amp; shaders** | Direct3D 11/12, DXGI 1.4, `compile_hlsl` (`D3DCompile`), DirectComposition, OpenGL/WGL | `pkg/ui` keeps D3D12 private inside its C host and `pkg/shader` is CPU/WGSL — no raw D3D11/D3D12 devices, swap chains, HLSL pipelines, float MRTs, OpenGL, or DirectComposition. |

## What's Included

> **Active development:** Ready to use today — every binding below compiles cleanly, passes Windows SDK x64 ABI verification, and is tested on live Windows (`27` VM + `94` native tests), while additional Win32 APIs continue to be added.

| Area | Highlights |
| --- | --- |
| **3D Graphics &amp; GPU** | Direct3D 11 (`SwapChain`, `D3DCompile`, pipeline states, WinRT interop), Direct3D 12, DXGI 1.4, DirectComposition (`CreateDevice2`), OpenGL / WGL |
| **2D, Text &amp; Imaging** | Direct2D, DirectWrite, WIC image decoding, GDI (`DIB`, fonts, `DrawTextW`, `BitBlt`), DWM (`DwmFlush`, window attributes) |
| **Windowing &amp; UI** | Overlapped &amp; `HWND_MESSAGE` windows, click-through layered DWM overlays, custom `WndProc`, WinEvent hooks, tray icons, `DisplayConfig`, IME, pointer input, COM file/folder dialogs, drag-and-drop, per-monitor DPI |
| **Networking &amp; Security** | WinHTTP (`WinHttpSetTimeouts`, system HTTPS/TLS), WinSock (`WSAPoll`, `WSASocketW`, `getnameinfo`/`getpeername`, TCP/UDP/DNS), IP Helper (`GetAdaptersAddresses`), BCrypt CNG (`BCryptHash`), CryptoAPI (`Cert*`), DPAPI, Credential Manager, ACL/SID/SDDL |
| **System &amp; Storage** | Registry (`RegLoadAppKeyW`), Service Control Manager, Job Objects, async I/O &amp; IOCP, overlapped pipes (`PeekNamedPipe`), symlinks/hardlinks, process/env/console/resources/time zones, threading (`Avrt`, `InitOnce`), power/awake, clipboard, globalization |
| **Media, Audio &amp; WinRT** | Media Foundation (`MFPlat`, `MFReadWrite`), WASAPI &amp; `ActivateAudioInterfaceAsync`, `WinMM` timers, `OleAut32` (`BSTR`), RawInput, global hotkeys, keyboard/mouse input, XInput, WinRT (`RoInitialize`, `HSTRING`) |
| **COM** | `IUnknown` client dispatch, `IStream`/`CreateStreamOnHGlobal`, `sret` struct returns, and opt-in Blood-authored COM servers |

<details>
<summary>Full API breakdown</summary>

- **3D Graphics &amp; GPU:** Direct3D 11 (`SwapChain`, HLSL `D3DCompile`, pipeline states), Direct3D 12, DXGI 1.4, DirectComposition, OpenGL / WGL
- **2D, Text &amp; Imaging:** Direct2D (render targets, brushes, gradients, paths, layers, bitmaps), DirectWrite (`TextFormat`, `TextLayout`), WIC image decoding, GDI (`CreateDIBSection`, `GetDIBits`, `CreateBitmap`, `CreateFontW`, `DrawTextW`, `RedrawWindow`, `BitBlt`), DWM (`DwmGet/SetWindowAttribute`, colorization)
- **Windowing &amp; UI:** Native windows (`overlapped`, `HWND_MESSAGE`), transparent click-through &amp; layered DWM overlays (`UpdateLayeredWindow`), timers (`SetTimer`/`KillTimer`), capture &amp; focus, DPI-aware window rect (`AdjustWindowRectExForDpi`), common controls &amp; subclassing (`InitCommonControlsEx`, `SetWindowSubclass`, `DefSubclassProc`), `SystemParametersInfoW`, WinEvent hooks (`SetWinEventHook`), monitors &amp; display modes (`GetMonitorInfoW`, `DEVMODEW`, `GetDpiForMonitor`, `GetSystemMetricsForDpi`), cursor info &amp; clip, queued input/resize events, custom `WndProc`, Open/Save &amp; folder dialogs (`comdlg32`, `SHBrowseForFolderW`, COM), Tray icons &amp; popup menus (`Shell_NotifyIconW`, `TrackPopupMenuEx`), `ShellExecuteW`/`ShellExecuteExW`, recycle bin &amp; file operations (`SHQueryRecycleBinW`, `SHFileOperationW`)
- **Networking &amp; Security:** WinHTTP (system HTTPS/TLS), WinSock (TCP, UDP, DNS, non-blocking, `WSAPoll`), IP Helper (`GetBestInterface`), BCrypt CNG (RNG, SHA-256/512, HMAC, AES-GCM), DPAPI (`CryptProtectData`/`CryptUnprotectData`), Credential Manager (`CredReadW`/`CredWriteW`/`CredEnumerateW`/`CredDeleteW`), ACL/SID &amp; SDDL (`GetSecurityInfo`, `ConvertSidToStringSidW`), process tokens &amp; privileges
- **System &amp; Storage:** OS version (`RtlGetVersion`), Time/`FILETIME`/`GetLocalTime`, Globalization (`MultiByteToWideChar`/`WideCharToMultiByte`), Power &amp; Awake (`GetSystemPowerStatus`, `SetThreadExecutionState`, `PowerCreateRequest`, `SetSuspendState`), Job Objects (`CreateJobObjectW`, limits), Process memory/handles/image path (`K32GetProcessMemoryInfo`, `GetProcessHandleCount`, `QueryFullProcessImageNameW`), Registry (`RegGetValueW`, `RegSetKeyValueW`, `RegDeleteKeyValueW`), Service Control Manager, Threading (`CreateThread`, SRW locks, `WaitForMultipleObjects`), dynamic DLL loading (`LoadLibraryExW`), ToolHelp, Memory/Heaps &amp; FileMapping, Pipes, Directories/Disks/Volumes/`DeviceIoControl` (`CreateDirectoryW`, `MulDiv`), Async I/O &amp; IOCP, Environment, Console (`AttachConsole`), Clipboard, Notification state (`SHQueryUserNotificationState`)
- **Audio &amp; Input:** WASAPI audio, RawInput, global hotkeys, keyboard/mouse input, XInput controllers
- **COM:** `IUnknown` client dispatch, `sret` struct returns, and opt-in Blood-authored COM servers

</details>

**Planned / not yet covered:** WebView2 COM interfaces, WinRT async/collections, WinUI 3, and Vulkan.

## Visual Proof

Stress tests built purely in Blood to confirm that raw Win32, COM vtable dispatch, DWM compositing, and multi-pass GPU pipelines hold up under real workloads.

### Transparent Click-Through OSD Overlay + D3D11 Scene

<div align="center">
  <img src="assets/raymarch_osd.gif" alt="D3D11 SDF raymarcher with transparent Direct2D/DirectWrite OSD overlay" width="720">
  <p><em>Two separate Blood executables composited live via DWM — a click-through Direct2D/DirectWrite overlay showing FPS, frametime graph, DXGI GPU name, and OS process count over a fullscreen HLSL SDF raymarcher.</em></p>
</div>

- **APIs exercised:** `Window.create_overlay` (`WS_EX_LAYERED`, `WS_EX_TRANSPARENT`, `WS_EX_TOPMOST`), `extend_frame_sheet_of_glass` (`DwmExtendFrameIntoClientArea`), `windows.canvas` (Direct2D), `windows.text` (DirectWrite), `DXGI` `enum_adapter` / `adapter_description`, `ToolHelp` `list_processes`, `D3D11` + `D3DCompile`, `performance_counter`.

### 12-Pass HDR Render Pipeline (Direct3D 11)

<div align="center">
  <img src="assets/gargantua.gif" alt="Real-time Interstellar-inspired black hole rendered in Blood with D3D11" width="720">
  <p><em>Interstellar-inspired Gargantua — 12 HDR passes with float render targets and runtime HLSL compilation at <code>~59 FPS</code> (<code>1582×853</code>).</em></p>
</div>

- **APIs exercised:** `create_device_and_swap_chain`, `compile_hlsl` (`vs_5_0`/`ps_5_0`), `DXGI_FORMAT_R32G32B32A32_FLOAT` targets &amp; SRVs, `create_sampler_state`, dynamic constant buffers, `DWMWA_USE_IMMERSIVE_DARK_MODE`, `set_per_monitor_v2_dpi_awareness`.

## Packages

### Libraries

| Package | Status | Description |
| --- | --- | --- |
| [windows](packages/libs/windows/readme.md) | Ready (expanding) | Safe idiomatic wrappers for Win32 APIs, Registry, Services, Time, OS Version, Direct2D, and DirectWrite. |
| [windows_sys](packages/libs/sys/readme.md) | Ready (expanding) | Generated raw `Win32.*` bindings and COM vtables across `35` system DLLs. |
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
