<div align="center">

<img src="assets/logo.jpg" alt="win32-blood" width="760">

<p><strong>SDK-verified Windows API &amp; COM bindings for the <a href="https://blood-lang.org">Blood</a> programming language (<code>x86_64</code>).</strong></p>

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
  <a href="#adding-apis">Adding APIs</a> ·
  <a href="#prerequisites">Prerequisites</a>
</p>

</div>

---

Blood ships `pkg/objc` and `pkg/jni`, but has no Windows SDK layer yet. Without a shared package, developers and coding agents end up writing one-off `.c` shims around `windows.h`, guessing `extern` structs and COM vtable offsets, or duplicating UTF-16 helpers per repo. `win32-blood` replaces that with metadata-generated Win32 and COM bindings checked against real Windows SDK headers (`windows.h`) via MSVC x64.

Start with [windows](packages/libs/windows/readme.md) for safe idiomatic wrappers (`42` modules), use [windows_sys](packages/libs/sys/readme.md) for raw `Win32.*` bindings, or add missing APIs with [bindgen](packages/tools/bindgen/readme.md).

## Why This Exists

| Approach | What happens |
| --- | --- |
| **One-off `.c` shim around `windows.h`** | Pulls C build glue and manual UTF-16/ABI maintenance into every repo, hides APIs from `blood map`, and bypasses Blood's typed `needs` / `fails` effects. |
| **Hand-rolled `extern` FFI** | Duplicates DLL declarations, flags, COM vtables, and struct layouts across projects — one wrong field offset means silent corruption or `0xC0000005`. |
| **Stock `pkg/ui` &amp; `pkg/*` only** | Covers cross-platform windows, `OverlayHud`, `IFileOpenDialog`, image decoding, and in-memory audio, but leaves out Registry writes, SCM, Job Objects, DPAPI/CredMan (`CredentialHost.Live` is `Unsupported` on Windows), tray icons, WinEvent hooks, WASAPI, WinHTTP/IOCP, Media Foundation, WinRT, and raw D3D11/12/DXGI. |
| **`win32-blood`** | `591` Win32 functions across `35` DLLs (`34` import libs), `135` `@repr(C)` structs, `885` constants, and `64` COM interfaces (`175` methods, `3` classes) across `64` `Win32.*` modules — split into **6 lightweight domain packages** (`3`–`10` libs each, with `/DELAYLOAD` on `gfx`/`media`) plus the backwards-compatible `windows_sys` umbrella. Generated from `win32json` with `///` docs and `_Static_assert`-checked against Windows SDK `windows.h` via MSVC x64. `windows_core`, `windows_sys*`, and `windows` have **0 lines of C**; C lives only in 4 opt-in packages (`418` lines total). |

## Quick Start

Add the packages you need:

```sh
blood pkg add github:awsifying/win32-blood@v0.3.0 --name windows_core --path packages/libs/core
blood pkg add github:awsifying/win32-blood@v0.3.0 --name windows --path packages/libs/windows --allow-ffi
```

Read the Windows Registry (`HKLM`) and current PID inside `provide`:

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

For a fuller runnable example, see [win32_sample_demo](packages/samples/demo/src/main.blood) (native window, Direct2D, DirectWrite, DXGI, Registry, SCM, ThreadPool, and custom `WndProc`).

Inspect APIs directly (for both you and coding agents):

```sh
blood map 'windows.*' --docs
blood map 'windows_sys.win32.graphics.direct3d11.*' --sig
```

## What Blood Doesn't Ship on Windows

Checked against `anomalyco/blood` (`dev`):

