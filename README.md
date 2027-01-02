<div align="center">

<img src="assets/logo.jpg" alt="win32-blood" width="520">

<p><strong>Windows API and COM bindings for <a href="https://blood-lang.org">Blood</a></strong></p>

<p>
  <a href=".github/workflows/ci.yml"><img src="https://github.com/awsifying/win32-blood/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/Blood-0.0.30-D91E36?style=flat" alt="Blood 0.0.30">
  <img src="https://img.shields.io/badge/Platform-Windows%20x64-0078D6?style=flat" alt="Windows x64">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-555555?style=flat" alt="MIT License"></a>
</p>

<p>
  <a href="#quick-start">Quick start</a> ·
  <a href="#examples">Examples</a> ·
  <a href="#packages">Packages</a> ·
  <a href="https://github.com/awsifying/win32-blood/releases">Releases</a>
</p>

</div>

> [!WARNING]
> **Limited support for `blood pkg` in win32-blood v0.5.1.** Blood 0.0.30 forbids external dependencies from using `std.Unsafe`, even with `--allow-ffi`.
> The quick start runs, but `blood check` fails and apps that call affected functions won't build.
> To try the full API, [run the samples from a local checkout](docs/guide.md#run-the-samples).

## Why win32-blood?

I wanted to build native Windows apps in Blood without writing a C wrapper or declaring the same Win32 functions by hand in every project. Even a small mistake in a struct layout can compile cleanly and crash an app at runtime.

I built `win32-blood` so we can share that work across projects. The raw bindings come from [Win32 metadata](vendor/win32json/). We [check their layouts against the Windows SDK](packages/tools/bindgen/readme.md#verification-scope) with MSVC on x64.

<p align="center">
  <img src="assets/raymarch_osd.gif" alt="A transparent overlay showing frame times and GPU information over a 3D scene" width="720">
  <br>
  <em>Two Blood apps running together. One renders a Direct3D 11 scene. The other draws a click-through overlay with Direct2D and DirectWrite.</em>
</p>

## Quick start

On **Windows x64**, install [Blood](https://blood-lang.org) **0.0.30** and [LLVM](https://releases.llvm.org/). Make sure `clang.exe` and `lld-link.exe` are on your PATH.

Create a console app and add the bindings. Install `windows_sys` first so Blood can grant access to native libraries.

```powershell
blood new desktop
cd desktop
blood pkg add github:awsifying/win32-blood@v0.5.1 --name windows_sys --path packages/libs/sys --allow-ffi
blood pkg add github:awsifying/win32-blood@v0.5.1 --name windows --path packages/libs/windows --allow-ffi
```

Replace the contents of `main.blood` with this program.

```blood
namespace desktop

pub fn main() -> u8 fails { std.sys.IoError } {
    provide { std.sys.Host, windows_sys.Kernel32 } {
        let pid = windows.win32.system.threading.current_process_id()
        let uptime = windows.win32.system.system_information.tick_count_ms() / 1000
        std.sys.Stdio.write_out("Process $pid\nSystem uptime in seconds: $uptime\n")?
        0
    }
}
```

Run `blood run` from the `desktop` directory. You should see the process ID and the number of seconds since Windows started.

## Examples

| What you want to do | Example |
| --- | --- |
| Read the screen size and list running processes | [System information](packages/samples/basic/src/main.blood) |
| Let the user choose a file with a native dialog | [File picker](packages/samples/pickers/src/main.blood) |
| Read the CPU name from the registry and identify the GPU with DXGI | [Hardware and services](packages/samples/demo/src/main.blood) |

## Packages

Start with [`windows`](packages/libs/windows/readme.md) for application code. Use [`windows_sys`](packages/libs/sys/readme.md#modules) when you need direct access to a Win32 function or COM interface.

| Package | Use it for |
| --- | --- |
| [`windows_core`](packages/libs/core/readme.md) | Handles, errors, GUIDs and UTF-16 strings |
| [`windows_window`](packages/libs/window/readme.md) | Native windows, message handling and overlays |
| [`windows_pickers`](packages/libs/pickers/readme.md) | Open and Save dialogs |
| [`windows_threading`](packages/libs/threading/readme.md) | Events, mutexes and thread pools |
| [`windows_com_server`](packages/libs/com_server/readme.md) | Implementing COM objects in Blood |

For smaller builds, [choose a raw binding package](docs/guide.md#domain-packages) for graphics, networking, audio or another Windows subsystem.

## Projects using win32-blood

[Auro-Blood](https://github.com/pdl-clay/auro-blood) uses [`windows_core`, `windows_sys_core` and `windows_sys_crypto`](https://github.com/pdl-clay/auro-blood/blob/3b9452aeeaea3a487c04208baa2973b17d91d76a/packages/auro-desktop-windows/package.blood) to manage startup entries in the Windows registry and access Windows Credential Manager.

## Documentation

- [Browse APIs, run the samples and troubleshoot builds](docs/guide.md)
- [Migrate from v0.4.3 to v0.5.0](packages/libs/windows/readme.md#migrating-from-v043-to-v050)
- [Generate bindings and verify them against the SDK](packages/tools/bindgen/readme.md)

Missing a Windows API? [Open an issue](https://github.com/awsifying/win32-blood/issues/new) with the function name and what you're building.

[MIT license](LICENSE)
