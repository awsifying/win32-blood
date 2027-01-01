---
name: win32-blood
description: Use win32-blood to call Win32 APIs, COM interfaces, Direct3D/Direct2D/DirectWrite, Registry, BCrypt, WinHTTP, WinSock, WASAPI, and window/dialog/threading helpers from Blood (x86_64 Windows).
---

# win32-blood Consumer Guide

SDK-verified Windows API and COM bindings for Blood `0.0.28` (`x86_64`, Windows 10/11). All raw bindings are generated from `vendor/win32json` and `_Static_assert`-checked against Windows SDK `windows.h` with MSVC x64.

## Choosing the Right Package

| Package | When to use | C lines | FFI / Caps |
| --- | --- | :---: | --- |
| `windows_core` | Pure Win32/COM value types (`Error`, `Hresult`, `WideString`, `wide.*`, 38 `@repr(transparent)` handles, `Guid`, `BOOL`, `IUnknown`). | `0` | `caps: []`, no `allow_ffi` |
| `windows` | Default choice for app code. Safe, validated wrappers (43 modules) over `windows_sys` with `windows_core.Error` and UTF-8 `str` APIs. | `0` | `allow_ffi: true` (transitive) |
| `windows_sys` | Umbrella raw 1:1 `Win32.*` bindings (66 modules, 689 functions across 41 DLLs / 40 import libs, 186 `@repr(C)` structs, 1197 constants, 64 COM interfaces, `ComVtbl`). | `0` | `allow_ffi: true` |
| `windows_sys_core` | Lightweight raw domain sub-package for core OS, handles, registry, threading, memory, pipes, IOCP, and file system. | `0` | `allow_ffi: true` |
| `windows_sys_ui` | Lightweight raw domain sub-package for windowing, DPI, shell, dialogs, input, IME, pointer, accessibility, and display config. | `0` | `allow_ffi: true` |
| `windows_sys_gfx` | Lightweight raw domain sub-package for Direct3D 11/12, DXGI, Direct2D, DirectWrite, DirectComposition, WIC, GDI, DWM, and OpenGL. | `0` | `allow_ffi: true` |
| `windows_sys_net` | Lightweight raw domain sub-package for WinSock, WinHTTP, and IP Helper. | `0` | `allow_ffi: true` |
| `windows_sys_crypto` | Lightweight raw domain sub-package for BCrypt CNG, CryptoAPI, credentials, and authorization. | `0` | `allow_ffi: true` |
| `windows_sys_media` | Lightweight raw domain sub-package for WASAPI, Media Foundation, WinMM, Avrt, and XInput. | `0` | `allow_ffi: true` |
| `windows_window` | Opt-in window registration, overlapped/frameless/DWM overlay windows, custom/sync `@c_fn` `WndProc`, `SetWindowSubclass` trampoline, and queued events. | `577` | `allow_ffi: true` |
| `windows_pickers` | Opt-in `comdlg32` Open/Save dialogs (`OPENFILENAMEW`) and COM `IFileOpenDialog` / `IFileSaveDialog`. | `91` | `allow_ffi: true` |
| `windows_threading` | Opt-in `Event`, `Mutex`, and Windows thread pool (`Pool`, `Work`) with `@c_fn` callbacks. | `25` | `allow_ffi: true` |
| `windows_com_server` | Opt-in Blood-authored COM servers (`IUnknown`, `IFileDialogEvents`). | `186` | `allow_ffi: true` |

> **Note:** On the `v0.3.0` tag, only the umbrella `windows_sys` is published; the six `windows_sys_*` domain sub-packages split out the same bindings so you link fewer import libs when you do not need every DLL.

### Blood `0.0.28` External Dependency Note (`blood pkg add` vs Local Workspace)

When adding `win32-blood` as an external git dependency via `blood pkg add`, Blood `0.0.28` applies stricter `service_wiring` and `std.Unsafe` checks:

- `windows_window` `@c_fn` callbacks (`wb_custom_wnd_proc`, `wb_app_wnd_proc`, `wb_events_wnd_proc`, `wb_test_sync_handler`) route `DefWindowProcW`, `DefSubclassProc`, `CallWindowProcW`, and `PostQuitMessage` through `WindowShim` (same-package `extern service`) to satisfy `service_wiring`.
- Blood `0.0.28` currently forbids `std.Unsafe` (`Ptr`/`MutPtr`/`ComVtbl`) inside external git dependencies. If your app uses `windows.canvas`, `windows.text`, `windows.win32.graphics.dwm`, `windows_sys.ComVtbl`, or `std.Unsafe`-backed wrappers (`services.enum_services`, `ip_helper.*_table_owner_pid_*`, `security.lookup_account_sid`), connect `win32-blood` as local workspace members (for example via `git submodule add` and adding `packages/libs/*` to your workspace `members`) until Blood adds an `allow_unsafe` dependency flag.

## Install (`blood pkg add`)

Safe wrappers (`windows` + `windows_core`):

```sh
blood pkg add github:awsifying/win32-blood@v0.5.0 --name windows_core --path packages/libs/core
blood pkg add github:awsifying/win32-blood@v0.5.0 --name windows --path packages/libs/windows --allow-ffi
```

Raw bindings (umbrella `windows_sys`):

```sh
blood pkg add github:awsifying/win32-blood@v0.5.0 --name windows_core --path packages/libs/core
blood pkg add github:awsifying/win32-blood@v0.5.0 --name windows_sys --path packages/libs/sys --allow-ffi
```

Opt-in callback/native-shim packages (add only the ones you need):