| Use case | Key `win32-blood` APIs | Gap in stock `pkg/ui` &amp; `pkg/*` |
| --- | --- | --- |
| **Shell utilities &amp; OS management** | `Shell_NotifyIconW`, `TrackPopupMenuEx`, `SHBrowseForFolderW`, `SHQueryRecycleBinW`, `RegSetKeyValueW` / `RegLoadAppKeyW`, Service Control Manager, Job Objects, `K32GetProcessMemoryInfo`, `QueryFullProcessImageNameW`, `SetThreadExecutionState`, `InitCommonControlsEx`, `SetWindowSubclass` / `RemoveWindowSubclass` | `pkg/ui.desktop` wraps `IFileOpenDialog`/`IFileSaveDialog`, URL open, reveal, and clipboard PNG/files — it does not expose tray icons, folder picker, recycle bin, registry writes/app hives, SCM, Job Objects, process memory/paths, sleep prevention, or Win32 subclassing. |
| **Secrets, IPC, live audio &amp; input** | DPAPI, Credential Manager, ACL/SID/SDDL, CryptoAPI (`Cert*`), CNG (`BCryptHash`), WinHTTP (`WinHttpSetTimeouts`), WinSock (`WSAPoll`, `WSASocketW`, `WSADuplicateSocketW`), IOCP &amp; overlapped pipes (`PeekNamedPipe`), WASAPI &amp; `ActivateAudioInterfaceAsync`, Media Foundation, `Avrt`, `WinMM`, RawInput, XInput, WinRT (`RoInitialize`, `HSTRING`) | `pkg/ui.desktop`'s `CredentialHost.Live` is macOS Keychain only (`Unsupported` on Windows), and `pkg/audio` is in-memory DSP/WAV without device output — `win32-blood` exposes Windows DPAPI/CredMan, OS TLS/cert chains, overlapped IPC, live audio/media, RawInput, XInput, and opt-in COM servers. |
| **System monitors, capture &amp; overlays** | `SetWinEventHook`, `UpdateLayeredWindow`, `DwmGetWindowAttribute`, `DwmFlush`, `DisplayConfig`, `GetDIBits`, `DXGI` `EnumAdapters`, `ToolHelp`, Direct2D &amp; DirectWrite | `pkg/ui` covers `OverlayHud`, `RegisterHotKey`, `SetWindowDisplayAffinity`, and DPI — `win32-blood` adds WinEvent hooks, per-pixel layered bitmaps, DWM flush/queries, `DisplayConfig`, `GetDIBits`, GPU/process enumeration, and raw Direct2D/DirectWrite. |
| **Custom GPU renderers &amp; shaders** | Direct3D 11/12, DXGI 1.4, `compile_hlsl` (`D3DCompile`), DirectComposition (`CreateDevice2`), OpenGL/WGL | `pkg/ui` keeps D3D12 private inside its C host and `pkg/shader` is CPU/WGSL — no raw D3D11/D3D12 devices, swap chains, HLSL pipelines, float MRTs, OpenGL, or DirectComposition. |

## What's Included

Every binding below is generated by `bindgen` with `///` doc comments, passes Windows SDK x64 ABI verification (`135` structs, `885` constants, `96` COM vtbl slots, `11` GUIDs, `51` DLL exports), and runs under Windows CI (`27` VM + `101` native tests).

| Area | Highlights |
| --- | --- |
| **3D Graphics &amp; GPU** | Direct3D 11 (`SwapChain`, `D3DCompile`, pipeline states, WinRT interop), Direct3D 12, DXGI 1.4, DirectComposition (`CreateDevice2`), OpenGL / WGL |
| **2D, Text &amp; Imaging** | Direct2D, DirectWrite, WIC image decoding, GDI (`DIB`, fonts, `DrawTextW`, `BitBlt`), DWM (`DwmFlush`, window attributes) |
| **Windowing &amp; UI** | Overlapped, frameless (`WM_NC*` / `NCCALCSIZE_PARAMS`), and `HWND_MESSAGE` windows; click-through layered DWM overlays; custom `WndProc`; WinEvent hooks; tray icons; `DisplayConfig`; IME; pen/touch pointers; COM file/folder dialogs; drag-and-drop; per-monitor DPI |
| **Networking &amp; Security** | WinHTTP (`WinHttpSetTimeouts`, OS TLS), WinSock (`WSAPoll`, `WSASocketW`, `WSADuplicateSocketW`, `getnameinfo`/`getpeername`), IP Helper (`GetAdaptersAddresses`), BCrypt CNG (`BCryptHash`), CryptoAPI (`Cert*` stores &amp; chains), DPAPI, Credential Manager, ACL/SID/SDDL |
| **System &amp; Storage** | Registry (`RegLoadAppKeyW`), SCM, Job Objects, async I/O &amp; IOCP, overlapped pipes (`PeekNamedPipe`), symlinks/hardlinks, process/env/console/resources/time zones, threading (`Avrt`, `InitOnceExecuteOnce`), power/awake, clipboard, globalization |
| **Media, Audio &amp; WinRT** | Media Foundation (`MFPlat`, `MFReadWrite`), WASAPI &amp; `ActivateAudioInterfaceAsync`, `WinMM` timers, `OleAut32` (`BSTR`), RawInput, global hotkeys, keyboard/mouse input, XInput, WinRT (`RoInitialize`, `HSTRING`) |
| **COM** | `IUnknown` client dispatch, `IStream`/`CreateStreamOnHGlobal`, `sret` struct returns, and opt-in Blood-authored COM servers |

