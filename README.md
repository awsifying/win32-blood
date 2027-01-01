<div align="center">

<img src="assets/logo.jpg" alt="win32-blood" width="760">

<p><strong>SDK-verified Windows API &amp; COM bindings for <a href="https://blood-lang.org">Blood</a> (<code>x86_64</code>) — zero C in core, modular packages, real ABI checks.</strong></p>

<p>
  <a href=".github/workflows/ci.yml"><img src="https://github.com/awsifying/win32-blood/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/Blood-0.0.28-D91E36?style=flat" alt="Blood 0.0.28">
  <img src="https://img.shields.io/badge/Platform-Windows%20x64-0078D6?style=flat" alt="Windows x64">
  <img src="https://img.shields.io/badge/ABI-Windows%20SDK%20Verified-2EA043?style=flat" alt="ABI Verified">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-555555?style=flat" alt="MIT License"></a>
</p>

<p>
  <a href="#quick-start">Quick Start</a> ·
  <a href="#visual-proof">Demos</a> ·
  <a href="#coverage">Coverage</a> ·
  <a href="#packages">Packages</a> ·
  <a href="#adding-apis">Adding APIs</a>
</p>

</div>

---

Blood ships `pkg/objc` and `pkg/jni`, but has no Windows SDK layer yet. `win32-blood` gives you metadata-generated Win32 &amp; COM bindings `_Static_assert`-checked against real `windows.h` via MSVC x64: **`689` functions across `41` DLLs (`40` import libs), `186` `@repr(C)` structs, `1197` constants, and `64` COM interfaces (`175` methods, `3` classes)** across **6 lightweight domain packages** (`3`–`11` libs each, `/DELAYLOAD` on `gfx`/`media`) — with **0 lines of C** in `windows_core`, `windows_sys*`, and `windows`.

| Approach | Trade-off |
| --- | --- |
| **One-off `.c` shims** | C build glue per repo, manual UTF-16/ABI maintenance, hidden from `blood map` and `needs`/`fails` effects. |
| **Hand-rolled `extern` FFI** | Duplicated declarations and COM vtables — one wrong field offset means silent corruption or `0xC0000005`. |
| **Stock `pkg/ui` &amp; `pkg/*` only** | Leaves out Registry writes, SCM, Job Objects, DPAPI/CredMan (`CredentialHost.Live` is `Unsupported` on Windows), tray icons, WinEvent hooks, WASAPI, WinHTTP/IOCP, Media Foundation, WinRT, and raw D3D11/12/DXGI. |
| **`win32-blood`** | Generated from `win32json` with `///` docs, verified against Windows SDK `windows.h` (`186` structs, `1197` constants, `96` COM vtbl slots, `11` GUIDs, `144` DLL exports), and tested in Windows CI (`28` VM + `107` native tests). |

## Quick Start

```sh
blood pkg add github:awsifying/win32-blood@v0.4.3 --name windows_core --path packages/libs/core
blood pkg add github:awsifying/win32-blood@v0.4.3 --name windows --path packages/libs/windows --allow-ffi
```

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

Build with `blood build my_app.main -o build\my_app.exe`. Inspect APIs (for you and coding agents):

```sh
blood map 'windows.*' --docs
blood map 'windows_sys.win32.graphics.direct3d11.*' --sig
```

## Visual Proof

Real Blood executables exercising raw Win32, COM vtable dispatch, DWM compositing, and multi-pass D3D11 pipelines:

### Click-Through Direct2D/DirectWrite Overlay + D3D11 Scene

<div align="center">
  <img src="assets/raymarch_osd.gif" alt="D3D11 SDF raymarcher with transparent Direct2D/DirectWrite OSD overlay" width="720">
  <p><em>Two Blood executables composited via DWM — a transparent click-through OSD (FPS, frametime graph, DXGI GPU name, process count) over an HLSL SDF raymarcher.</em></p>
</div>

### 12-Pass HDR Black Hole (Direct3D 11)

<div align="center">
  <img src="assets/gargantua.gif" alt="Real-time Interstellar-inspired black hole rendered in Blood with D3D11" width="720">
  <p><em>Interstellar-inspired Gargantua — 12 HDR float render-target passes with runtime HLSL compilation at <code>~59 FPS</code> (<code>1582×853</code>).</em></p>
</div>

## Coverage

Full per-module breakdown lives in [windows_sys](packages/libs/sys/readme.md).

| Area | Highlights |
| --- | --- |
| **3D &amp; GPU** | Direct3D 11/12, DXGI 1.4, `D3DCompile`, DirectComposition (`CreateDevice2`), OpenGL / WGL |
| **2D, Text &amp; Imaging** | Direct2D, DirectWrite, WIC, GDI (`DIB`, fonts, `DrawTextW`, `BitBlt`), DWM (`DwmFlush`, attributes) |
| **Windowing &amp; UI** | Overlapped, frameless (`NCCALCSIZE_PARAMS`), and `HWND_MESSAGE` windows; click-through layered overlays; WinEvent hooks; tray icons; `DisplayConfig`; IME; pen/touch pointers; drag-and-drop; COM file/folder dialogs |
| **Networking &amp; Security** | WinHTTP (OS TLS, timeouts), WinSock (`WSAPoll`, `WSASocketW`, `WSADuplicateSocketW`), IP Helper, BCrypt CNG, CryptoAPI (`Cert*` stores &amp; chains), DPAPI, Credential Manager, ACL/SID/SDDL |
| **System &amp; Storage** | Registry (`RegLoadAppKeyW`), SCM, Job Objects, IOCP &amp; overlapped pipes, symlinks/hardlinks, resources, time zones, threading (`Avrt`, `InitOnceExecuteOnce`), power/awake, clipboard |
| **Media, Audio &amp; WinRT** | Media Foundation (`MFPlat`, `MFReadWrite`), WASAPI &amp; `ActivateAudioInterfaceAsync`, `WinMM`, `OleAut32` (`BSTR`), RawInput, XInput, WinRT (`RoInitialize`, `HSTRING`) |
| **COM** | `IUnknown` client dispatch, `IStream`/`CreateStreamOnHGlobal`, `sret` struct returns, opt-in Blood-authored COM servers |

