# Using win32-blood

## Run the samples

From the repository root, run any of the following commands with Blood 0.0.28 on Windows x64.

```powershell
blood run win32_sample_basic.main
blood run win32_sample_pickers.main
blood run win32_sample_demo.main
```

The picker opens a native dialog. The demo reads system information and uses DirectX. Pass `-- --popup` to the demo to show a message box.

## Browse the API

Use `blood map` to inspect the packages in your workspace.

```powershell
blood map 'windows.*' --docs
blood map 'windows_sys.win32.graphics.direct3d11.*' --sig
```

See the [module index](../packages/libs/sys/readme.md#modules) for individual functions, types and constants.

## Domain packages

If you use raw bindings directly, choose a subset to limit the libraries your program links. The [`windows`](../packages/libs/windows/readme.md) wrappers depend on the full [`windows_sys`](../packages/libs/sys/readme.md) package.

| Package | Windows APIs |
| --- | --- |
| [`windows_sys_core`](../packages/libs/sys_core/readme.md) | Files, processes, services, registry, memory, pipes and I/O completion ports |
| [`windows_sys_ui`](../packages/libs/sys_ui/readme.md) | Windows, input, menus, dialogs, GDI, DWM and Shell |
| [`windows_sys_gfx`](../packages/libs/sys_gfx/readme.md) | Direct3D 11/12, Direct2D, DirectWrite, DXGI, WIC and OpenGL |
| [`windows_sys_net`](../packages/libs/sys_net/readme.md) | WinSock, WinHTTP and IP Helper |
| [`windows_sys_crypto`](../packages/libs/sys_crypto/readme.md) | BCrypt, certificates, DPAPI and Credential Manager |
| [`windows_sys_media`](../packages/libs/sys_media/readme.md) | Media Foundation, WASAPI, WinMM, WinRT and XInput |

The core types, raw bindings and `windows` wrappers use Blood throughout. The window, picker, threading and COM server packages include native C helpers.

## Known limitations

- **External dependencies.** With win32-blood v0.5.0 installed via `blood pkg add`, Blood 0.0.28 rejects 207 definitions during `blood check` because they require `std.Unsafe`. The `--allow-ffi` flag permits native calls but cannot grant `std.Unsafe`. Calling an affected function such as `windows_sys.com_vtable_slot` also fails at build time. The samples above use local workspace packages.
- **Linker warning.** With Windows SDK `10.0.26100.0`, linking `windows_sys` or `windows_sys_media` can produce `skipping imported DllMain symbol` from `xinput.lib`. If the build succeeds, you can run the program. Other domain packages omit XInput.
- **Blood version.** Use 0.0.28. Versions 0.0.26 and 0.0.27 require an additional `provide { std.Unsafe }` around some COM calls.
- **Coverage.** WebView2 COM interfaces, WinRT async and collections, WinUI 3 and Vulkan are outside the current bindings.

## Graphics showcase

![A black hole with a glowing accretion disk rendered with Direct3D 11](../assets/gargantua.gif)

This Direct3D 11 demo compiles HLSL at runtime and renders the scene in 12 HDR passes.

## Adding APIs

For generation and verification, install Python 3.10+, MSVC x64 and the Windows 10 or 11 SDK. Use the [binding generator](../packages/tools/bindgen/readme.md#commands) to preview a change before applying it.

```powershell
python packages/tools/bindgen/gen_win32.py add WTSQuerySessionInformationW --dry-run
python packages/tools/bindgen/gen_win32.py add WTSQuerySessionInformationW --with-structs
pwsh -File scripts/verify.ps1
```

Run verification from the repository root before opening a pull request.