```sh
blood pkg add github:awsifying/win32-blood@v0.5.0 --name windows_window --path packages/libs/window --allow-ffi
blood pkg add github:awsifying/win32-blood@v0.5.0 --name windows_pickers --path packages/libs/pickers --allow-ffi
blood pkg add github:awsifying/win32-blood@v0.5.0 --name windows_threading --path packages/libs/threading --allow-ffi
blood pkg add github:awsifying/win32-blood@v0.5.0 --name windows_com_server --path packages/libs/com_server --allow-ffi
```

Declare dependencies in `package.blood` (`windows_core` never needs `allow_ffi`):

```blood
Package {
    name: "my_app"
    entry: "my_app.main"
    deps: [
        Dep { name: "windows_core" },
        Dep { name: "windows_sys", allow_ffi: true },
        Dep { name: "windows", allow_ffi: true }
    ]
}
```

## Discovering APIs (`blood map`)

Query live signatures and doc comments instead of guessing names or offsets:

```sh
blood map 'windows.*' --docs
blood map 'windows.registry.*' --sig
blood map 'windows_sys.win32.graphics.direct3d11.*' --sig
blood map 'windows_sys.win32.security.cryptography.*' --sig
```

## The 4 Win32 Traps in Blood

1. **`*W` APIs expect NUL-terminated UTF-16LE (`WideString`):** Never pass a Blood UTF-8 `str` directly to a raw `windows_sys` `*W` function. Encode with `windows_core.WideString.from_str_checked(s)?` (or `windows_core.wide.encode_checked(s)?` when embedded NULs must fail) and pass `.as_units()` / `.view_of()`. The `windows` wrappers handle this for you.
2. **Error sentinels differ by API:**
   - `NULL` (`0`) — most GDI/User32/Registry/handle APIs (check `.is_null()`).
   - `INVALID_HANDLE_VALUE` (`0xFFFFFFFFFFFFFFFF`) — `CreateFileW`, `CreateToolhelp32Snapshot`, `FindFirstFileW` (check `.is_invalid()`).
   - `INVALID_SOCKET` (`0xFFFFFFFFFFFFFFFF`) — WinSock `socket()` / `accept()`.
   - `HRESULT` (`i32`) — COM, D3D, Direct2D, DirectWrite, DXGI; failure is `hr < 0` (`windows_core.failed(hr)`).
   - Win32 error codes (`u32`) — `Reg*` functions return the error code directly (`status != windows_core.ERROR_SUCCESS`) rather than setting `GetLastError()`.
3. **`ComVtbl` needs `provide { std.Unsafe, windows_sys.ComVtbl }`:** In Blood `0.0.28`, any function calling `windows_sys.ComVtbl` indirect slots (including `windows.canvas`, `windows.text`, `windows.version.OsVersion.current`, `compile_hlsl`, and `com_release`) requires both `std.Unsafe` and `windows_sys.ComVtbl` in the enclosing `provide` block.
4. **Keep slice buffers alive across FFI (`defer keep(v)`):** When taking a raw pointer or slice view from a `Vec` passed to a Win32/COM call, keep the owning `Vec` alive until the call returns (or finishes reading asynchronously) with `defer keep(v)` so it cannot be dropped or reallocated early.

## Examples

### Registry (`windows.registry`)

```blood
namespace my_app

pub fn main() -> u8 fails { std.sys.IoError, std.Malformed, windows_core.Error } {
    provide { std.sys.Host, windows_sys.Kernel32, windows_sys.Advapi32 } {
        let key: windows.registry.Key = windows.registry.local_machine().open(
            "HARDWARE\\DESCRIPTION\\System\\CentralProcessor\\0",
        )?
        let cpu: str = key.get_string("ProcessorNameString")?
        key.close()?
        std.sys.Stdio.write_out("CPU: $cpu\n")?
        0
    }
}
```

### BCrypt CNG (`windows.win32.security.cryptography`)

```blood
namespace my_app

pub fn hash_and_nonce(payload: [u8]) -> (Vec<u8>, Vec<u8>)
    needs { std.Unsafe, windows_sys.BCrypt, windows_sys.Kernel32 }
    fails { windows_core.Error, std.Malformed }
{
    let digest: Vec<u8> = windows.win32.security.cryptography.sha256(payload)?
    let nonce: Vec<u8> = windows.win32.security.cryptography.random_bytes(12)?
    (digest, nonce)
}
```

### Direct3D 11 + Direct2D (`direct3d11` / `canvas`)

```blood
namespace my_app

pub fn init_d3d11(hwnd: windows_core.Hwnd, width: u32, height: u32)
    -> windows.win32.graphics.direct3d11.D3d11SwapChainHandles
    needs { windows_sys.D3d11 }
    fails { windows_core.Error }
{
    windows.win32.graphics.direct3d11.create_device_and_swap_chain(
        hwnd,
        width,
        height,
        windows_sys.win32.graphics.direct3d.D3D_DRIVER_TYPE_HARDWARE,
        0,
    )?
}

pub fn init_d2d_factory()
    -> windows.canvas.Factory
    needs { windows_sys.D2d1 }
    fails { windows_core.Error }
{
    windows.canvas.Factory.create_single_threaded()?
}
```

When you invoke methods on `Factory`, `HwndRenderTarget`, or release COM interfaces, run inside:

```blood
provide { std.Unsafe, windows_sys.ComVtbl, windows_sys.D2d1 } {
    let factory: windows.canvas.Factory = windows.canvas.Factory.create_single_threaded()?
    let (dpi_x, dpi_y): (f32, f32) = factory.desktop_dpi()?
    factory.close()
}
```

## Build & Verify

```sh
blood build my_app.main -o build\my_app.exe
```

For full runnable samples, see `packages/samples/basic/src/main.blood`, `packages/samples/pickers/src/main.blood`, and `packages/samples/demo/src/main.blood`.
