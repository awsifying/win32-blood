# windows_sys

Raw, 1:1 Win32 API FFI bindings for Blood, **100% auto-generated** from [`vendor/win32json`](../../../vendor/win32json/) via [`bindgen`](../../tools/bindgen/readme.md). Do not hand-edit files in `src/`.

Covers **689 functions** across 41 DLLs (40 import libraries), **186 `@repr(C)` structs**, **1197 constants**, **64 COM interfaces** (`175` methods / `ComVtbl` `@indirect` slots), and **3 COM classes** across **66 official `Win32.*` modules**. For smaller trust boundaries (`3`–`11` libs each), see the generated domain sub-packages: `windows_sys_core`, `windows_sys_crypto`, `windows_sys_net`, `windows_sys_ui`, `windows_sys_gfx`, and `windows_sys_media`.

## Setup

```sh
blood pkg add github:awsifying/win32-blood@v0.5.0 --name windows_core --path packages/libs/core
blood pkg add github:awsifying/win32-blood@v0.5.0 --name windows_sys --path packages/libs/sys --allow-ffi
```

```blood
Package {
    name: "my_app"
    entry: "my_app.main"
    deps: [
        Dep { name: "windows_core" },
        Dep { name: "windows_sys", allow_ffi: true }
    ]
}
```

## Trust boundary

`windows_sys` requires `allow_ffi: true` because it declares raw Win32 DLL imports and indirect COM vtable dispatch (`ComVtbl`). It contains no C shims; use `windows_core` alone when you only need pure types.

## Example

```blood
provide { windows_sys.Kernel32 } {
    let pid: u32 = windows_sys.win32.system.threading.get_current_process_id()
    let ticks: u64 = windows_sys.win32.system.system_information.get_tick_count64()
}
```

## Modules