### Known limitations

- **`xinput.lib` linker warning:** Windows SDK `10.0.26100.0` exports `DllMain` from `xinput.lib`/`xinput9_1_0.lib`, so `lld-link` emits `skipping imported DllMain symbol` when linking `windows_sys` or `windows_sys_media`. Use `windows_sys_core`/`ui`/`gfx`/`net`/`crypto` to avoid pulling XInput in.
- **Blood version:** Targets Blood `0.0.28` (`0.0.26`/`0.0.27` fail on `ComVtbl` call sites needing an outer `provide { std.Unsafe }`).
- **Not yet covered:** WebView2 COM interfaces, WinRT async/collections, WinUI 3, and Vulkan.

## Packages

| Package | C lines | Role |
| --- | :---: | --- |
| [windows](packages/libs/windows/readme.md) | `0` | Safe idiomatic wrappers (`43` modules) for Win32, Registry, Services, Time, OS Version, Direct2D, DirectWrite. |
| [windows_sys](packages/libs/sys/readme.md) | `0` | Backwards-compatible umbrella of raw `Win32.*` bindings across all `41` DLLs (`40` libs). |
| [windows_core](packages/libs/core/readme.md) | `0` | Pure Blood handles (`handles_gen.blood`), `BOOL`, `Guid`, `IUnknown`, `Error`/`Hresult`, UTF-16 (`caps: []`). |
| [windows_window](packages/libs/window/readme.md) | `692` | Window registration with [Common Controls v6 by default](packages/libs/window/readme.md#common-controls-v6), overlapped/DWM overlay windows, custom/sync `WndProc`, `SetWindowSubclass` trampoline, event queue. |
| [windows_pickers](packages/libs/pickers/readme.md) | `91` | Opt-in Open/Save common dialogs (`comdlg32`) and COM `IFileOpenDialog` / `IFileSaveDialog`. |
| [windows_threading](packages/libs/threading/readme.md) | `25` | Opt-in Win32 `Event`, `Mutex`, and thread pool callbacks. |
| [windows_com_server](packages/libs/com_server/readme.md) | `186` | Opt-in helpers for Blood-authored `IUnknown` and `IFileDialogEvents` COM objects. |

### Domain sub-packages (`windows_sys_*`)

Lightweight subsets of `windows_sys` (**0 lines of C** each) — pull only the domains you need to keep linked DLLs minimal:

| Package | Role |
| --- | --- |
| [windows_sys_core](packages/libs/sys_core/readme.md) | `27` mods, `304` fns, `11` libs — Foundation, FileSystem, Registry, SCM, Threading, Pipes, Security/ACL, `ntdll`, `dbghelp`, `version`, `pdh`, `wintrust`. |
| [windows_sys_crypto](packages/libs/sys_crypto/readme.md) | `2` mods, `30` fns, `3` libs — BCrypt CNG, CryptoAPI `Cert*`, DPAPI, CredMan. |
| [windows_sys_net](packages/libs/sys_net/readme.md) | `3` mods, `52` fns, `3` libs — WinSock2, WinHTTP, IP Helper. |
| [windows_sys_ui](packages/libs/sys_ui/readme.md) | `15` mods, `243` fns, `7` COM, `11` libs — User32, GDI, DWM, UxTheme, Shell, ComCtl32, ComDlg32, IME, Shlwapi, OLE. |
| [windows_sys_gfx](packages/libs/sys_gfx/readme.md) | `14` mods, `29` fns, `52` COM, `10` libs (`7` `/DELAYLOAD`) — D3D11/12, D2D1, DWrite, DComp, DXGI, WIC, OpenGL. |
| [windows_sys_media](packages/libs/sys_media/readme.md) | `5` mods, `31` fns, `5` COM, `6` libs (`3` `/DELAYLOAD`) — Media Foundation, WASAPI, WinMM, WinRT, XInput. |

**Tools &amp; Samples:** [bindgen](packages/tools/bindgen/readme.md) · [vendor/win32json](vendor/win32json/) · [win32_sample_basic](packages/samples/basic/src/main.blood) · [win32_sample_pickers](packages/samples/pickers/src/main.blood) · [win32_sample_demo](packages/samples/demo/src/main.blood)

## Adding APIs

`gen_win32.py` resolves DLLs, import libs, enums, callbacks, opaque pointers, and handles straight from `vendor/win32json`:

```powershell
python packages/tools/bindgen/gen_win32.py add WTSQuerySessionInformationW --with-structs
python packages/tools/bindgen/gen_win32.py add WTSQuerySessionInformationW --dry-run
pwsh -File scripts/verify.ps1
```

Missing an API? Open an issue with the DLL and function name, or open a PR after running `scripts/verify.ps1`.

## Prerequisites

Windows 10/11 or Server (`x86_64`) · Blood `0.0.28` · LLVM (`clang.exe`, `lld-link.exe` on `PATH` or `C:\Program Files\LLVM\bin`) · Python 3.10+, MSVC x64, and Windows 10/11 SDK for metadata &amp; ABI verification.