<details>
<summary>Full v0.3.0 API highlights</summary>

- **3D Graphics &amp; GPU:** Direct3D 11 (`D3D11CreateDevice`, `D3D11CreateDeviceAndSwapChain`, `D3DCompile`, buffers/textures/views/states, `CreateDirect3D11DeviceFromDXGIDevice`), Direct3D 12, DXGI 1.4, DirectComposition (`DCompositionCreateDevice2`), OpenGL / WGL
- **2D, Text &amp; Imaging:** Direct2D (render targets, brushes, gradients, paths, layers, bitmaps, `PushAxisAlignedClip`), DirectWrite (`TextFormat`, `TextLayout`, `GetMetrics`), WIC image decoding, GDI (`CreateDIBSection`, `GetDIBits`, `CreateBitmap`, `CreateFontW`, `DrawTextW`, `RedrawWindow`, `BitBlt`), DWM (`DwmGet/SetWindowAttribute`, `DwmFlush`, colorization, `DWMWCP_ROUND`)
- **Windowing &amp; UI:** Native windows (`overlapped`, `HWND_MESSAGE`), frameless chrome (`NCCALCSIZE_PARAMS`, `WM_NC*`/`HT*`/`SM_*`), transparent click-through &amp; layered DWM overlays (`UpdateLayeredWindow`), timers, capture &amp; focus, DPI-aware rects (`AdjustWindowRectExForDpi`), common controls &amp; subclassing (`InitCommonControlsEx`, `SetWindowSubclass`, `RemoveWindowSubclass`), `SystemParametersInfoW`, `SetWinEventHook`, `DisplayConfig` (`GetDisplayConfigBufferSizes`, `QueryDisplayConfig`, `DisplayConfigGetDeviceInfo`), monitors &amp; `DEVMODEW`, IME (`ImmGetContext`, `ImmSetCompositionWindow`, `ImmSetCandidateWindow`), pen/touch pointers (`GetPointerType`, `GetPointerPenInfo`, `GetPointerTouchInfo`), drag-and-drop (`RegisterDragDrop`, `RevokeDragDrop`, `DragQueryFileW`), `CommandLineToArgvW`, `IsUserAnAdmin`, `AssocIsDangerous`, `SHCreateMemStream`, Open/Save &amp; folder dialogs (`comdlg32`, `SHBrowseForFolderW`, COM), tray icons &amp; popup menus (`Shell_NotifyIconW`, `TrackPopupMenuEx`), `ShellExecuteW`/`ShellExecuteExW`, recycle bin &amp; file ops (`SHQueryRecycleBinW`, `SHFileOperationW`)
- **Networking &amp; Security:** WinHTTP (`WinHttpSetTimeouts`, OS HTTPS/TLS), WinSock (TCP/UDP/DNS, `WSAPoll`, `WSASocketW`, `WSADuplicateSocketW`, `getnameinfo`, `getpeername`, `shutdown`), IP Helper (`GetAdaptersAddresses`, `GetBestInterface`), BCrypt CNG (RNG, `BCryptHash`, SHA-256/512, HMAC, AES-GCM), CryptoAPI (`CertOpenStore`, `CertCloseStore`, `CertAddEncodedCertificateToStore`, `CertCreateCertificateContext`, `CertGetCertificateChain`), DPAPI (`CryptProtectData`/`CryptUnprotectData`), Credential Manager, ACL/SID/SDDL, process tokens &amp; privileges
- **System &amp; Storage:** `RtlGetVersion`, time &amp; dynamic time zones (`GetDynamicTimeZoneInformation`), globalization (`MultiByteToWideChar`/`WideCharToMultiByte`), power/awake, Job Objects, process memory/handles/image paths, `InitializeProcThreadAttributeList` / `UpdateProcThreadAttribute`, Registry (`RegGetValueW`, `RegSetKeyValueW`, `RegDeleteKeyValueW`, `RegLoadAppKeyW`), SCM, threading (`CreateThread`, SRW locks, `InitOnceExecuteOnce`, `WaitForMultipleObjects`), dynamic DLL loading (`LoadLibraryExW`), ToolHelp, memory/heaps/`GlobalMemoryStatusEx`, file mapping, overlapped pipes (`PeekNamedPipe`, `FILE_FLAG_OVERLAPPED`, `ERROR_IO_PENDING`), hardlinks/symlinks (`CreateHardLinkW`, `CreateSymbolicLinkW`), `GetFileAttributesExW`, `GetFinalPathNameByHandleW`, `CopyFileW`, `RemoveDirectoryW`, `GetTempPathW`, `GetSystemDirectoryW`, `GetComputerNameW`, `GetCommandLineW`, `GetEnvironmentStringsW`, resources (`FindResourceW`/`LoadResource`/`LockResource`), `DeviceIoControl`, IOCP, console (`AttachConsole`), clipboard
- **Media, Audio &amp; WinRT:** Media Foundation (`MFStartup`/`MFShutdown`, `MFCreateAttributes`, `MFCreateDXGIDeviceManager`, `MFCreateDXGISurfaceBuffer`, `MFCreateMediaType`, `MFCreateSample`, `MFCreateSinkWriterFromURL`, `MFCreateSourceReaderFromURL`), WASAPI &amp; `ActivateAudioInterfaceAsync`, `AvSetMmThreadCharacteristicsW` (`avrt`), `timeBeginPeriod`/`timeEndPeriod` (`winmm`), `SysAllocString`/`SysFreeString` (`oleaut32`), `RoInitialize`/`RoGetActivationFactory`/`WindowsCreateString`/`WindowsDeleteString`, RawInput, global hotkeys, keyboard/mouse input, XInput
- **COM:** `IUnknown` client dispatch, `CreateStreamOnHGlobal`, `sret` struct returns, and opt-in Blood-authored COM servers