| Module | Path | DLL | Summary |
| --- | --- | --- | --- |
| DLL services | [`src/dlls.blood`](src/dlls.blood) | 41 DLLs + `@indirect` | `Kernel32`, `Ntdll`, `User32`, `Ws2_32`, `Gdi32`, `Advapi32`, `BCrypt`, `Crypt32`, `IpHlpApi`, `WinHttp`, `OpenGl32`, `Ole32`, `OleAut32`, `ComCtl32`, `Comdlg32`, `Shcore`, `Shell32`, `Shlwapi`, `Imm32`, `UxTheme`, `D3d11`, `Dwmapi`, `D2d1`, `DWrite`, `Dxgi`, `D3d12`, `DComp`, `D3dCompiler`, `DbgHelp`, `Pdh`, `PowrProf`, `Avrt`, `Version`, `WinMm`, `WinTrust`, `MmDevApi`, `MfPlat`, `MfReadWrite`, `WinRt`, `WinRtString`, `XInput`, and `ComVtbl` (175 `@indirect` slots). |
| `Win32.Foundation` | [`src/win32/foundation.blood`](src/win32/foundation.blood) | `KERNEL32.dll` | `Point`, `Rect`, `Size`, `FileTime`, `SystemTime`, `Luid`; `MAX_PATH`, `INVALID_HANDLE_VALUE`, 15 `ERROR_*`/`WAIT_TIMEOUT` constants (17 total); 4 fns (`CloseHandle`, `DuplicateHandle`, `GetLastError`, `SetLastError`). |
| `Win32.Security` | [`src/win32/security.blood`](src/win32/security.blood) | — | `SecurityAttributes`. |
| `Win32.Graphics.Direct2D.Common` | [`src/win32/graphics/direct2d/common.blood`](src/win32/graphics/direct2d/common.blood) | — | `D2d1PixelFormat`, `D2dSizeU`, `D2dSizeF`, `D2dPoint2f`, `D2dRectF`, `D2d1ColorF`, `D2dMatrix3x2f`; `ID2D1SimplifiedGeometrySink`; figure/fill/alpha constants. |
| `Win32.Graphics.Direct2D` | [`src/win32/graphics/direct2d.blood`](src/win32/graphics/direct2d.blood) | `d2d1.dll` | 11 structs, 11 COM interfaces (`ID2D1Factory`, `ID2D1RenderTarget`, `ID2D1HwndRenderTarget`, `ID2D1SolidColorBrush`, `ID2D1LinearGradientBrush`, `ID2D1RadialGradientBrush`, `ID2D1GradientStopCollection`, `ID2D1PathGeometry`, `ID2D1GeometrySink`, `ID2D1Bitmap`, `ID2D1Layer`), `D2D1CreateFactory`. |
| `Win32.Graphics.Direct3D` | [`src/win32/graphics/direct3d.blood`](src/win32/graphics/direct3d.blood) | — | `D3D_DRIVER_TYPE`, `D3D_FEATURE_LEVEL`, `D3D_PRIMITIVE_TOPOLOGY` constants; `ID3DBlob`. |
| `Win32.Graphics.Direct3D.Fxc` | [`src/win32/graphics/direct3d/fxc.blood`](src/win32/graphics/direct3d/fxc.blood) | `D3DCOMPILER_47.dll` | `D3DCompile`. |
| `Win32.Graphics.Direct3D11` | [`src/win32/graphics/direct3d11.blood`](src/win32/graphics/direct3d11.blood) | `d3d11.dll` | 7 structs, 11 COM interfaces (`ID3D11Device`, `ID3D11DeviceContext`, `ID3D11Buffer`, `ID3D11Texture2D`, RTV/DSV/SRV, shaders, input layout, sampler), `D3D11CreateDevice`, `D3D11CreateDeviceAndSwapChain`. |
| `Win32.Graphics.Direct3D12` | [`src/win32/graphics/direct3d12.blood`](src/win32/graphics/direct3d12.blood) | `d3d12.dll` | `D3d12CommandQueueDesc`, `ID3D12Device`, `ID3D12CommandQueue`, `ID3D12CommandAllocator`, `ID3D12Fence`, `D3D12CreateDevice`. |
| `Win32.Graphics.DirectWrite` | [`src/win32/graphics/direct_write.blood`](src/win32/graphics/direct_write.blood) | `DWrite.dll` | `DwriteTextMetrics`, `IDWriteFactory`, `IDWriteTextFormat`, `IDWriteTextLayout`; `DWRITE_*` constants; `DWriteCreateFactory`. |
| `Win32.Graphics.Dwm` | [`src/win32/graphics/dwm.blood`](src/win32/graphics/dwm.blood) | `dwmapi.dll` | `DwmExtendFrameIntoClientArea`, `DwmIsCompositionEnabled`. |
| `Win32.Graphics.Dxgi.Common` | [`src/win32/graphics/dxgi/common.blood`](src/win32/graphics/dxgi/common.blood) | — | `DxgiRational`, `DxgiModeDesc`, `DxgiSampleDesc`; `DXGI_FORMAT_*` and mode constants. |
| `Win32.Graphics.Dxgi` | [`src/win32/graphics/dxgi.blood`](src/win32/graphics/dxgi.blood) | `dxgi.dll` | `DxgiAdapterDesc`, `DxgiSwapChainDesc`, `IDXGIObject`, `IDXGIFactory`, `IDXGIAdapter`, `IDXGISwapChain`, `CreateDXGIFactory`. |
| `Win32.Graphics.Imaging` | [`src/win32/graphics/imaging.blood`](src/win32/graphics/imaging.blood) | COM (WIC) | `WicRect`, `CLSID_WICImagingFactory`, `GUID_WICPixelFormat32bpp*`, `IWICImagingFactory`, `IWICBitmapDecoder`, `IWICBitmapSource`, `IWICFormatConverter`. |
| `Win32.Graphics.OpenGL` | [`src/win32/graphics/open_gl.blood`](src/win32/graphics/open_gl.blood) | `OPENGL32.dll`, `GDI32.dll` | `PixelFormatDescriptor`, `PFD_*`/`GL_*` constants, 14 fns (`ChoosePixelFormat`, `SetPixelFormat`, `SwapBuffers`, `wgl*`, `gl*`). |
| `Win32.Graphics.Gdi` | [`src/win32/graphics/gdi.blood`](src/win32/graphics/gdi.blood) | `GDI32.dll`, `USER32.dll` | `BitmapFileHeader`, `BitmapInfoHeader`, `PaintStruct`; stock object, `ROP_CODE`, and `BACKGROUND_MODE` constants; 18 fns (`GetDC`, `ReleaseDC`, `CreateCompatibleDC`, `DeleteDC`, `CreateCompatibleBitmap`, `SelectObject`, `DeleteObject`, `GetStockObject`, `BeginPaint`, `EndPaint`, `BitBlt`, `FillRect`, `TextOutW`, `CreateSolidBrush`, `SetBkMode`, `SetTextColor`, `GetPixel`, `SetPixel`). |
| `Win32.Networking.WinSock` | [`src/win32/networking/win_sock.blood`](src/win32/networking/win_sock.blood) | `WS2_32.dll` | `WsaData`, `SockAddr`, `SockAddrIn`, `AddrInfoA`, `AddrInfoW`; `INVALID_SOCKET`, `SOCKET_ERROR`, `SOL_SOCKET`, `SO_REUSEADDR`, `AF_*`, `SOCK_*`, `IPPROTO_*`; 21 fns (`WSAStartup`, `WSACleanup`, `WSAGetLastError`, `socket`, `closesocket`, `connect`, `bind`, `listen`, `accept`, `send`, `recv`, `getaddrinfo`, `freeaddrinfo`, `GetAddrInfoW`, `FreeAddrInfoW`, `getsockname`, `setsockopt`, `htons`, `htonl`, `ntohs`, `ntohl`). |
| `Win32.Storage.FileSystem` | [`src/win32/storage/file_system.blood`](src/win32/storage/file_system.blood) | `KERNEL32.dll` | `Win32FindDataW`; `FILE_*`/`CREATE_*`/`OPEN_*` constants; 10 fns (`CreateFileW`, `ReadFile`, `WriteFile`, `GetFileSizeEx`, `SetFilePointerEx`, `DeleteFileW`, `GetFileAttributesW`, `FindFirstFileW`, `FindNextFileW`, `FindClose`). |
| `Win32.System.Com` | [`src/win32/system/com.blood`](src/win32/system/com.blood) | `OLE32.dll` | 8 `COINIT_*`/`CLSCTX_*` constants; `IUnknown` (`QueryInterface`, `AddRef`, `Release`); 4 fns (`CoInitializeEx`, `CoUninitialize`, `CoTaskMemFree`, `CoCreateInstance`). |
| `Win32.System.Console` | [`src/win32/system/console.blood`](src/win32/system/console.blood) | `KERNEL32.dll` | `STD_*_HANDLE` (3 constants); 4 fns (`AllocConsole`, `FreeConsole`, `GetStdHandle`, `SetConsoleTitleW`). |
| `Win32.System.DataExchange` | [`src/win32/system/data_exchange.blood`](src/win32/system/data_exchange.blood) | `USER32.dll` | 6 fns (`OpenClipboard`, `CloseClipboard`, `EmptyClipboard`, `GetClipboardData`, `SetClipboardData`, `IsClipboardFormatAvailable`). |
| `Win32.System.Diagnostics.Debug` | [`src/win32/system/diagnostics/debug.blood`](src/win32/system/diagnostics/debug.blood) | `KERNEL32.dll` | `FORMAT_MESSAGE_*` (2 constants); 7 fns (`FormatMessageW`, `ReadProcessMemory`, `WriteProcessMemory`, `IsDebuggerPresent`, `CheckRemoteDebuggerPresent`, `OutputDebugStringW`, `FlushInstructionCache`). |
| `Win32.System.Diagnostics.ToolHelp` | [`src/win32/system/diagnostics/tool_help.blood`](src/win32/system/diagnostics/tool_help.blood) | `KERNEL32.dll` | `ProcessEntry32W`, `ModuleEntry32W`, `ThreadEntry32`; 5 `TH32CS_*` constants; 7 fns (`CreateToolhelp32Snapshot`, `Process32*W`, `Module32*W`, `Thread32*`). |
| `Win32.System.LibraryLoader` | [`src/win32/system/library_loader.blood`](src/win32/system/library_loader.blood) | `KERNEL32.dll` | 5 fns (`GetModuleHandleW`, `LoadLibraryW`, `FreeLibrary`, `GetProcAddress`, `GetModuleFileNameW`). |
| `Win32.System.Memory` | [`src/win32/system/memory.blood`](src/win32/system/memory.blood) | `KERNEL32.dll` | `MemoryBasicInformation`; `MEM_*`/`PAGE_*`/`GMEM_*` constants; 13 fns (`VirtualAlloc[Ex]`, `VirtualFree[Ex]`, `VirtualProtect[Ex]`, `VirtualQuery[Ex]`, `GlobalAlloc`, `GlobalLock`, `GlobalUnlock`, `GlobalFree`, `GlobalSize`). |
| `Win32.System.Performance` | [`src/win32/system/performance.blood`](src/win32/system/performance.blood) | `KERNEL32.dll` | 2 fns (`QueryPerformanceCounter`, `QueryPerformanceFrequency`). |
| `Win32.System.Registry` | [`src/win32/system/registry.blood`](src/win32/system/registry.blood) | `ADVAPI32.dll` | 25 `HKEY_*`/`KEY_*`/`REG_*` constants; 9 fns (`RegOpenKeyExW`, `RegCreateKeyExW`, `RegCloseKey`, `RegQueryValueExW`, `RegSetValueExW`, `RegDeleteValueW`, `RegDeleteTreeW`, `RegEnumKeyExW`, `RegEnumValueW`). |
| `Win32.System.Services` | [`src/win32/system/services.blood`](src/win32/system/services.blood) | `ADVAPI32.dll` | `ServiceStatus`, `ServiceTableEntryW`; 23 `SC_MANAGER_*`/`SERVICE_*` constants; 5 fns (`OpenSCManagerW`, `OpenServiceW`, `CloseServiceHandle`, `QueryServiceStatus`, `SetServiceStatus`). |
| `Win32.System.SystemInformation` | [`src/win32/system/system_information.blood`](src/win32/system/system_information.blood) | `KERNEL32.dll` | `SystemInfo`, `OsVersionInfoExW`; 4 fns (`GetSystemInfo`, `GetTickCount64`, `GetSystemTimeAsFileTime`, `GetSystemTimePreciseAsFileTime`). |
| `Win32.System.SystemServices` | [`src/win32/system/system_services.blood`](src/win32/system/system_services.blood) | — | `VER_NT_*` constants (`VER_NT_WORKSTATION`, `VER_NT_DOMAIN_CONTROLLER`, `VER_NT_SERVER`) and `CLIPBOARD_FORMATS` (`CF_UNICODETEXT`, `CF_TEXT`). |
| `Win32.System.Threading` | [`src/win32/system/threading.blood`](src/win32/system/threading.blood) | `KERNEL32.dll` | `StartupInfoW`, `ProcessInformation`; `PROCESS_*`, `THREAD_*`, and `PROCESS_CREATION_FLAGS` constants; 27 fns (`GetCurrentProcess[Id]`, `GetCurrentThread[Id]`, `OpenProcess`, `CreateProcessW`, `TerminateProcess`, `GetExitCodeProcess`, `WaitForSingleObject`, `Sleep`, `CreateEventW`, `SetEvent`, `ResetEvent`, `CreateMutexW`, `ReleaseMutex`, thread pool APIs, `CreateRemoteThread`, `SuspendThread`, `ResumeThread`, `OpenThread`). |
| `Win32.System.Time` | [`src/win32/system/time.blood`](src/win32/system/time.blood) | `KERNEL32.dll` | 2 fns (`FileTimeToSystemTime`, `SystemTimeToFileTime`). |
| `Win32.System.WindowsProgramming` | [`src/win32/system/windows_programming.blood`](src/win32/system/windows_programming.blood) | — | `INFINITE`. |
| `Win32.UI.Controls` | [`src/win32/ui/controls.blood`](src/win32/ui/controls.blood) | `COMCTL32.dll`, `USER32.dll`, `UXTHEME.dll` | `Margins`, `InitCommonControlsEx`, `Measureitemstruct`, `Drawitemstruct`, `Nmhdr`, `Nmcustomdraw`, `Nmlvcustomdraw`, `Nmlvdispinfow`, `Nmlistview`, `Lvitemw`, `Lvcolumnw`, `Lvhittestinfo`, `Nmheaderw`, `Hditemw`, `Tcitemw`; `WC_*`, `NM_*`, `CDDS_*`, `CDRF_*`, `LVS_*`, `LVM_*`, `LVN_*`, `HDN_*`, `TCS_*`, `TCM_*`, `SB_*`, `ILC_*` constants; `InitCommonControlsEx`, `SetWindowTheme`, `OpenThemeData`, `CloseThemeData`, `DrawThemeBackground`, `SetScrollInfo`, `ShowScrollBar`, `EnableScrollBar`, `ImageList_*`. |
| `Win32.UI.Controls.Dialogs` | [`src/win32/ui/controls/dialogs.blood`](src/win32/ui/controls/dialogs.blood) | `COMDLG32.dll` | `OpenFileNameW`; 8 `OFN_*` constants; 3 fns (`GetOpenFileNameW`, `GetSaveFileNameW`, `CommDlgExtendedError`). |
| `Win32.UI.Input` | [`src/win32/ui/input.blood`](src/win32/ui/input.blood) | `USER32.dll` | `RawInputDeviceList`; 3 `RIM_*` constants; `GetRawInputDeviceList`. |
| `Win32.UI.Input.KeyboardAndMouse` | [`src/win32/ui/input/keyboard_and_mouse.blood`](src/win32/ui/input/keyboard_and_mouse.blood) | `USER32.dll` | `MouseInput`, `KeybdInput`, `HardwareInput`, `Input`; `INPUT_*`/`KEYEVENTF_*`/`MOUSEEVENTF_*`/`MOD_*`/`VK_*` constants; 5 fns (`GetAsyncKeyState`, `GetKeyState`, `RegisterHotKey`, `UnregisterHotKey`, `SendInput`). |
| `Win32.UI.Shell` | [`src/win32/ui/shell.blood`](src/win32/ui/shell.blood) | `SHELL32.dll`, COM | `CLSID_FILE_OPEN_DIALOG`, `CLSID_FILE_SAVE_DIALOG`, `NotifyIconDataW`, `FOS_*`/`NIM_*`/`NIF_*`/`SIGDN_*` constants, `IModalWindow`, `IFileDialog`, `IFileOpenDialog`, `IFileSaveDialog`, `IShellItem`, `IFileDialogEvents`, `ShellExecuteW`, `Shell_NotifyIconW`. |
| `Win32.UI.HiDpi` | [`src/win32/ui/hi_dpi.blood`](src/win32/ui/hi_dpi.blood) | `USER32.dll` | `DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2`; `SetProcessDpiAwarenessContext`, `GetDpiForWindow`, `GetDpiForSystem`. |
| `Win32.UI.Input.XboxController` | [`src/win32/ui/input/xbox_controller.blood`](src/win32/ui/input/xbox_controller.blood) | `XINPUTUAP.dll` | `XInputGamepad`, `XInputState`, `XInputVibration`, `XInputCapabilities`; `XUSER_MAX_COUNT`, `XINPUT_FLAG_GAMEPAD`; `XInputGetState`, `XInputSetState`, `XInputGetCapabilities`. |
| `Win32.Graphics.DirectComposition` | [`src/win32/graphics/direct_composition.blood`](src/win32/graphics/direct_composition.blood) | `dcomp.dll` | `DCompositionCreateDevice`; `IDCompositionDevice`, `IDCompositionTarget`, `IDCompositionVisual`. |
| `Win32.Security.Cryptography` | [`src/win32/security/cryptography.blood`](src/win32/security/cryptography.blood) | `bcrypt.dll` | `BcryptAuthenticatedCipherModeInfo`; `BCRYPT_*` constants; 13 CNG functions (`BCryptGenRandom`, `BCrypt*Hash*`, `BCrypt*SymmetricKey`, `BCryptEncrypt`/`Decrypt`). |
| `Win32.Networking.WinHttp` | [`src/win32/networking/win_http.blood`](src/win32/networking/win_http.blood) | `WINHTTP.dll` | `WINHTTP_*`/`INTERNET_DEFAULT_*` constants; 9 WinHTTP functions. |
| `Win32.System.Pipes` | [`src/win32/system/pipes.blood`](src/win32/system/pipes.blood) | `KERNEL32.dll` | `PIPE_*` constants; `CreateNamedPipeW`, `ConnectNamedPipe`, `DisconnectNamedPipe`, `WaitNamedPipeW`, `CreatePipe`. |
| `Win32.System.IO` | [`src/win32/system/io.blood`](src/win32/system/io.blood) | `KERNEL32.dll` | `Overlapped`; `CreateIoCompletionPort`, `GetQueuedCompletionStatus`, `PostQueuedCompletionStatus`, `GetOverlappedResult`, `CancelIoEx`. |
| `Win32.Media.Audio` | [`src/win32/media/audio.blood`](src/win32/media/audio.blood) | COM (WASAPI) | `WaveFormatEx` (`#pragma pack(1)`), `CLSID_MM_DEVICE_ENUMERATOR`, `IMMDeviceEnumerator`, `IMMDevice`, `IAudioClient`, `IAudioRenderClient`, `IAudioCaptureClient`. |
| `Win32.Devices.Display` | [`src/win32/devices/display.blood`](src/win32/devices/display.blood) | `USER32.dll` | `DisplayConfigDeviceInfoHeader`; `GetDisplayConfigBufferSizes`, `QueryDisplayConfig`, `DisplayConfigGetDeviceInfo`. |
| `Win32.Media` | [`src/win32/media.blood`](src/win32/media.blood) | `WINMM.dll` | `TIMERR_NOERROR`; `timeBeginPeriod`, `timeEndPeriod`. |
| `Win32.Media.MediaFoundation` | [`src/win32/media/media_foundation.blood`](src/win32/media/media_foundation.blood) | `MFPlat.dll`, `MFReadWrite.dll` | `MF_SDK_VERSION`, `MF_API_VERSION`, `MFSTARTUP_*`; `MFStartup`, `MFShutdown`, `MFCreateAttributes`, `MFCreateDXGIDeviceManager`, `MFCreateDXGISurfaceBuffer`, `MFCreateMediaType`, `MFCreateMemoryBuffer`, `MFCreateSample`, `MFCreateSinkWriterFromURL`, `MFCreateSourceReaderFromURL`. |
| `Win32.System.Com.StructuredStorage` | [`src/win32/system/com/structured_storage.blood`](src/win32/system/com/structured_storage.blood) | `OLE32.dll` | `CreateStreamOnHGlobal`, `GetHGlobalFromStream`, `PropVariantClear`. |
| `Win32.System.WinRT` | [`src/win32/system/win_rt.blood`](src/win32/system/win_rt.blood) | `api-ms-win-core-winrt-*.dll` | `RO_INIT_*`; `RoInitialize`, `RoGetActivationFactory`, `WindowsCreateString`, `WindowsDeleteString`. |
| `Win32.System.WinRT.Direct3D11` | [`src/win32/system/win_rt/direct3d11.blood`](src/win32/system/win_rt/direct3d11.blood) | `d3d11.dll` | `CreateDirect3D11DeviceFromDXGIDevice`. |
| `Win32.UI.Input.Ime` | [`src/win32/ui/input/ime.blood`](src/win32/ui/input/ime.blood) | `IMM32.dll` | `CandidateForm`, `CompositionForm`; `ImmGetContext`, `ImmReleaseContext`, `ImmSetCandidateWindow`, `ImmSetCompositionWindow`. |
| `Win32.UI.Input.Pointer` | [`src/win32/ui/input/pointer.blood`](src/win32/ui/input/pointer.blood) | `USER32.dll` | `GetPointerDeviceRects`, `GetPointerPenInfo`, `GetPointerTouchInfo`, `GetPointerType`. |
| `Win32.UI.WindowsAndMessaging` | [`src/win32/ui/windows_and_messaging.blood`](src/win32/ui/windows_and_messaging.blood) | `USER32.dll` | `Msg`, `WndClassExW`, `WndClassW`, `NcCalcSizeParams`, window/message/hit-test/metric constants and 40+ windowing functions. |

## Notes

- Raw imports use an explicit `ffi.symbols` allowlist in [`package.blood`](package.blood) (no wildcards).
- Pointer fields inside `@repr(C)` out-param structs use `u64` (8 bytes, align 8 on x64) so Blood `0.0.28` allows passing them as `mut` into `extern service` calls.
- Structs larger than 64 bytes omit `@derive(Copy)` to avoid accidental implicit copies.