</details>

### Known limitations

- **`xinput.lib` linker warning:** Windows SDK `10.0.26100.0` (`xinput.lib` and `xinput9_1_0.lib`) exports `DllMain`, so `lld-link` emits known `skipping imported DllMain symbol` warnings whenever XInput is linked (`windows_sys` umbrella or `windows_sys_media`). Use `windows_sys_core`/`ui`/`gfx`/`net`/`crypto` to avoid pulling XInput in.
- **Blood version:** Targets Blood `0.0.28` (older `0.0.26`/`0.0.27` toolchains fail on `ComVtbl` call sites needing an outer `provide { std.Unsafe }`).
- **Not yet covered:** WebView2 COM interfaces, WinRT async/collections, WinUI 3, and Vulkan.

## Visual Proof

Built in Blood to confirm raw Win32, COM vtable dispatch, DWM compositing, and multi-pass GPU pipelines hold up under real workloads.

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

| Package | C lines | Description |
| --- | :---: | --- |
| [windows](packages/libs/windows/readme.md) | `0` | Safe idiomatic wrappers (`42` modules) for Win32 APIs, Registry, Services, Time, OS Version, Direct2D, and DirectWrite. |
| [windows_sys](packages/libs/sys/readme.md) | `0` | Backwards-compatible umbrella of raw `Win32.*` bindings and COM vtables across all `35` system DLLs (`34` libs). |
| [windows_sys_core](packages/libs/sys_core/readme.md) | `0` | Lightweight core (`25` mods, `246` fns, `6` libs): Foundation, FileSystem, Registry, SCM, Threading, Timers, Pipes, Security/ACL. |
| [windows_sys_crypto](packages/libs/sys_crypto/readme.md) | `0` | Cryptography &amp; Credentials (`2` mods, `30` fns, `3` libs): BCrypt CNG, CryptoAPI `Cert*`, DPAPI, CredMan. |
| [windows_sys_net](packages/libs/sys_net/readme.md) | `0` | Networking (`3` mods, `43` fns, `3` libs): WinSock2, WinHTTP, IP Helper. |
| [windows_sys_ui](packages/libs/sys_ui/readme.md) | `0` | Desktop UI (`15` mods, `213` fns, `7` COM, `10` libs): User32, GDI, DWM, Shell, ComCtl32, ComDlg32, IME, Shlwapi, OLE/COM. |
| [windows_sys_gfx](packages/libs/sys_gfx/readme.md) | `0` | Graphics (`14` mods, `29` fns, `52` COM, `10` libs, `7` `/DELAYLOAD`): D3D11/12, D2D1, DWrite, DComp, DXGI, WIC, OpenGL, DisplayConfig. |
| [windows_sys_media](packages/libs/sys_media/readme.md) | `0` | Media &amp; Input (`5` mods, `30` fns, `5` COM, `6` libs, `3` `/DELAYLOAD`): Media Foundation, WASAPI, WinMM (`waveOut*`), WinRT, XInput. |
| [windows_core](packages/libs/core/readme.md) | `0` | Pure Blood handles (`handles_gen.blood` for auto-detected handles like `Hwaveout`), `BOOL`/`BOOLEAN`, `Guid`, `IUnknown`, `Error`/`Hresult`, and UTF-16 helpers (`caps: []`). |
| [windows_window](packages/libs/window/readme.md) | `116` | Opt-in window registration, overlapped and DWM overlay windows, custom `WndProc`, and queued events. |
| [windows_pickers](packages/libs/pickers/readme.md) | `91` | Opt-in Open/Save common file dialogs (`comdlg32`) and COM `IFileOpenDialog` / `IFileSaveDialog`. |
| [windows_threading](packages/libs/threading/readme.md) | `25` | Opt-in wrappers over Win32 `Event`, `Mutex`, and thread pool callbacks. |
| [windows_com_server](packages/libs/com_server/readme.md) | `186` | Opt-in helpers for authoring `IUnknown` and `IFileDialogEvents` COM objects in Blood. |

### Code generation and metadata

| Package / Tool | Description |
| --- | --- |
| [bindgen](packages/tools/bindgen/readme.md) | Metadata-driven generator (`generate`, `check`, `add`) producing `windows_sys`, layout tests, and Windows SDK `_Static_assert` checks. |
| [vendor/win32json](vendor/win32json/) | Pinned Win32 JSON API metadata submodule. |

### Samples

| Package | Description |
| --- | --- |
| [win32_sample_basic](packages/samples/basic/src/main.blood) | Prints OS version, UTC timestamp, PID, screen size, process count, resolved symbol, and desktop rect. |
| [win32_sample_pickers](packages/samples/pickers/src/main.blood) | Interactive `OpenFileDialog` example with `.txt` / `*.*` filters. |
| [win32_sample_demo](packages/samples/demo/src/main.blood) | Smoke demo exercising OS version, Registry, DXGI, Direct2D, DirectWrite, SCM, ThreadPool, custom `WndProc`, and optional `--popup` `MessageBoxW`. |

## Adding APIs

`gen_win32.py` resolves DLL names, import libraries, enum bases, callbacks, opaque struct pointers, and new Win32 handles straight from `vendor/win32json`:

```powershell
# Look up symbols in win32json, update manifest.json, and regenerate
python packages/tools/bindgen/gen_win32.py add WTSQuerySessionInformationW --with-structs

# Preview changes without modifying files
python packages/tools/bindgen/gen_win32.py add WTSQuerySessionInformationW --dry-run

# Verify everything (drift, unit tests, MSVC SDK ABI, Blood check/lint/tests)
pwsh -File scripts/verify.ps1
```

Missing an API? Open an issue with the DLL and function name, or submit a PR after running `scripts/verify.ps1`.

## Prerequisites

- **OS:** Windows 10/11 or Windows Server (`x86_64`)
- **Blood:** `0.0.28`
- **LLVM:** `clang.exe` and `lld-link.exe` on `PATH` or in `C:\Program Files\LLVM\bin`
- **Metadata &amp; ABI verification:** Python 3.10+, MSVC x64, and Windows 10/11 SDK
