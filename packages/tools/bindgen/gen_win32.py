"""Generate windows_sys Blood FFI bindings, layout tests, and C SDK ABI checks from vendor/win32json.

Usage:
    python packages/tools/bindgen/gen_win32.py generate
    python packages/tools/bindgen/gen_win32.py check
    python packages/tools/bindgen/gen_win32.py add <Symbol> [Symbol ...] [--kind auto|function|struct|constant|enum] [--with-structs] [--no-generate] [--dry-run]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys
from dataclasses import dataclass
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[3]
MANIFEST_PATH = ROOT / "packages" / "tools" / "bindgen" / "manifest.json"
WIN32JSON_DIR = ROOT / "vendor" / "win32json"
WIN32JSON_API_DIR = WIN32JSON_DIR / "api"
ABI_CHECK_PATH = ROOT / "packages" / "tools" / "bindgen" / "generated" / "abi_check.c"
SYS_PKG_PATH = ROOT / "packages" / "libs" / "sys" / "package.blood"
SYS_DLLS_PATH = ROOT / "packages" / "libs" / "sys" / "src" / "dlls.blood"
LAYOUT_TESTS_PATH = ROOT / "packages" / "libs" / "sys" / "src" / "layout_tests.blood"
CORE_HANDLES_GEN_PATH = ROOT / "packages" / "libs" / "core" / "src" / "handles_gen.blood"

DOMAIN_NAMES: tuple[str, ...] = ("core", "crypto", "net", "ui", "gfx", "media")

DOMAIN_DEPS: dict[str, list[str]] = {
    "core": ["windows_core"],
    "crypto": ["windows_core", "windows_sys_core"],
    "net": ["windows_core"],
    "ui": ["windows_core", "windows_sys_core"],
    "gfx": ["windows_core", "windows_sys_core"],
    "media": ["windows_core"],
}

DOMAIN_DELAYLOAD_DLLS: dict[str, list[str]] = {
    "gfx": [
        "d3d11.dll",
        "d3d12.dll",
        "d3dcompiler_47.dll",
        "dcomp.dll",
        "d2d1.dll",
        "dwrite.dll",
        "dxgi.dll",
    ],
    "media": [
        "mfplat.dll",
        "mfreadwrite.dll",
        "mmdevapi.dll",
    ],
}

DOMAIN_DESCRIPTIONS: dict[str, str] = {
    "core": "Core Win32 FFI bindings (Foundation, Globalization, FileSystem, Security, System/*).",
    "crypto": "Win32 Cryptography and Credentials FFI bindings.",
    "net": "Win32 Networking and NetworkManagement FFI bindings.",
    "ui": "Win32 UI, GDI, DWM, COM, and OLE FFI bindings.",
    "gfx": "Win32 Graphics (D3D11/12, D2D1, DWrite, DComp, DXGI, WIC, OpenGL), Display, and WinRT Direct3D11 FFI bindings.",
    "media": "Win32 Media, MediaFoundation, Audio, WinRT, and XboxController FFI bindings.",
}

NATIVE_SCALARS: dict[str, str] = {
    "Void": "u8",
    "Boolean": "u8",
    "SByte": "i8",
    "Byte": "u8",
    "Int16": "i16",
    "UInt16": "u16",
    "Char": "u16",
    "Int32": "i32",
    "UInt32": "u32",
    "Int64": "i64",
    "UInt64": "u64",
    "IntPtr": "i64",
    "UIntPtr": "u64",
    "Single": "f32",
    "Double": "f64",
}

SCALAR_LAYOUT: dict[str, tuple[int, int]] = {
    "u8": (1, 1),
    "i8": (1, 1),
    "u16": (2, 2),
    "i16": (2, 2),
    "u32": (4, 4),
    "i32": (4, 4),
    "f32": (4, 4),
    "u64": (8, 8),
    "i64": (8, 8),
    "f64": (8, 8),
}

HANDLE_TYPES: dict[str, str] = {
    "HANDLE": "windows_core.Handle",
    "HWND": "windows_core.Hwnd",
    "HINSTANCE": "windows_core.Hinstance",
    "HMODULE": "windows_core.Hinstance",
    "HICON": "windows_core.Hicon",
    "HCURSOR": "windows_core.Hcursor",
    "HBRUSH": "windows_core.Hbrush",
    "HDC": "windows_core.Hdc",
    "HMENU": "windows_core.Hmenu",
    "HGDIOBJ": "windows_core.Hgdiobj",
    "HKEY": "windows_core.Hkey",
    "SC_HANDLE": "windows_core.ScHandle",
    "SERVICE_STATUS_HANDLE": "windows_core.ServiceStatusHandle",
    "PTP_POOL": "windows_core.PtpPool",
    "SOCKET": "windows_core.Socket",
    "HBITMAP": "windows_core.Hbitmap",
    "HGLRC": "windows_core.Hglrc",
    "BCRYPT_ALG_HANDLE": "windows_core.BcryptAlgHandle",
    "BCRYPT_HASH_HANDLE": "windows_core.BcryptHashHandle",
    "BCRYPT_KEY_HANDLE": "windows_core.BcryptKeyHandle",
    "DPI_AWARENESS_CONTEXT": "windows_core.DpiAwarenessContext",
    "HMONITOR": "windows_core.Hmonitor",
    "HWINEVENTHOOK": "windows_core.Hwineventhook",
    "HeapHandle": "windows_core.HeapHandle",
    "HPOWERNOTIFY": "windows_core.Hpowernotify",
    "HFONT": "windows_core.Hfont",
    "HRGN": "windows_core.Hrgn",
    "HRSRC": "windows_core.Hrsrc",
    "HCERTSTORE": "windows_core.Hcertstore",
    "HCERTCHAINENGINE": "windows_core.Hcertchainengine",
    "HDROP": "windows_core.Hdrop",
    "HIMC": "windows_core.Himc",
    "HKL": "windows_core.Hkl",
    "HSTRING": "windows_core.Hstring",
    "CreatedHDC": "windows_core.Hdc",
    "FindFileHandle": "windows_core.FindFileHandle",
}

# Legacy Blood struct names where existing v0.3.0 casing differs from `auto_struct_name()`.
STRUCT_NAME_OVERRIDES: dict[str, str] = {
    "FILETIME": "FileTime",
    "SYSTEMTIME": "SystemTime",
    "BITMAPFILEHEADER": "BitmapFileHeader",
    "BITMAPINFOHEADER": "BitmapInfoHeader",
    "RGBQUAD": "RgbQuad",
    "BITMAPINFO": "BitmapInfo",
    "MONITORINFO": "MonitorInfo",
    "MONITORINFOEXW": "MonitorInfoExW",
    "DISPLAY_DEVICEW": "DisplayDeviceW",
    "DEVMODEW": "DevModeW",
    "WINDOWPLACEMENT": "WindowPlacement",
    "CURSORINFO": "CursorInfo",
    "FILE_DISPOSITION_INFO": "FileDispositionInfoData",
    "BROWSEINFOW": "BrowseInfoW",
    "PAINTSTRUCT": "PaintStruct",
    "WIN32_FIND_DATAW": "Win32FindDataW",
    "WSAData": "WsaData",
    "SOCKADDR": "SockAddr",
    "SOCKADDR_IN": "SockAddrIn",
    "ADDRINFOA": "AddrInfoA",
    "ADDRINFOW": "AddrInfoW",
    "PROCESSENTRY32W": "ProcessEntry32W",
    "MODULEENTRY32W": "ModuleEntry32W",
    "THREADENTRY32": "ThreadEntry32",
    "OSVERSIONINFOEXW": "OsVersionInfoExW",
    "SERVICE_TABLE_ENTRYW": "ServiceTableEntryW",
    "STARTUPINFOW": "StartupInfoW",
    "D2D_MATRIX_3X2_F": "D2dMatrix3x2f",
    "WICRect": "WicRect",
    "D3D11_DEPTH_STENCILOP_DESC": "D3d11DepthStencilOpDesc",
    "PIXELFORMATDESCRIPTOR": "PixelFormatDescriptor",
    "WSAPOLLFD": "WsaPollFd",
    "NOTIFYICONDATAW": "NotifyIconDataW",
    "RAWINPUTDEVICE": "RawInputDevice",
    "RAWINPUTHEADER": "RawInputHeader",
    "WAVEFORMATEX": "WaveFormatEx",
    "XINPUT_GAMEPAD": "XInputGamepad",
    "XINPUT_STATE": "XInputState",
    "XINPUT_VIBRATION": "XInputVibration",
    "XINPUT_CAPABILITIES": "XInputCapabilities",
    "WNDCLASSEXW": "WndClassExW",
    "WNDCLASSW": "WndClassW",
    "NCCALCSIZE_PARAMS": "NcCalcSizeParams",
    "TRACKMOUSEEVENT": "TrackMouseEvent",
    "CANDIDATEFORM": "CandidateForm",
    "COMPOSITIONFORM": "CompositionForm",
    "DISPLAYCONFIG_DEVICE_INFO_HEADER": "DisplayConfigDeviceInfoHeader",
    "OPENFILENAMEW": "OpenFileNameW",
    "MOUSEINPUT": "MouseInput",
    "KEYBDINPUT": "KeybdInput",
    "HARDWAREINPUT": "HardwareInput",
    "RAWINPUTDEVICELIST": "RawInputDeviceList",
    "CREDENTIAL_ATTRIBUTEW": "CredentialAttributeW",
    "CREDENTIALW": "CredentialW",
    "RTL_SRWLOCK": "RtlSrwLock",
    "JOBOBJECT_BASIC_LIMIT_INFORMATION": "JobObjectBasicLimitInfo",
    "JOBOBJECT_EXTENDED_LIMIT_INFORMATION": "JobObjectExtendedLimitInfo",
    "TPMPARAMS": "TpmParams",
    "SHFILEOPSTRUCTW": "ShFileOpStructW",
    "SHELLEXECUTEINFOW": "ShellExecuteInfoW",
    "SHQUERYRBINFO": "ShQueryRbInfo",
    "BLENDFUNCTION": "BlendFunction",
    "CRYPTOAPI_BLOB": "CryptoApiBlob",
    "CRYPTPROTECT_PROMPTSTRUCT": "CryptProtectPromptStruct",
    "INITCOMMONCONTROLSEX": "InitCommonControlsEx",
    "MEMORYSTATUSEX": "MemoryStatusEx",
}

# Populated dynamically from `manifest.json` by `register_manifest_structs()`.
STRUCT_NAMES: dict[str, str] = {}
STRUCT_NAMESPACES: dict[str, str] = {}

C_STRUCT_TYPE_OVERRIDES: dict[str, str] = {
    "WSAData": "WSADATA",
    "CRYPTOAPI_BLOB": "DATA_BLOB",
}

# Structs where win32json's PackingSize disagrees with Windows SDK x64 headers.
# WAVEHDR: mmsyscom.h calls poppack.h at line 312 before mmeapi.h defines WAVEHDR (align = 8).
STRUCT_PACKING_OVERRIDES: dict[str, int] = {
    "WAVEHDR": 0,
}

# Only enums where Blood intentionally diverges from win32json's IntegerBase (or WAIT_EVENT).
ENUM_BASE_OVERRIDE: dict[str, str] = {
    "WAIT_EVENT": "u32",
    "SHOW_WINDOW_CMD": "i32",
    "SYSTEM_METRICS_INDEX": "i32",
    "D2D1_FACTORY_TYPE": "i32",
    "D2D1_DEBUG_LEVEL": "i32",
    "ADDRESS_FAMILY": "u16",
    "GET_STOCK_OBJECT_FLAGS": "i32",
    "BI_COMPRESSION": "u32",
    "INTERNET_PORT": "u16",
    "XINPUT_DEVTYPE": "u8",
    "XINPUT_DEVSUBTYPE": "u8",
    "SHGFI_FLAGS": "u32",
}

# Legacy Blood extern service names where existing v0.3.0 casing differs from auto PascalCase.
DLL_SERVICE_NAME_OVERRIDES: dict[str, str] = {
    "WS2_32.dll": "Ws2_32",
    "D3DCOMPILER_47.dll": "D3dCompiler",
    "OPENGL32.dll": "OpenGl32",
    "bcrypt.dll": "BCrypt",
    "WINHTTP.dll": "WinHttp",
    "XINPUTUAP.dll": "XInput",
    "dcomp.dll": "DComp",
    "api-ms-win-shcore-scaling-l1-1-1.dll": "Shcore",
    "POWRPROF.dll": "PowrProf",
    "IPHLPAPI.dll": "IpHlpApi",
    "COMCTL32.dll": "ComCtl32",
    "OLEAUT32.dll": "OleAut32",
    "WINMM.dll": "WinMm",
    "MMDevAPI.dll": "MmDevApi",
    "MFPlat.dll": "MfPlat",
    "MFReadWrite.dll": "MfReadWrite",
    "api-ms-win-core-winrt-l1-1-0.dll": "WinRt",
    "api-ms-win-core-winrt-string-l1-1-0.dll": "WinRtString",
    "dbghelp.dll": "DbgHelp",
    "WINTRUST.dll": "WinTrust",
    "UXTHEME.dll": "UxTheme",
}

# Only DLLs whose Windows SDK import library name is not `dll.removesuffix(".dll").lower()`.
DLL_LINK_LIB_OVERRIDES: dict[str, str] = {
    "D3DCOMPILER_47.dll": "d3dcompiler",
    "XINPUTUAP.dll": "xinput",
    "api-ms-win-shcore-scaling-l1-1-1.dll": "shcore",
    "api-ms-win-core-winrt-l1-1-0.dll": "runtimeobject",
    "api-ms-win-core-winrt-string-l1-1-0.dll": "runtimeobject",
}

_NON_HANDLE_TYPEDEFS: set[str] = {
    "PWSTR",
    "PSTR",
    "BSTR",
    "HRESULT",
    "BOOL",
    "NTSTATUS",
    "FARPROC",
    "BCRYPT_HANDLE",
    "HRAWINPUT",
    "PSID",
    "PSECURITY_DESCRIPTOR",
    "LPPROC_THREAD_ATTRIBUTE_LIST",
    "HCRYPTPROV_LEGACY",
}

_AUTO_HANDLES: dict[str, str] = {}

REQUIRED_OUT_PARAMS: set[tuple[str, str]] = {
    ("RegQueryValueExW", "lpType"),
    ("RegQueryValueExW", "lpcbData"),
    ("RegEnumValueW", "lpType"),
    ("RegCreateKeyExW", "lpdwDisposition"),
    ("ReadFile", "lpNumberOfBytesRead"),
    ("WriteFile", "lpNumberOfBytesWritten"),
    ("accept", "addr"),
    ("accept", "addrlen"),
    ("ID3D11DeviceContext.Map", "pMappedResource"),
    ("BCryptGetProperty", "pcbResult"),
    ("BCryptEncrypt", "pcbResult"),
    ("BCryptDecrypt", "pcbResult"),
    ("BCryptOpenAlgorithmProvider", "phAlgorithm"),
    ("BCryptCreateHash", "phHash"),
    ("BCryptGenerateSymmetricKey", "phKey"),
    ("CreatePipe", "hReadPipe"),
    ("CreatePipe", "hWritePipe"),
    ("GetQueuedCompletionStatus", "lpNumberOfBytesTransferred"),
    ("GetQueuedCompletionStatus", "lpCompletionKey"),
    ("GetQueuedCompletionStatus", "lpOverlapped"),
    ("GetOverlappedResult", "lpNumberOfBytesTransferred"),
    ("OpenProcessToken", "TokenHandle"),
    ("LookupPrivilegeValueW", "lpLuid"),
    ("AdjustTokenPrivileges", "NewState"),
    ("GetTokenInformation", "ReturnLength"),
    ("GetRawInputData", "pcbSize"),
    ("ioctlsocket", "argp"),
    ("WinHttpQueryDataAvailable", "lpdwNumberOfBytesAvailable"),
    ("WinHttpReadData", "lpdwNumberOfBytesRead"),
    ("WinHttpQueryHeaders", "lpdwBufferLength"),
    ("WinHttpQueryHeaders", "lpdwIndex"),
    ("getsockopt", "optlen"),
    ("IFileDialog.Advise", "pdwCookie"),
    ("IFileDialog.GetResult", "ppsi"),
    ("IMMDeviceEnumerator.GetDefaultAudioEndpoint", "ppEndpoint"),
    ("IMMDevice.Activate", "ppInterface"),
    ("IMMDevice.GetState", "pdwState"),
    ("IAudioClient.GetBufferSize", "pNumBufferFrames"),
    ("IAudioClient.GetMixFormat", "ppDeviceFormat"),
    ("IAudioRenderClient.GetBuffer", "ppData"),
    ("IAudioCaptureClient.GetNextPacketSize", "pNumFramesInNextPacket"),
    ("DCompositionCreateDevice", "dcompositionDevice"),
    ("IDCompositionDevice.CreateTargetForHwnd", "target"),
    ("IDCompositionDevice.CreateVisual", "visual"),
    ("IDXGIFactory2.CreateSwapChainForHwnd", "ppSwapChain"),
    ("ID3D12Device.CreateCommandList", "ppCommandList"),
    ("ID3D12Device.CreateDescriptorHeap", "ppvHeap"),
    ("GetSystemTimes", "lpIdleTime"),
    ("GetSystemTimes", "lpKernelTime"),
    ("GetSystemTimes", "lpUserTime"),
    ("IsWow64Process2", "pNativeMachine"),
    ("SHGetFileInfoW", "psfi"),
}

CONST_INPUT_PARAMS: set[tuple[str, str]] = {
    ("RegCreateKeyExW", "lpClass"),
    ("CreateProcessW", "lpStartupInfo"),
    ("BCryptCreateHash", "pbSecret"),
}

NON_OPTIONAL_CONST_PARAMS: set[tuple[str, str]] = {
    ("ID2D1RenderTarget.Clear", "clearColor"),
    ("getaddrinfo", "pHints"),
    ("GetAddrInfoW", "pHints"),
    ("D3D11CreateDeviceAndSwapChain", "pSwapChainDesc"),
}

OPTIONAL_GUID_PTR_PARAMS: set[tuple[str, str]] = {
    ("IWICImagingFactory.CreateDecoderFromFilename", "pguidVendor"),
    ("CryptCATAdminAcquireContext", "pgSubsystem"),
    ("CryptCATAdminAcquireContext2", "pgSubsystem"),
}

OPTIONAL_CONST_STRUCT_PTR_PARAMS: set[tuple[str, str]] = {
    ("ID2D1RenderTarget.DrawBitmap", "destinationRectangle"),
    ("ID2D1RenderTarget.DrawBitmap", "sourceRectangle"),
    ("ID2D1RenderTarget.CreateBitmapFromWicBitmap", "bitmapProperties"),
    ("ID2D1RenderTarget.CreateLinearGradientBrush", "brushProperties"),
    ("ID2D1RenderTarget.CreateRadialGradientBrush", "brushProperties"),
    ("ID2D1RenderTarget.CreateLayer", "size"),
    ("ID3D11Device.CreateBuffer", "pInitialData"),
    ("ID3D11Device.CreateTexture2D", "pInitialData"),
}

OPAQUE_OPT_PTR_PARAMS: set[tuple[str, str]] = {
    ("D3DCompile", "pDefines"),
    ("ID3D11Device.CreateRenderTargetView", "pDesc"),
    ("ID3D11Device.CreateDepthStencilView", "pDesc"),
    ("ID3D11Device.CreateShaderResourceView", "pDesc"),
    ("ID2D1Bitmap.CopyFromMemory", "dstRect"),
    ("BCryptEncrypt", "pPaddingInfo"),
    ("BCryptDecrypt", "pPaddingInfo"),
    ("WinHttpSendRequest", "lpOptional"),
    ("WinHttpQueryHeaders", "lpBuffer"),
    ("GetRawInputData", "pData"),
    ("ID3D12Device.CreateRenderTargetView", "pDesc"),
    ("ID3D12GraphicsCommandList.OMSetRenderTargets", "pRenderTargetDescriptors"),
    ("ID3D12GraphicsCommandList.OMSetRenderTargets", "pDepthStencilDescriptor"),
    ("IDXGIFactory2.CreateSwapChainForHwnd", "pFullscreenDesc"),
    ("CreateNamedPipeW", "lpSecurityAttributes"),
    ("CreatePipe", "lpPipeAttributes"),
    ("CreateFileMappingW", "lpFileMappingAttributes"),
    ("AdjustTokenPrivileges", "PreviousState"),
    ("AdjustTokenPrivileges", "ReturnLength"),
    ("GetTokenInformation", "TokenInformation"),
    ("IMMDevice.Activate", "pActivationParams"),
    ("IAudioClient.Initialize", "AudioSessionGuid"),
    ("ID3D11DeviceContext.OMSetBlendState", "BlendFactor"),
    ("ReadDirectoryChangesW", "lpBytesReturned"),
    ("ReadDirectoryChangesW", "lpOverlapped"),
    ("OleInitialize", "pvReserved"),
}

FLOAT_SLICE_PARAMS: set[tuple[str, str]] = {
    ("ID3D11DeviceContext.ClearRenderTargetView", "ColorRGBA"),
    ("ID3D12GraphicsCommandList.ClearRenderTargetView", "ColorRGBA"),
}

OPTIONAL_RAW_OUT_BUF_PARAMS: set[tuple[str, str]] = {
    ("RegEnumKeyExW", "lpClass"),
    ("RegEnumValueW", "lpData"),
    ("GetRawInputDeviceList", "pRawInputDeviceList"),
    ("BCryptEncrypt", "pbIV"),
    ("BCryptDecrypt", "pbIV"),
    ("BCryptCreateHash", "pbHashObject"),
    ("BCryptGenerateSymmetricKey", "pbKeyObject"),
    ("GetEnvironmentVariableW", "lpBuffer"),
    ("DragQueryFileW", "lpszFile"),
    ("EnumServicesStatusExW", "lpServices"),
    ("QueryServiceConfig2W", "lpBuffer"),
    ("LookupAccountSidW", "Name"),
    ("LookupAccountSidW", "ReferencedDomainName"),
    ("LookupPrivilegeNameW", "lpName"),
    ("QueryServiceStatusEx", "lpBuffer"),
    ("GetPerTcpConnectionEStats", "Rw"),
    ("GetPerTcpConnectionEStats", "Ros"),
    ("GetPerTcpConnectionEStats", "Rod"),
    ("GetPerTcp6ConnectionEStats", "Rw"),
    ("GetPerTcp6ConnectionEStats", "Ros"),
    ("GetPerTcp6ConnectionEStats", "Rod"),
    ("CryptCATAdminCalcHashFromFileHandle", "pbHash"),
    ("CryptCATAdminCalcHashFromFileHandle2", "pbHash"),
}

BYTE_SLICE_PARAMS: dict[tuple[str, str], bool] = {
    ("ReadFile", "lpBuffer"): False,
    ("WriteFile", "lpBuffer"): True,
    ("send", "buf"): True,
    ("recv", "buf"): False,
    ("setsockopt", "optval"): True,
    ("D3DCompile", "pSrcData"): True,
    ("ID2D1RenderTarget.CreateBitmap", "srcData"): True,
    ("ID2D1Bitmap.CopyFromMemory", "srcData"): True,
    ("BCryptGenRandom", "pbBuffer"): False,
    ("BCryptGetProperty", "pbOutput"): False,
    ("BCryptSetProperty", "pbInput"): True,
    ("BCryptHashData", "pbInput"): True,
    ("BCryptFinishHash", "pbOutput"): False,
    ("BCryptGenerateSymmetricKey", "pbSecret"): True,
    ("BCryptEncrypt", "pbInput"): True,
    ("BCryptEncrypt", "pbOutput"): False,
    ("BCryptDecrypt", "pbInput"): True,
    ("BCryptDecrypt", "pbOutput"): False,
    ("sendto", "buf"): True,
    ("recvfrom", "buf"): False,
    ("getsockopt", "optval"): False,
    ("WinHttpReadData", "lpBuffer"): False,
    ("ReadDirectoryChangesW", "lpBuffer"): False,
    ("SetPerTcpConnectionEStats", "Rw"): True,
    ("SetPerTcp6ConnectionEStats", "Rw"): True,
    ("CryptCATAdminEnumCatalogFromHash", "pbHash"): True,
}

# SYSTEM_INFO begins with a 4-byte anonymous union:
#   { DWORD dwOemId; struct { WORD wProcessorArchitecture; WORD wReserved; }; }.
# Blood models the x64 struct branch explicitly; abi_check.c verifies every offset against <windows.h>.
STRUCT_UNION_EXPANSIONS: dict[tuple[str, str], list[tuple[str, str, str, str]]] = {
    ("SYSTEM_INFO", "Anonymous"): [
        ("w_processor_architecture", "u16", "0", "wProcessorArchitecture"),
        ("w_reserved", "u16", "0", "wReserved"),
    ],
    ("SOCKADDR_IN", "sin_addr"): [
        ("sin_addr", "u32", "0", "sin_addr.S_un.S_addr"),
    ],
    ("INPUT", "Anonymous"): [
        ("mi", "MouseInput", "MouseInput {}", "mi"),
    ],
    ("D2D_MATRIX_3X2_F", "Anonymous"): [
        ("m11", "f32", "0.0", "_11"),
        ("m12", "f32", "0.0", "_12"),
        ("m21", "f32", "0.0", "_21"),
        ("m22", "f32", "0.0", "_22"),
        ("dx", "f32", "0.0", "_31"),
        ("dy", "f32", "0.0", "_32"),
    ],
    ("OVERLAPPED", "Anonymous"): [
        ("offset", "u32", "0", "Offset"),
        ("offset_high", "u32", "0", "OffsetHigh"),
    ],
    ("NOTIFYICONDATAW", "Anonymous"): [
        ("u_timeout_or_version", "u32", "0", "uVersion"),
    ],
    ("MONITORINFOEXW", "monitorInfo"): [
        ("cb_size", "u32", "0", "cbSize"),
        ("rc_monitor", "windows_sys.win32.foundation.Rect", "windows_sys.win32.foundation.Rect {}", "rcMonitor"),
        ("rc_work", "windows_sys.win32.foundation.Rect", "windows_sys.win32.foundation.Rect {}", "rcWork"),
        ("dw_flags", "u32", "0", "dwFlags"),
    ],
    ("DEVMODEW", "Anonymous1"): [
        ("dm_position", "windows_sys.win32.foundation.Point", "windows_sys.win32.foundation.Point {}", "dmPosition"),
        ("dm_display_orientation", "u32", "0", "dmDisplayOrientation"),
        ("dm_display_fixed_output", "u32", "0", "dmDisplayFixedOutput"),
    ],
    ("DEVMODEW", "Anonymous2"): [
        ("dm_display_flags", "u32", "0", "dmDisplayFlags"),
    ],
    ("REASON_CONTEXT", "Reason"): [
        ("localized_reason_module", "windows_core.Hinstance", "windows_core.Hinstance { raw: 0 }", "Reason.Detailed.LocalizedReasonModule"),
        ("localized_reason_id", "u32", "0", "Reason.Detailed.LocalizedReasonId"),
        ("reason_string_count", "u32", "0", "Reason.Detailed.ReasonStringCount"),
        ("reason_strings", "u64", "0", "Reason.Detailed.ReasonStrings"),
    ],
    ("SHELLEXECUTEINFOW", "Anonymous"): [
        ("h_icon", "windows_core.Handle", "windows_core.Handle { raw: 0 }", "hIcon"),
    ],
    ("MIB_TCPROW_LH", "Anonymous"): [
        ("dw_state", "u32", "0", "dwState"),
    ],
    ("IN6_ADDR", "u"): [
        ("word", "[u16; 8]", "[0; 8]", "u.Word"),
    ],
    ("PDH_FMT_COUNTERVALUE", "Anonymous"): [
        ("double_value", "f64", "0.0", "doubleValue"),
    ],
    ("WINTRUST_DATA", "Anonymous"): [
        ("p_file", "u64", "0", "pFile"),
    ],
}

MAX_COPY_STRUCT_BYTES = 64

CONSTANT_TYPE_OVERRIDES: dict[str, str] = {
    "INVALID_HANDLE_VALUE": "u64",
    "INVALID_SOCKET": "u64",
    "HKEY_CLASSES_ROOT": "u64",
    "HKEY_CURRENT_USER": "u64",
    "HKEY_LOCAL_MACHINE": "u64",
    "HKEY_USERS": "u64",
    "HKEY_CURRENT_CONFIG": "u64",
    "HWND_MESSAGE": "u64",
    "DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2": "windows_core.DpiAwarenessContext",
    "IDC_ARROW": "u64",
    "IDC_HAND": "u64",
    "IDC_SIZEWE": "u64",
    "IDC_SIZENS": "u64",
    "VS_FFI_SIGNATURE": "u32",
}

# Rename enum/constant Blood identifiers that collide with structs in the same namespace.
CONST_BLOOD_NAME_OVERRIDES: dict[str, str] = {
    "TokenUser": "TOKEN_USER",
    "TokenPrivileges": "TOKEN_PRIVILEGES",
    "TokenElevation": "TOKEN_ELEVATION",
    "TokenIntegrityLevel": "TOKEN_INTEGRITY_LEVEL",
    "SystemProcessInformation": "SYSTEM_PROCESS_INFORMATION",
    "ProcessBasicInformation": "PROCESS_BASIC_INFORMATION",
}

# Typed Blood aliases for polymorphic Win32 DLL exports (avoids C shims and std.Unsafe).
EXTRA_FUNCTION_ALIASES: dict[str, list[dict[str, Any]]] = {
    "windows_sys.win32.system.process_status": [
        {
            "c_name": "K32GetProcessMemoryInfo",
            "method_name": "k32_get_process_memory_info_ex",
            "dll_import": "KERNEL32.dll",
            "doc": "Win32 `K32GetProcessMemoryInfo` (`KERNEL32.dll`) typed for `PROCESS_MEMORY_COUNTERS_EX`.",
            "params": [
                ("process", "windows_core.Handle", "windows_core.Handle", "process"),
                (
                    "ppsmem_counters",
                    "mut ppsmem_counters: windows_sys.win32.system.process_status.ProcessMemoryCountersEx",
                    "mut ppsmem_counters: ProcessMemoryCountersEx",
                    "mut ppsmem_counters",
                ),
                ("cb", "u32", "u32", "cb"),
            ],
            "ret_type": "i32",
        },
    ],
    "windows_sys.win32.ui.windows_and_messaging": [
        {
            "c_name": "LoadCursorW",
            "method_name": "load_cursor_id_w",
            "dll_import": "USER32.dll",
            "doc": "Win32 `LoadCursorW` (`USER32.dll`) typed for integer cursor resource IDs (`IDC_*`).",
            "params": [
                ("h_instance", "windows_core.Hinstance", "windows_core.Hinstance", "h_instance"),
                ("lp_cursor_id", "u64", "u64", "lp_cursor_id"),
            ],
            "ret_type": "windows_core.Hcursor",
        },
    ],
}

SCALAR_TYPEDEF_OVERRIDES: dict[str, str] = {
    "LARGE_INTEGER": "i64",
    "ULARGE_INTEGER": "u64",
}

BLOOD_KEYWORDS = {
    "in", "out", "type", "fn", "let", "mut", "move", "match", "if", "else",
    "loop", "for", "while", "return", "break", "continue", "region", "recur",
    "test", "view",
}


@dataclass(frozen=True)
class FieldSpec:
    blood_name: str
    c_name: str
    blood_type: str
    default_expr: str
    size: int
    align: int


@dataclass(frozen=True)
class StructSpec:
    c_name: str
    blood_name: str
    namespace: str
    fields: list[FieldSpec]
    size: int
    align: int
    packing: int = 0


@dataclass(frozen=True)
class ConstSpec:
    c_name: str
    blood_type: str
    blood_value: str
    c_value_expr: str
    doc: str = ""
    blood_name: str = ""


@dataclass(frozen=True)
class ParamSpec:
    name: str
    raw_decl: str
    fn_decl: str
    call_arg: str


@dataclass(frozen=True)
class FunctionSpec:
    c_name: str
    method_name: str
    dll_import: str
    service_name: str
    module_ns: str
    params: list[ParamSpec]
    ret_type: str | None


@dataclass(frozen=True)
class ComMethodSpec:
    iface_c_name: str
    iface_blood_name: str
    method_c_name: str
    method_name: str
    vtbl_const: str
    slot: int
    params: list[ParamSpec]
    ret_type: str | None


@dataclass(frozen=True)
class ComInterfaceSpec:
    c_name: str
    blood_name: str
    namespace: str
    guid_str: str
    iid_const: str
    methods: list[ComMethodSpec]


@dataclass(frozen=True)
class ComClassSpec:
    c_name: str
    clsid_const: str
    guid_str: str
    namespace: str


def parse_guid(guid_str: str) -> tuple[int, int, int, list[int]]:
    parts = guid_str.strip().split("-")
    if len(parts) != 5:
        raise ValueError(f"Invalid GUID string: {guid_str}")
    data1 = int(parts[0], 16)
    data2 = int(parts[1], 16)
    data3 = int(parts[2], 16)
    tail = parts[3] + parts[4]
    if len(tail) != 16:
        raise ValueError(f"Invalid GUID tail: {guid_str}")
    data4 = [int(tail[i : i + 2], 16) for i in range(0, 16, 2)]
    return data1, data2, data3, data4


def format_blood_guid(guid_str: str) -> str:
    d1, d2, d3, d4 = parse_guid(guid_str)
    d4_str = ", ".join(f"0x{b:02X}" for b in d4)
    return (
        f"windows_core.Guid {{ data1: 0x{d1:08X}, data2: 0x{d2:04X}, "
        f"data3: 0x{d3:04X}, data4: [{d4_str}] }}"
    )


def format_c_guid(guid_str: str) -> str:
    d1, d2, d3, d4 = parse_guid(guid_str)
    d4_str = ", ".join(f"0x{b:02X}" for b in d4)
    return f"{{ 0x{d1:08X}U, 0x{d2:04X}U, 0x{d3:04X}U, {{ {d4_str} }} }}"


def to_snake_case(name: str) -> str:
    s1 = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    s2 = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1)
    snake = s2.lower()
    if snake in BLOOD_KEYWORDS:
        return f"r#{snake}"
    return snake


def align_up(offset: int, alignment: int) -> int:
    return (offset + alignment - 1) & ~(alignment - 1)


def compute_struct_layout(fields: list[FieldSpec], packing: int = 0) -> tuple[int, int]:
    offset = 0
    max_align = 1
    for field in fields:
        eff_align = min(field.align, packing) if packing > 0 else field.align
        offset = align_up(offset, eff_align)
        offset += field.size
        max_align = max(max_align, eff_align)
    return align_up(offset, max_align), max_align


def load_manifest() -> dict[str, Any]:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def api_filename_to_namespace_and_output(api_file: str) -> tuple[str, str]:
    """Derive Blood namespace and output path from a win32json filename (e.g. `Graphics.Direct3D11.json`)."""
    stem = api_file[:-5] if api_file.lower().endswith(".json") else api_file
    parts = [re.sub(r"direct(\d+)_d", r"direct\1d", to_snake_case(seg)) for seg in stem.split(".")]
    ns = "windows_sys.win32." + ".".join(parts)
    out = "packages/libs/sys/src/win32/" + "/".join(parts) + ".blood"
    return ns, out


def classify_module_domain(module_key: str) -> str:
    """Partition a manifest module key into one of the 6 acyclic domain sub-packages."""
    if module_key in ("Win32.Security.Cryptography", "Win32.Security.Credentials"):
        return "crypto"
    if module_key.startswith("Win32.Networking.") or module_key.startswith("Win32.NetworkManagement."):
        return "net"
    if module_key == "Win32.UI.Input.XboxController":
        return "media"
    if module_key == "Win32.System.WinRT.Direct3D11":
        return "gfx"
    if module_key == "Win32.Media" or module_key.startswith("Win32.Media.") or module_key == "Win32.System.WinRT":
        return "media"
    if (
        module_key in ("Win32.Graphics.Gdi", "Win32.Graphics.Dwm")
        or module_key.startswith("Win32.UI.")
        or module_key == "Win32.System.Com"
        or module_key.startswith("Win32.System.Com.")
        or module_key == "Win32.System.Ole"
    ):
        return "ui"
    if module_key.startswith("Win32.Graphics.") or module_key == "Win32.Devices.Display":
        return "gfx"
    return "core"


_WIN32_REF_RE = re.compile(r"\bwindows_sys\.(win32\.[a-z0-9_.]+)")
_WIN32_SVC_RE = re.compile(r"\bwindows_sys\.(?!win32\.)([A-Z][A-Za-z0-9_]*)")


def rewrite_windows_sys_namespace(
    text: str,
    domain: str,
    ns_to_domain: dict[str, str],
) -> str:
    """Rewrite umbrella `windows_sys.*` references to domain-scoped `windows_sys_<domain>.*`."""

    def _replace_win32(match: re.Match[str]) -> str:
        tail = match.group(1)
        parts = tail.split(".")
        if parts[-1] == "":
            ns_tail = tail.rstrip(".")
        elif parts[-1][0].isupper():
            ns_tail = ".".join(parts[:-1])
        else:
            ns_tail = tail
        full_ns = f"windows_sys.{ns_tail}"
        target_domain = ns_to_domain.get(full_ns, domain)
        return f"windows_sys_{target_domain}.{tail}"

    text = _WIN32_REF_RE.sub(_replace_win32, text)
    text = _WIN32_SVC_RE.sub(lambda m: f"windows_sys_{domain}.{m.group(1)}", text)
    return text


def blood_struct_name(c_name: str) -> str:
    return STRUCT_NAMES.get(c_name) or STRUCT_NAME_OVERRIDES.get(c_name) or auto_struct_name(c_name)


def register_manifest_structs(manifest: dict[str, Any]) -> None:
    """Populate `STRUCT_NAMES` and `STRUCT_NAMESPACES` dynamically from `manifest.json`."""
    STRUCT_NAMES.clear()
    STRUCT_NAMESPACES.clear()
    for cfg in manifest["modules"].values():
        ns = cfg["namespace"]
        for s_name in cfg.get("structs", []):
            STRUCT_NAMES[s_name] = STRUCT_NAME_OVERRIDES.get(s_name) or auto_struct_name(s_name)
            STRUCT_NAMESPACES[s_name] = ns


def resolve_dll_link_lib(dll_import: str) -> str:
    if dll_import in DLL_LINK_LIB_OVERRIDES:
        return DLL_LINK_LIB_OVERRIDES[dll_import]
    return dll_import[:-4].lower() if dll_import.lower().endswith(".dll") else dll_import.lower()


def resolve_dll_service_name(dll_import: str) -> str:
    if dll_import in DLL_SERVICE_NAME_OVERRIDES:
        return DLL_SERVICE_NAME_OVERRIDES[dll_import]
    stem = dll_import[:-4] if dll_import.lower().endswith(".dll") else dll_import
    parts = [seg for seg in re.split(r"[^A-Za-z0-9]+", stem) if seg]
    return "".join(seg[0].upper() + seg[1:].lower() if seg.isupper() else seg[0].upper() + seg[1:] for seg in parts)


def is_function_pointer(ref_name: str, types: dict[str, Any]) -> bool:
    td = types.get(ref_name)
    return bool(td and td.get("Kind") == "FunctionPointer")


def resolve_enum_base(ref_name: str, types: dict[str, Any]) -> str | None:
    if ref_name in ENUM_BASE_OVERRIDE:
        return ENUM_BASE_OVERRIDE[ref_name]
    td = types.get(ref_name)
    if td and td.get("Kind") == "Enum":
        return NATIVE_SCALARS[td["IntegerBase"]]
    return None


def resolve_handle_type(
    ref_name: str,
    types: dict[str, Any],
    auto_handles: dict[str, str] | None = None,
) -> str | None:
    if ref_name in HANDLE_TYPES:
        return HANDLE_TYPES[ref_name]
    if ref_name in _NON_HANDLE_TYPEDEFS or ref_name in SCALAR_TYPEDEF_OVERRIDES:
        return None
    td = types.get(ref_name)
    if not td or td.get("Kind") != "NativeTypedef":
        return None
    base = td.get("Def") or {}
    base_kind = base.get("Kind")
    is_ptr_sized = base_kind == "PointerTo" or (base_kind == "Native" and base.get("Name") in ("IntPtr", "UIntPtr"))
    if not is_ptr_sized:
        return None
    is_win32_handle = (
        td.get("InvalidHandleValues") is not None
        or bool(td.get("FreeFunc"))
        or bool(td.get("AlsoUsableFor"))
        or (ref_name.startswith("H") and ref_name.isupper())
    )
    if not is_win32_handle:
        return None
    bt = f"windows_core.{auto_struct_name(ref_name)}"
    target = _AUTO_HANDLES if auto_handles is None else auto_handles
    target[ref_name] = bt
    return bt


def collect_linked_libs(manifest: dict[str, Any] | None = None) -> list[str]:
    """Return sorted unique Windows SDK import library names referenced by `manifest.json`."""
    if manifest is None:
        manifest = load_manifest()
    _, per_api = load_global_index(manifest)
    libs: set[str] = set()
    for cfg in manifest["modules"].values():
        api_fns = per_api[cfg["api"]]["functions"]
        for fn_name in cfg.get("functions", []):
            fn_def = api_fns.get(fn_name)
            if fn_def:
                libs.add(resolve_dll_link_lib(fn_def["DllImport"]))
    return sorted(libs)


def read_submodule_provenance() -> tuple[str, str]:
    version_path = WIN32JSON_DIR / "version.txt"
    if not WIN32JSON_API_DIR.is_dir() or not version_path.exists():
        raise FileNotFoundError(
            f"Missing win32json submodule at {WIN32JSON_DIR}; run 'git submodule update --init --recursive'"
        )
    version = version_path.read_text(encoding="utf-8").strip()
    proc = subprocess.run(
        ["git", "-C", str(WIN32JSON_DIR), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip(), version


def load_global_index(manifest: dict[str, Any]) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    register_manifest_structs(manifest)
    arch = manifest["metadata"]["arch"]
    global_types: dict[str, Any] = {}
    per_api: dict[str, dict[str, Any]] = {}
    api_files = sorted({cfg["api"] for cfg in manifest["modules"].values()})
    for filename in api_files:
        path = WIN32JSON_API_DIR / filename
        if not path.exists():
            raise FileNotFoundError(
                f"Missing metadata file {path}; run 'git submodule update --init --recursive'"
            )
        doc = json.loads(path.read_text(encoding="utf-8"))
        types: dict[str, Any] = {}
        constants: dict[str, Any] = {}
        functions: dict[str, Any] = {}
        for entry in doc.get("Types", []):
            archs = entry.get("Architectures") or []
            if archs and arch not in archs:
                continue
            types[entry["Name"]] = entry
            global_types[entry["Name"]] = entry
        for entry in doc.get("Constants", []):
            constants[entry["Name"]] = entry
        for entry in doc.get("Functions", []):
            archs = entry.get("Architectures") or []
            if archs and arch not in archs:
                continue
            functions[entry["Name"]] = entry
        per_api[filename] = {"types": types, "constants": constants, "functions": functions}
    return global_types, per_api


def default_value_for_type(blood_type: str) -> str:
    if blood_type == "windows_core.Guid":
        return "windows_core.Guid {}"
    if blood_type in HANDLE_TYPES.values() or blood_type in _AUTO_HANDLES.values():
        return f"{blood_type} {{ raw: 0 }}"
    if blood_type.startswith("windows_sys.") or blood_type in STRUCT_NAMES.values():
        return f"{blood_type} {{}}"
    if blood_type.startswith("Option<"):
        return ".None"
    if blood_type.startswith("std.ffi.CFn<"):
        return "std.ffi.CFn.null()"
    if blood_type.startswith("std.ffi.Ptr<"):
        return "std.ffi.Ptr.null()"
    if blood_type.startswith("std.ffi.MutPtr<"):
        return "std.ffi.MutPtr.null()"
    if blood_type.startswith("["):
        inner, count_part = blood_type[1:-1].split(";")
        return f"[{default_value_for_type(inner.strip())}; {count_part.strip()}]"
    if blood_type in ("f32", "f64"):
        return "0.0"
    return "0"


def apply_packing_to_field(bt: str, size: int, align: int, packing: int) -> tuple[str, int, int]:
    if packing == 2 and align > 2 and size == 4 and not bt.startswith("["):
        return "[u16; 2]", 4, 2
    if packing == 1 and align > 1 and not bt.startswith("["):
        return f"[u8; {size}]", size, 1
    return bt, size, align


def resolve_field_type(
    type_node: dict[str, Any],
    attrs: set[str],
    types: dict[str, Any],
    current_ns: str,
) -> tuple[str, int, int]:
    kind = type_node["Kind"]
    if kind == "Native":
        if type_node["Name"] == "Guid":
            return "windows_core.Guid", 16, 4
        bt = NATIVE_SCALARS[type_node["Name"]]
        size, align = SCALAR_LAYOUT[bt]
        return bt, size, align
    if kind == "PointerTo":
        # Blood forbids passing `@repr(C)` structs containing `std.ffi.MutPtr` (priv field)
        # by `mut` reference into `extern service`; represent struct pointer fields as x64 `u64`.
        return "u64", 8, 8
    if kind == "Array":
        shape = type_node.get("Shape")
        count = int(shape["Size"]) if shape and shape.get("Size") is not None else 1
        child_bt, child_sz, child_al = resolve_field_type(type_node["Child"], set(), types, current_ns)
        return f"[{child_bt}; {count}]", child_sz * count, child_al
    if kind == "ApiRef":
        ref_name = type_node["Name"]
        ht = resolve_handle_type(ref_name, types)
        if ht is not None:
            return ht, 8, 8
        if is_function_pointer(ref_name, types):
            return "u64", 8, 8
        if ref_name in SCALAR_TYPEDEF_OVERRIDES:
            bt = SCALAR_TYPEDEF_OVERRIDES[ref_name]
            size, align = SCALAR_LAYOUT[bt]
            return bt, size, align
        enum_bt = resolve_enum_base(ref_name, types)
        if enum_bt is not None:
            size, align = SCALAR_LAYOUT[enum_bt]
            return enum_bt, size, align
        if ref_name in STRUCT_NAMESPACES:
            bt = blood_struct_name(ref_name)
            if STRUCT_NAMESPACES[ref_name] != current_ns:
                bt = f"{STRUCT_NAMESPACES[ref_name]}.{bt}"
            nested_spec = build_struct_spec(ref_name, types, STRUCT_NAMESPACES[ref_name])
            return bt, nested_spec.size, nested_spec.align
        ref_def = types.get(ref_name)
        if ref_def and ref_def["Kind"] == "NativeTypedef":
            return resolve_field_type(ref_def["Def"], attrs, types, current_ns)
        if ref_def and ref_def["Kind"] == "Com":
            return "u64", 8, 8
        if ref_name in ("PWSTR", "PSTR"):
            return "u64", 8, 8
        if ref_name == "CHAR":
            return "u8", 1, 1
    raise ValueError(f"Unsupported struct field type: {type_node}")


def build_struct_spec(c_name: str, types: dict[str, Any], current_ns: str) -> StructSpec:
    raw = types[c_name]
    packing = STRUCT_PACKING_OVERRIDES.get(c_name, int(raw.get("PackingSize") or 0))
    fields: list[FieldSpec] = []
    for raw_field in raw["Fields"]:
        key = (c_name, raw_field["Name"])
        if key in STRUCT_UNION_EXPANSIONS:
            for blood_name, blood_type, default_expr, c_expr in STRUCT_UNION_EXPANSIONS[key]:
                if blood_type in SCALAR_LAYOUT:
                    size, align = SCALAR_LAYOUT[blood_type]
                elif blood_type in HANDLE_TYPES.values():
                    size, align = 8, 8
                elif blood_type.startswith("[") and blood_type.endswith("]") and ";" in blood_type:
                    elem_t, count_s = blood_type[1:-1].split(";", 1)
                    elem_t = elem_t.strip()
                    if elem_t not in SCALAR_LAYOUT:
                        raise ValueError(f"Unknown union expansion array element type {blood_type}")
                    elem_size, elem_align = SCALAR_LAYOUT[elem_t]
                    size, align = elem_size * int(count_s.strip()), elem_align
                else:
                    match_c = next((cn for cn, bn in STRUCT_NAMES.items() if bn == blood_type or f"{STRUCT_NAMESPACES[cn]}.{bn}" == blood_type), None)
                    if match_c is None:
                        raise ValueError(f"Unknown union expansion type {blood_type}")
                    nested = build_struct_spec(match_c, types, current_ns)
                    size, align = nested.size, nested.align
                fields.append(FieldSpec(blood_name, c_expr, blood_type, default_expr, size, align))
            continue
        attrs = {a for a in (raw_field.get("Attrs") or []) if isinstance(a, str)}
        bt, size, align = resolve_field_type(raw_field["Type"], attrs, types, current_ns)
        bt, size, align = apply_packing_to_field(bt, size, align, packing)
        fields.append(
            FieldSpec(
                blood_name=to_snake_case(raw_field["Name"]),
                c_name=raw_field["Name"],
                blood_type=bt,
                default_expr=default_value_for_type(bt),
                size=size,
                align=align,
            )
        )
    size, align = compute_struct_layout(fields, packing)
    return StructSpec(
        c_name=c_name,
        blood_name=blood_struct_name(c_name),
        namespace=current_ns,
        fields=fields,
        size=size,
        align=align,
        packing=packing,
    )


def format_const_value(raw_val: Any, blood_type: str) -> tuple[str, str]:
    num = int(raw_val)
    if blood_type == "u64" and num < 0:
        u64_val = num & 0xFFFFFFFFFFFFFFFF
        return f"0x{u64_val:X}", f"(uint64_t)(int64_t)({num})"
    if blood_type == "u32" and num < 0:
        u32_val = num & 0xFFFFFFFF
        return f"0x{u32_val:X}", f"(uint32_t)({num})"
    if blood_type == "u16":
        return f"0x{num:X}", f"(uint16_t)({num})"
    if num >= 16:
        return f"0x{num:X}", f"{num}U" if blood_type.startswith("u") else f"{num}"
    return str(num), f"{num}U" if blood_type.startswith("u") else f"{num}"


def auto_struct_name(c_name: str) -> str:
    """Convert a C Win32 struct identifier (e.g. `DXGI_SWAP_CHAIN_DESC1`) to Blood PascalCase."""
    parts = [p for p in re.split(r"_+", c_name.strip("_")) if p]
    out: list[str] = []
    for p in parts:
        if p.isupper() or p.isdigit():
            out.append(p.capitalize())
        else:
            out.append(p[0].upper() + p[1:])
    return "".join(out) or c_name


def resolve_transitive_deps(
    module_cfg: dict[str, Any],
    api_index: dict[str, Any],
    global_types: dict[str, Any],
) -> None:
    """Automatically expand referenced structs and COM base types when `auto_deps` is true."""
    if not module_cfg.get("auto_deps"):
        return
    known_structs = list(module_cfg.get("structs", []))
    seen_structs = set(known_structs)
    ns = module_cfg["namespace"]

    def _visit_type(node: dict[str, Any] | None) -> None:
        if not node:
            return
        kind = node.get("Kind")
        if kind in ("PointerTo", "LPArray", "Array"):
            _visit_type(node.get("Child"))
            return
        if kind == "ApiRef":
            ref_name = node.get("Name", "")
            if ref_name in HANDLE_TYPES or is_function_pointer(ref_name, global_types) or resolve_enum_base(ref_name, global_types) is not None:
                return
            if ref_name in ("PWSTR", "PSTR", "CHAR", "BOOL", "HRESULT", "NTSTATUS", "IUnknown"):
                return
            ref_def = global_types.get(ref_name)
            if not ref_def:
                return
            if ref_def.get("Kind") == "Struct" and ref_name not in seen_structs:
                if ref_name not in STRUCT_NAMES:
                    STRUCT_NAMES[ref_name] = STRUCT_NAME_OVERRIDES.get(ref_name) or auto_struct_name(ref_name)
                    STRUCT_NAMESPACES[ref_name] = ns
                seen_structs.add(ref_name)
                if STRUCT_NAMESPACES.get(ref_name) == ns and ref_name in api_index["types"]:
                    known_structs.append(ref_name)
                for fld in ref_def.get("Fields", []):
                    if (ref_name, fld["Name"]) not in STRUCT_UNION_EXPANSIONS:
                        _visit_type(fld.get("Type"))

    for s_name in list(known_structs):
        raw = global_types.get(s_name)
        if raw:
            for fld in raw.get("Fields", []):
                if (s_name, fld["Name"]) not in STRUCT_UNION_EXPANSIONS:
                    _visit_type(fld.get("Type"))
    for fn_name in module_cfg.get("functions", []):
        fn_def = api_index["functions"].get(fn_name)
        if fn_def:
            for p in fn_def.get("Params", []):
                _visit_type(p.get("Type"))
    for iface_name in module_cfg.get("com_interfaces", {}):
        raw = api_index["types"].get(iface_name) or global_types.get(iface_name)
        if raw:
            count_com_base_slots(raw, global_types)
    module_cfg["structs"] = known_structs


def collect_constants(
    module_cfg: dict[str, Any],
    api_index: dict[str, Any],
    global_types: dict[str, Any],
) -> list[ConstSpec]:
    out: list[ConstSpec] = []
    constants = api_index["constants"]
    for c_name in module_cfg.get("constants", []):
        entry = constants[c_name]
        c_type = entry.get("Type", {})
        if c_type.get("Kind") == "Native" and c_type.get("Name") == "Guid":
            g = entry["Value"]
            out.append(ConstSpec(c_name, "windows_core.Guid", format_blood_guid(g), format_c_guid(g), f"Win32 GUID constant `{c_name}`."))
            continue
        if c_type.get("Kind") == "Native" and c_type.get("Name") == "String":
            raw_s = str(entry["Value"])
            escaped = raw_s.replace("\\", "\\\\").replace('"', '\\"')
            out.append(ConstSpec(c_name, "str", f'"{escaped}"', f'L"{escaped}"', f"Win32 string constant `{c_name}`."))
            continue
        bt = CONSTANT_TYPE_OVERRIDES.get(c_name) or NATIVE_SCALARS.get(entry.get("ValueType", "UInt32"), "u32")
        if bt == "windows_core.DpiAwarenessContext":
            num = int(entry["Value"])
            u64_val = num & 0xFFFFFFFFFFFFFFFF
            out.append(
                ConstSpec(
                    c_name,
                    bt,
                    f"windows_core.DpiAwarenessContext {{ raw: 0x{u64_val:X} }}",
                    f"(uint64_t)(int64_t)({num})",
                    f"Win32 constant `{c_name}`.",
                )
            )
            continue
        bval, cval = format_const_value(entry["Value"], bt)
        out.append(ConstSpec(c_name, bt, bval, cval, f"Win32 constant `{c_name}`."))
    for enum_name, names in module_cfg.get("enum_values", {}).items():
        enum_def = api_index["types"].get(enum_name) or global_types[enum_name]
        bt = resolve_enum_base(enum_name, global_types) or NATIVE_SCALARS[enum_def["IntegerBase"]]
        by_name = {v["Name"]: v["Value"] for v in enum_def["Values"]}
        for name in names:
            if name not in by_name:
                raise KeyError(f"Enum value {name} not found in {enum_name}")
            bval, cval = format_const_value(by_name[name], bt)
            bname = CONST_BLOOD_NAME_OVERRIDES.get(name, name)
            out.append(ConstSpec(name, bt, bval, cval, f"Win32 `{enum_name}` value `{name}`.", bname))
    for sc in module_cfg.get("sdk_constants", []):
        c_name = sc["name"]
        bt = sc["type"]
        val_raw = int(sc["value"], 0) if isinstance(sc["value"], str) else int(sc["value"])
        bval, cval = format_const_value(val_raw, bt)
        doc = sc.get("doc", f"Win32 SDK constant `{c_name}`.")
        out.append(ConstSpec(c_name, bt, bval, cval, doc))
    return out


def format_scalar_ptr_param(name: str, scalar: str, is_optional: bool, is_const: bool, is_out: bool) -> ParamSpec:
    if is_optional:
        ptr_kind = "Ptr" if is_const else "MutPtr"
        decl = f"{name}: Option<std.ffi.{ptr_kind}<{scalar}>>"
        return ParamSpec(name, decl, decl, name)
    if is_out:
        decl = f"mut {name}: {scalar}"
        return ParamSpec(name, decl, decl, f"mut {name}")
    decl = f"{name}: std.ffi.Ptr<{scalar}>"
    return ParamSpec(name, decl, decl, name)


def resolve_apiref_param(
    name: str,
    ref_name: str,
    is_optional: bool,
    is_const: bool,
    types: dict[str, Any],
) -> ParamSpec | None:
    if ref_name == "PWSTR":
        if is_const:
            fn_decl = f"{name}: Option<[u16]>" if is_optional else f"{name}: [u16]"
            raw_decl = f"@ptr {fn_decl}"
            return ParamSpec(name, raw_decl, fn_decl, name)
        fn_decl = f"mut {name}: [u16]"
        raw_decl = f"@ptr {fn_decl}"
        return ParamSpec(name, raw_decl, fn_decl, f"mut {name}")
    if ref_name == "PSTR":
        decl = f"{name}: Option<std.ffi.CStr>" if is_optional else f"{name}: std.ffi.CStr"
        return ParamSpec(name, decl, decl, name)
    if ref_name == "BSTR":
        decl = f"{name}: u64"
        return ParamSpec(name, decl, decl, name)
    if ref_name in ("D2D_POINT_2F", "D2D_SIZE_U", "D3D12_CPU_DESCRIPTOR_HANDLE", "POINT"):
        decl = f"{name}: u64"
        return ParamSpec(name, decl, decl, name)
    if ref_name in ("BCRYPT_HANDLE", "HRAWINPUT", "PSID", "PSECURITY_DESCRIPTOR", "LPPROC_THREAD_ATTRIBUTE_LIST"):
        decl = f"{name}: u64"
        return ParamSpec(name, decl, decl, name)
    ht = resolve_handle_type(ref_name, types)
    if ht is not None:
        decl = f"{name}: {ht}"
        return ParamSpec(name, decl, decl, name)
    if is_function_pointer(ref_name, types):
        decl = f"{name}: u64"
        return ParamSpec(name, decl, decl, name)
    enum_bt = resolve_enum_base(ref_name, types)
    if enum_bt is not None:
        decl = f"{name}: {enum_bt}"
        return ParamSpec(name, decl, decl, name)
    if ref_name == "LARGE_INTEGER":
        decl = f"{name}: i64"
        return ParamSpec(name, decl, decl, name)
    if ref_name == "IUnknown":
        decl = f"{name}: windows_core.IUnknown"
        return ParamSpec(name, decl, decl, name)
    ref_def = types.get(ref_name)
    if ref_def and ref_def["Kind"] == "Com":
        decl = f"{name}: u64"
        return ParamSpec(name, decl, decl, name)
    if ref_def and ref_def["Kind"] == "NativeTypedef":
        base = ref_def["Def"]
        if base["Kind"] == "Native":
            decl = f"{name}: {NATIVE_SCALARS[base['Name']]}"
            return ParamSpec(name, decl, decl, name)
        if base["Kind"] == "PointerTo":
            decl = f"{name}: u64"
            return ParamSpec(name, decl, decl, name)
    return None


def resolve_pointer_param(
    name: str,
    child: dict[str, Any],
    is_optional: bool,
    is_const: bool,
    is_out: bool,
    is_in: bool,
    types: dict[str, Any],
    current_ns: str | None,
    attrs: set[str] | None = None,
) -> ParamSpec | None:
    attrs = attrs or set()
    if child["Kind"] == "PointerTo":
        if "ComOutPtr" in attrs or is_out:
            decl = f"mut {name}: u64"
            return ParamSpec(name, decl, decl, f"mut {name}")
        ptr_kind = "Ptr" if is_const else "MutPtr"
        decl = f"{name}: Option<std.ffi.{ptr_kind}<u8>>"
        return ParamSpec(name, decl, decl, name)
    if child["Kind"] == "Native":
        if child["Name"] == "Guid":
            decl = f"{name}: windows_core.Guid"
            return ParamSpec(name, decl, decl, name)
        if child["Name"] == "Void":
            ptr_kind = "Ptr" if (is_const or (not is_out and is_in)) else "MutPtr"
            decl = f"{name}: Option<std.ffi.{ptr_kind}<u8>>"
            return ParamSpec(name, decl, decl, name)
        if child["Name"] == "Byte":
            if is_const:
                fn_decl = f"{name}: Option<[u8]>" if is_optional else f"{name}: [u8]"
                return ParamSpec(name, f"@ptr {fn_decl}", fn_decl, name)
            fn_decl = f"mut {name}: [u8]"
            return ParamSpec(name, f"@ptr {fn_decl}", fn_decl, f"mut {name}")
        if child["Name"] in ("UInt16", "UInt32", "Int32", "UInt64", "Int64", "UIntPtr", "IntPtr", "Single"):
            return format_scalar_ptr_param(name, NATIVE_SCALARS[child["Name"]], is_optional, is_const, is_out)
    if child["Kind"] == "ApiRef":
        ref_name = child["Name"]
        if "ComOutPtr" in attrs or (is_out and child.get("TargetKind") == "Com"):
            decl = f"mut {name}: u64"
            return ParamSpec(name, decl, decl, f"mut {name}")
        if ref_name == "PWSTR":
            decl = f"{name}: Option<std.ffi.Ptr<u64>>"
            return ParamSpec(name, decl, decl, name)
        if ref_name in ("PSID", "PSECURITY_DESCRIPTOR"):
            if is_optional:
                decl = f"{name}: Option<std.ffi.MutPtr<u64>>"
                return ParamSpec(name, decl, decl, name)
            decl = f"mut {name}: u64"
            return ParamSpec(name, decl, decl, f"mut {name}")
        if ref_name == "BOOL":
            return format_scalar_ptr_param(name, "i32", is_optional, is_const, is_out)
        if ref_name == "OVERLAPPED":
            decl = f"{name}: Option<std.ffi.MutPtr<u8>>"
            return ParamSpec(name, decl, decl, name)
        if ref_name == "ITEMIDLIST":
            decl = f"{name}: Option<std.ffi.Ptr<u8>>"
            return ParamSpec(name, decl, decl, name)
        if ref_name == "TP_WORK":
            decl = f"{name}: windows_core.PtpWork"
            return ParamSpec(name, decl, decl, name)
        scalar = SCALAR_TYPEDEF_OVERRIDES.get(ref_name) or resolve_enum_base(ref_name, types)
        if scalar is not None:
            return format_scalar_ptr_param(name, scalar, is_optional, is_const, is_out)
        child_def = types.get(ref_name)
        if ref_name in STRUCT_NAMESPACES:
            sname = blood_struct_name(ref_name)
            if current_ns is None or STRUCT_NAMESPACES[ref_name] != current_ns:
                sname = f"{STRUCT_NAMESPACES[ref_name]}.{sname}"
            if is_optional:
                ptr_kind = "Ptr" if is_const else "MutPtr"
                decl = f"{name}: Option<std.ffi.{ptr_kind}<{sname}>>"
                return ParamSpec(name, decl, decl, name)
            if is_const:
                struct_spec = build_struct_spec(ref_name, types, STRUCT_NAMESPACES[ref_name])
                if struct_spec.size in (1, 2, 4, 8):
                    decl = f"mut {name}: {sname}"
                    return ParamSpec(name, decl, decl, f"mut {name}")
                decl = f"{name}: {sname}"
                return ParamSpec(name, decl, decl, name)
            decl = f"mut {name}: {sname}"
            return ParamSpec(name, decl, decl, f"mut {name}")
        if child_def and child_def["Kind"] in ("Struct", "Union"):
            ptr_kind = "Ptr" if is_const else "MutPtr"
            decl = f"{name}: Option<std.ffi.{ptr_kind}<u8>>"
            return ParamSpec(name, decl, decl, name)
        if ref_name in ("BCRYPT_ALG_HANDLE", "BCRYPT_HASH_HANDLE", "BCRYPT_KEY_HANDLE"):
            ht = HANDLE_TYPES[ref_name]
            decl = f"mut {name}: {ht}"
            return ParamSpec(name, decl, decl, f"mut {name}")
        ht = resolve_handle_type(ref_name, types)
        if ht is not None:
            if is_out:
                decl = f"mut {name}: {ht}"
                return ParamSpec(name, decl, decl, f"mut {name}")
            decl = f"{name}: std.ffi.Ptr<{ht}>"
            return ParamSpec(name, decl, decl, name)
    return None


def resolve_param(
    param: dict[str, Any],
    types: dict[str, Any],
    current_ns: str | None,
    fn_name: str = "",
) -> ParamSpec:
    name = to_snake_case(param["Name"])
    attrs = {a for a in (param.get("Attrs") or []) if isinstance(a, str)}
    is_optional = "Optional" in attrs
    is_const = "Const" in attrs
    is_out = "Out" in attrs
    is_in = "In" in attrs
    t = param["Type"]
    kind = t["Kind"]

    if (fn_name, param["Name"]) in BYTE_SLICE_PARAMS:
        is_ro = BYTE_SLICE_PARAMS[(fn_name, param["Name"])]
        if is_ro:
            fn_decl = f"{name}: [u8]"
            return ParamSpec(name, f"@ptr {fn_decl}", fn_decl, name)
        fn_decl = f"mut {name}: [u8]"
        return ParamSpec(name, f"@ptr {fn_decl}", fn_decl, f"mut {name}")
    if (fn_name, param["Name"]) in OPTIONAL_GUID_PTR_PARAMS:
        decl = f"{name}: Option<std.ffi.Ptr<windows_core.Guid>>"
        return ParamSpec(name, decl, decl, name)
    if (fn_name, param["Name"]) in OPAQUE_OPT_PTR_PARAMS:
        decl = f"{name}: Option<std.ffi.Ptr<u8>>"
        return ParamSpec(name, decl, decl, name)
    if (fn_name, param["Name"]) == ("ConvertSidToStringSidW", "StringSid"):
        decl = f"mut {name}: u64"
        return ParamSpec(name, decl, decl, f"mut {name}")
    if (fn_name, param["Name"]) == ("FreeEnvironmentStringsW", "penv"):
        decl = f"{name}: Option<std.ffi.Ptr<u16>>"
        return ParamSpec(name, decl, decl, name)
    if (fn_name, param["Name"]) in OPTIONAL_CONST_STRUCT_PTR_PARAMS:
        sname = STRUCT_NAMES[t["Child"]["Name"]]
        if current_ns is None or STRUCT_NAMESPACES[t["Child"]["Name"]] != current_ns:
            sname = f"{STRUCT_NAMESPACES[t['Child']['Name']]}.{sname}"
        decl = f"{name}: Option<std.ffi.Ptr<{sname}>>"
        return ParamSpec(name, decl, decl, name)
    if (fn_name, param["Name"]) in FLOAT_SLICE_PARAMS:
        fn_decl = f"{name}: [f32]"
        return ParamSpec(name, f"@ptr {fn_decl}", fn_decl, name)
    if (fn_name, param["Name"]) in OPTIONAL_RAW_OUT_BUF_PARAMS:
        if kind == "LPArray" and t["Child"]["Kind"] == "Native" and t["Child"]["Name"] == "Char":
            decl = f"{name}: Option<std.ffi.MutPtr<u16>>"
            return ParamSpec(name, decl, decl, name)
        if kind == "PointerTo" and t["Child"]["Kind"] == "Native" and t["Child"]["Name"] == "Byte":
            decl = f"{name}: Option<std.ffi.MutPtr<u8>>"
            return ParamSpec(name, decl, decl, name)
        if kind == "LPArray":
            decl = f"{name}: Option<std.ffi.MutPtr<u8>>"
            return ParamSpec(name, decl, decl, name)
    if (fn_name, param["Name"]) in CONST_INPUT_PARAMS:
        is_const = True
    if (fn_name, param["Name"]) in NON_OPTIONAL_CONST_PARAMS:
        is_optional = False
        is_const = True
    if (fn_name, param["Name"]) in REQUIRED_OUT_PARAMS:
        is_optional = False
        is_out = True
    if kind == "PointerTo" and "Reserved" in attrs:
        is_optional = True

    if kind == "ApiRef":
        resolved = resolve_apiref_param(name, t["Name"], is_optional, is_const, types)
        if resolved is not None:
            return resolved
    elif kind == "LPArray" and t["Child"]["Kind"] == "Native" and t["Child"]["Name"] == "Char":
        if is_const:
            fn_decl = f"{name}: Option<[u16]>" if is_optional else f"{name}: [u16]"
            return ParamSpec(name, f"@ptr {fn_decl}", fn_decl, name)
        fn_decl = f"mut {name}: [u16]"
        return ParamSpec(name, f"@ptr {fn_decl}", fn_decl, f"mut {name}")
    elif kind == "LPArray" and t["Child"]["Kind"] == "Native" and t["Child"]["Name"] == "Byte":
        if is_const or is_in:
            fn_decl = f"{name}: [u8]"
            return ParamSpec(name, f"@ptr {fn_decl}", fn_decl, name)
        fn_decl = f"mut {name}: [u8]"
        return ParamSpec(name, f"@ptr {fn_decl}", fn_decl, f"mut {name}")
    elif kind == "LPArray" and t["Child"]["Kind"] == "Native" and t["Child"]["Name"] == "Void":
        decl = f"{name}: std.ffi.Ptr<u8>"
        return ParamSpec(name, decl, decl, name)
    elif kind == "LPArray" and t["Child"]["Kind"] == "Native" and t["Child"]["Name"] in ("UInt32", "Int32", "Single"):
        bt = NATIVE_SCALARS[t["Child"]["Name"]]
        fn_decl = f"{name}: Option<[{bt}]>" if is_optional else f"{name}: [{bt}]"
        return ParamSpec(name, f"@ptr {fn_decl}", fn_decl, name)
    elif kind == "LPArray" and t["Child"]["Kind"] == "ApiRef" and t["Child"].get("TargetKind") == "Com":
        fn_decl = f"{name}: Option<[u64]>" if is_optional else f"{name}: [u64]"
        return ParamSpec(name, f"@ptr {fn_decl}", fn_decl, name)
    elif kind == "LPArray" and t["Child"]["Kind"] == "ApiRef" and resolve_enum_base(t["Child"]["Name"], types) is not None:
        bt = resolve_enum_base(t["Child"]["Name"], types)
        fn_decl = f"{name}: Option<[{bt}]>" if is_optional else f"{name}: [{bt}]"
        return ParamSpec(name, f"@ptr {fn_decl}", fn_decl, name)
    elif kind == "LPArray" and t["Child"]["Kind"] == "ApiRef" and t["Child"]["Name"] in STRUCT_NAMESPACES:
        sname = blood_struct_name(t["Child"]["Name"])
        if current_ns is None or STRUCT_NAMESPACES[t["Child"]["Name"]] != current_ns:
            sname = f"{STRUCT_NAMESPACES[t['Child']['Name']]}.{sname}"
        fn_decl = f"{name}: Option<[{sname}]>" if is_optional else f"{name}: [{sname}]"
        return ParamSpec(name, f"@ptr {fn_decl}", fn_decl, name)
    elif (
        kind == "LPArray"
        and t["Child"]["Kind"] == "ApiRef"
        and (types.get(t["Child"]["Name"]) or {}).get("Kind") in ("Struct", "Union")
    ):
        ptr_kind = "Ptr" if is_const else "MutPtr"
        decl = f"{name}: Option<std.ffi.{ptr_kind}<u8>>"
        return ParamSpec(name, decl, decl, name)
    elif kind == "LPArray" and t["Child"]["Kind"] == "ApiRef" and t["Child"]["Name"] in ("PWSTR", "PSTR"):
        fn_decl = f"{name}: Option<[u64]>" if is_optional else f"{name}: [u64]"
        return ParamSpec(name, f"@ptr {fn_decl}", fn_decl, name)
    elif kind == "LPArray" and t["Child"]["Kind"] == "ApiRef" and resolve_handle_type(t["Child"]["Name"], types) is not None:
        ht = resolve_handle_type(t["Child"]["Name"], types)
        if is_out and is_optional:
            decl = f"{name}: Option<std.ffi.MutPtr<{ht}>>"
            return ParamSpec(name, decl, decl, name)
        if is_out:
            fn_decl = f"mut {name}: [{ht}]"
            return ParamSpec(name, f"@ptr {fn_decl}", fn_decl, f"mut {name}")
        fn_decl = f"{name}: Option<[{ht}]>" if is_optional else f"{name}: [{ht}]"
        return ParamSpec(name, f"@ptr {fn_decl}", fn_decl, name)
    elif kind == "LPArray" and t["Child"]["Kind"] == "PointerTo":
        fn_decl = f"{name}: Option<[u64]>" if is_optional else f"{name}: [u64]"
        return ParamSpec(name, f"@ptr {fn_decl}", fn_decl, name)
    elif kind == "PointerTo":
        resolved = resolve_pointer_param(name, t["Child"], is_optional, is_const, is_out, is_in, types, current_ns, attrs)
        if resolved is not None:
            return resolved
    elif kind == "Native":
        decl = f"{name}: {NATIVE_SCALARS[t['Name']]}"
        return ParamSpec(name, decl, decl, name)

    raise ValueError(f"Unsupported param {param['Name']}: {param}")


def resolve_return_type(ret: dict[str, Any], types: dict[str, Any]) -> str | None:
    kind = ret["Kind"]
    if kind == "Native":
        if ret["Name"] == "Void":
            return None
        return NATIVE_SCALARS[ret["Name"]]
    if kind == "PointerTo":
        child = ret["Child"]
        if child["Kind"] == "Native" and child["Name"] == "Void":
            return "Option<std.ffi.MutPtr<u8>>"
        if child["Kind"] == "Native" and child["Name"] == "Byte":
            return "Option<std.ffi.Ptr<u8>>"
        if child["Kind"] == "ApiRef" and child["Name"] == "TP_WORK":
            return "windows_core.PtpWork"
        return "u64"
    if kind == "ApiRef":
        ref_name = ret["Name"]
        if ref_name == "HRESULT":
            return "i32"
        if ref_name == "PWSTR":
            return "Option<std.ffi.Ptr<u16>>"
        if ref_name == "BSTR":
            return "u64"
        ht = resolve_handle_type(ref_name, types)
        if ht is not None:
            return ht
        if ref_name == "FARPROC" or is_function_pointer(ref_name, types):
            return "u64"
        if ref_name in SCALAR_TYPEDEF_OVERRIDES:
            return SCALAR_TYPEDEF_OVERRIDES[ref_name]
        enum_bt = resolve_enum_base(ref_name, types)
        if enum_bt is not None:
            return enum_bt
        ref_def = types.get(ref_name)
        if ref_def and ref_def["Kind"] == "NativeTypedef":
            base = ref_def["Def"]
            if base["Kind"] == "Native":
                return NATIVE_SCALARS[base["Name"]]
            if base["Kind"] == "PointerTo":
                return "u64"
        if ref_def and ref_def["Kind"] == "Com":
            return "u64"
    raise ValueError(f"Unsupported return type: {ret}")


def render_struct_block(spec: StructSpec) -> list[str]:
    out: list[str] = []
    if spec.packing > 0:
        out.append(f"/// `#pragma pack({spec.packing})`: sizeof = {spec.size}, align = {spec.align}.")
    if spec.size <= MAX_COPY_STRUCT_BYTES:
        out.append("@derive(Copy)")
    out.append("@repr(C)")
    out.append(f"pub struct {spec.blood_name} {{")
    for f in spec.fields:
        out.append(f"    pub {f.blood_name}: {f.blood_type} = {f.default_expr}")
    out.append("}")
    out.append("")
    return out


def count_com_base_slots(iface_def: dict[str, Any], global_types: dict[str, Any]) -> int:
    base = iface_def.get("Interface")
    if not base:
        return 0
    base_name = base["Name"]
    base_def = global_types.get(base_name)
    if base_def is None:
        api_name = base.get("Api")
        if api_name:
            doc = json.loads((WIN32JSON_API_DIR / f"{api_name}.json").read_text(encoding="utf-8"))
            for t in doc.get("Types", []):
                if t["Name"] == base_name and t.get("Kind") == "Com":
                    base_def = t
                    global_types[base_name] = t
                    break
    if base_def is None:
        raise KeyError(f"Base COM interface not found: {base_name}")
    return count_com_base_slots(base_def, global_types) + len(base_def.get("Methods", []))


def build_com_interface_spec(
    iface_name: str,
    wanted_methods: list[str],
    api_index: dict[str, Any],
    global_types: dict[str, Any],
    ns: str,
) -> ComInterfaceSpec:
    raw = api_index["types"].get(iface_name) or global_types[iface_name]
    base_slots = count_com_base_slots(raw, global_types)
    methods_by_name = {m["Name"]: (base_slots + i, m) for i, m in enumerate(raw.get("Methods", []))}
    com_name_map = {
        "IUnknown": "IUnknown",
        "ID2D1Factory": "Id2d1Factory",
        "ID2D1RenderTarget": "Id2d1RenderTarget",
        "ID2D1HwndRenderTarget": "Id2d1HwndRenderTarget",
        "ID2D1SolidColorBrush": "Id2d1SolidColorBrush",
        "ID2D1PathGeometry": "Id2d1PathGeometry",
        "ID2D1SimplifiedGeometrySink": "Id2d1SimplifiedGeometrySink",
        "ID2D1GeometrySink": "Id2d1GeometrySink",
        "ID2D1Bitmap": "Id2d1Bitmap",
        "ID2D1GradientStopCollection": "Id2d1GradientStopCollection",
        "ID2D1LinearGradientBrush": "Id2d1LinearGradientBrush",
        "ID2D1RadialGradientBrush": "Id2d1RadialGradientBrush",
        "ID2D1Layer": "Id2d1Layer",
        "IDWriteFactory": "IdWriteFactory",
        "IDWriteTextFormat": "IdWriteTextFormat",
        "IDWriteTextLayout": "IdWriteTextLayout",
        "IWICImagingFactory": "IwicImagingFactory",
        "IWICBitmapDecoder": "IwicBitmapDecoder",
        "IWICBitmapSource": "IwicBitmapSource",
        "IWICFormatConverter": "IwicFormatConverter",
        "IDXGIObject": "IdxgiObject",
        "IDXGIFactory": "IdxgiFactory",
        "IDXGIAdapter": "IdxgiAdapter",
        "IDXGISwapChain": "IdxgiSwapChain",
        "ID3DBlob": "Id3dBlob",
        "ID3D11Device": "Id3d11Device",
        "ID3D11DeviceContext": "Id3d11DeviceContext",
        "ID3D11Buffer": "Id3d11Buffer",
        "ID3D11Texture2D": "Id3d11Texture2d",
        "ID3D11RenderTargetView": "Id3d11RenderTargetView",
        "ID3D11DepthStencilView": "Id3d11DepthStencilView",
        "ID3D11ShaderResourceView": "Id3d11ShaderResourceView",
        "ID3D11InputLayout": "Id3d11InputLayout",
        "ID3D11VertexShader": "Id3d11VertexShader",
        "ID3D11PixelShader": "Id3d11PixelShader",
        "ID3D11SamplerState": "Id3d11SamplerState",
        "ID3D12Device": "Id3d12Device",
        "ID3D12CommandQueue": "Id3d12CommandQueue",
        "ID3D12CommandAllocator": "Id3d12CommandAllocator",
        "ID3D12GraphicsCommandList": "Id3d12GraphicsCommandList",
        "ID3D12CommandList": "Id3d12CommandList",
        "ID3D12DescriptorHeap": "Id3d12DescriptorHeap",
        "ID3D12Resource": "Id3d12Resource",
        "ID3D12Fence": "Id3d12Fence",
        "IDXGIFactory2": "IdxgiFactory2",
        "IDXGIFactory4": "IdxgiFactory4",
        "IDXGISwapChain1": "IdxgiSwapChain1",
        "IDXGISwapChain3": "IdxgiSwapChain3",
        "IDCompositionDevice": "IdCompositionDevice",
        "IDCompositionTarget": "IdCompositionTarget",
        "IDCompositionVisual": "IdCompositionVisual",
        "IModalWindow": "IModalWindow",
        "IFileDialog": "IFileDialog",
        "IFileOpenDialog": "IFileOpenDialog",
        "IFileSaveDialog": "IFileSaveDialog",
        "IShellItem": "IShellItem",
        "IFileDialogEvents": "IFileDialogEvents",
        "IMMDeviceEnumerator": "ImmDeviceEnumerator",
        "IMMDevice": "ImmDevice",
        "IAudioClient": "IAudioClient",
        "IAudioRenderClient": "IAudioRenderClient",
        "IAudioCaptureClient": "IAudioCaptureClient",
    }
    blood_name = com_name_map.get(iface_name, iface_name)
    iid_const = f"IID_{to_snake_case(iface_name).upper()}"
    com_methods: list[ComMethodSpec] = []
    for m_name in wanted_methods:
        if m_name not in methods_by_name:
            raise KeyError(f"COM method {m_name} not found on {iface_name}")
        slot, m_def = methods_by_name[m_name]
        vtbl_const = f"VTBL_{to_snake_case(iface_name).upper()}_{to_snake_case(m_name).upper()}"
        method_snake = to_snake_case(m_name)
        raw_ret = m_def["ReturnType"]
        params: list[ParamSpec] = []
        # MSVC x64 COM ABI: ALL struct-by-value returns take a hidden output pointer in RDX (immediately after `this` in RCX) and return that pointer in RAX.
        if raw_ret["Kind"] == "ApiRef" and raw_ret["Name"] in STRUCT_NAMESPACES:
            rname = raw_ret["Name"]
            ret_sname = f"{STRUCT_NAMESPACES[rname]}.{blood_struct_name(rname)}"
            params.append(ParamSpec("ret_val", f"mut ret_val: {ret_sname}", f"mut ret_val: {ret_sname}", "mut ret_val"))
            ret = "u64"
        else:
            ret = resolve_return_type(raw_ret, global_types)
        params.extend(resolve_param(p, global_types, None, f"{iface_name}.{m_name}") for p in m_def["Params"])
        com_methods.append(
            ComMethodSpec(iface_name, blood_name, m_name, method_snake, vtbl_const, slot, params, ret)
        )
    return ComInterfaceSpec(
        c_name=iface_name,
        blood_name=blood_name,
        namespace=ns,
        guid_str=raw["Guid"],
        iid_const=iid_const,
        methods=com_methods,
    )


def render_dlls_blood(
    functions: list[FunctionSpec],
    com_ifaces: list[ComInterfaceSpec],
    commit: str,
    version: str,
    arch: str,
    namespace: str = "windows_sys",
    include_rtl_get_version: bool = True,
) -> str:
    lines = [
        "// DO NOT EDIT: generated by packages/tools/bindgen/gen_win32.py",
        f"// Source: marlersoft/win32json@{commit} (win32metadata {version}, {arch})",
        f"namespace {namespace}",
        "",
    ]
    by_service: dict[str, list[FunctionSpec]] = {}
    for fn in functions:
        by_service.setdefault(fn.service_name, []).append(fn)

    for service_name in sorted(by_service):
        lines.append(f"pub shareable extern service {service_name} {{")
        for fn in by_service[service_name]:
            ret_part = f" -> {fn.ret_type}" if fn.ret_type else ""
            lines.append('    @target(os: "windows")')
            decls = [p.raw_decl for p in fn.params]
            if len(decls) <= 2:
                lines.append(f'    fn {fn.method_name}({", ".join(decls)}){ret_part} = "{fn.c_name}"')
            else:
                lines.append(f"    fn {fn.method_name}(")
                for d in decls:
                    lines.append(f"        {d},")
                lines.append(f'    ){ret_part} = "{fn.c_name}"')
        lines.append("}")
        lines.append("")

    if com_ifaces:
        lines.append("pub shareable extern service ComVtbl {")
        if include_rtl_get_version:
            lines.append('    @target(os: "windows")')
            lines.append("    @indirect")
            lines.append("    fn rtl_get_version_indirect(")
            lines.append("        fp: u64,")
            lines.append("        mut info: windows_sys.win32.system.system_information.OsVersionInfoExW,")
            lines.append("    ) -> i32")
        has_iunknown = any(iface.c_name == "IUnknown" for iface in com_ifaces)
        if not has_iunknown:
            lines.extend([
                '    @target(os: "windows")',
                "    @indirect",
                "    fn i_unknown_query_interface(",
                "        fp: u64,",
                "        this: u64,",
                "        riid: windows_core.Guid,",
                "        mut ppv_object: u64,",
                "    ) -> i32",
                '    @target(os: "windows")',
                "    @indirect",
                "    fn i_unknown_add_ref(fp: u64, this: u64) -> u32",
                '    @target(os: "windows")',
                "    @indirect",
                "    fn i_unknown_release(fp: u64, this: u64) -> u32",
            ])
        for iface in com_ifaces:
            for m in iface.methods:
                ret_part = f" -> {m.ret_type}" if m.ret_type else ""
                op_name = f"{to_snake_case(iface.c_name)}_{m.method_name}"
                decls = ["fp: u64", "this: u64"] + [p.raw_decl for p in m.params]
                lines.append('    @target(os: "windows")')
                lines.append("    @indirect")
                if len(decls) <= 3:
                    lines.append(f"    fn {op_name}({', '.join(decls)}){ret_part}")
                else:
                    lines.append(f"    fn {op_name}(")
                    for d in decls:
                        lines.append(f"        {d},")
                    lines.append(f"    ){ret_part}")
        lines.append("}")
        lines.append("")
        lines.extend([
            "/// Reads function pointer `slot` (0-based) from a COM object's vtable.",
            "/// Returns `0` if `raw_obj` or its vtable pointer is null.",
            "pub fn com_vtable_slot(raw_obj: u64, slot: u32) -> u64 needs { std.Unsafe } {",
            "    if raw_obj == 0 {",
            "        return 0",
            "    }",
            "    let vtbl_ptr: std.ffi.Ptr<u64> = std.ffi.Ptr.from_raw<u64>(raw_obj)",
            "    let vtbl: u64 = vtbl_ptr.read()",
            "    if vtbl == 0 {",
            "        return 0",
            "    }",
            "    let slots: std.ffi.Ptr<u64> = std.ffi.Ptr.from_raw<u64>(vtbl)",
            "    slots.read_at(slot.to_u64())",
            "}",
            "",
            "pub fn com_query_interface(",
            "    u: windows_core.IUnknown,",
            "    riid: windows_core.Guid,",
            ") -> windows_core.IUnknown needs { std.Unsafe, ComVtbl } fails { windows_core.Error } {",
            "    let fp: u64 = com_vtable_slot(u.raw, 0)",
            "    if fp == 0 {",
            '        fail windows_core.Error { code: windows_core.ERROR_INVALID_HANDLE, api: "IUnknown::QueryInterface" }',
            "    }",
            "    let out_raw: u64 = 0",
            "    let hr: i32 = ComVtbl.i_unknown_query_interface(fp, u.raw, riid, mut out_raw)",
            "    if hr < 0 {",
            '        fail windows_core.Error { code: hr.to_u32(), api: "IUnknown::QueryInterface" }',
            "    }",
            "    windows_core.IUnknown { raw: out_raw }",
            "}",
            "",
            "pub fn com_add_ref(u: windows_core.IUnknown) -> u32 needs { std.Unsafe, ComVtbl } {",
            "    let fp: u64 = com_vtable_slot(u.raw, 1)",
            "    if fp == 0 {",
            "        return 0",
            "    }",
            "    ComVtbl.i_unknown_add_ref(fp, u.raw)",
            "}",
            "",
            "pub fn com_release(u: windows_core.IUnknown) -> u32 needs { std.Unsafe, ComVtbl } {",
            "    let fp: u64 = com_vtable_slot(u.raw, 2)",
            "    if fp == 0 {",
            "        return 0",
            "    }",
            "    ComVtbl.i_unknown_release(fp, u.raw)",
            "}",
            "",
        ])
    return "\n".join(lines)


def typed_buffer_param(param: dict[str, Any], target: str, ns: str) -> ParamSpec:
    name = to_snake_case(param["Name"])
    typ = param["Type"]
    array = target.startswith("[") and target.endswith("]")
    if array:
        target = target[1:-1]
    kind = typ["Kind"]
    native = typ.get("Child", {}).get("Name")
    if kind not in ("LPArray", "PointerTo") or (kind == "LPArray" and not array):
        raise ValueError(f"Expected a buffer pointer for {name}")
    if native not in ("Void", "Byte") and native != {"u16": "Char", "i32": "Int32"}.get(target, target):
        raise ValueError(f"Cannot project {native} as {target} for {name}")
    if array and "Out" not in param["Attrs"]:
        raise ValueError(f"Expected an output buffer for {name}")
    if target in ("i32", "u32", "u16", "u8"):
        local = qualified = target
    else:
        if STRUCT_NAMESPACES[target] != ns:
            raise ValueError(f"Expected {target} in {ns}")
        local = STRUCT_NAMES[target]
        qualified = f"{ns}.{local}"
    if array:
        return ParamSpec(name, f"@ptr mut {name}: [{qualified}]", f"mut {name}: [{local}]", f"mut {name}")
    return ParamSpec(name, f"mut {name}: {qualified}", f"mut {name}: {local}", f"mut {name}")


def render_namespace_module(
    module_cfg: dict[str, Any],
    api_index: dict[str, Any],
    global_types: dict[str, Any],
    commit: str,
    version: str,
    arch: str,
) -> tuple[str, list[StructSpec], list[ConstSpec], list[FunctionSpec], list[ComInterfaceSpec], list[ComClassSpec]]:
    ns = module_cfg["namespace"]
    lines = [
        "// DO NOT EDIT: generated by packages/tools/bindgen/gen_win32.py",
        f"// Source: marlersoft/win32json@{commit} (win32metadata {version}, {arch})",
        f"namespace {ns}",
        "",
    ]

    consts = collect_constants(module_cfg, api_index, global_types)
    resolve_transitive_deps(module_cfg, api_index, global_types)
    for c in consts:
        doc = c.doc or f"Win32 constant `{c.c_name}`."
        bname = c.blood_name or c.c_name
        lines.append(f"/// {doc}")
        lines.append(f"pub const {bname}: {c.blood_type} = {c.blood_value}")
    if consts:
        lines.append("")

    com_classes: list[ComClassSpec] = []
    for clsid_name in module_cfg.get("com_classes", []):
        raw = api_index["types"].get(clsid_name) or global_types[clsid_name]
        clsid_const = f"CLSID_{to_snake_case(clsid_name).upper()}"
        com_classes.append(ComClassSpec(clsid_name, clsid_const, raw["Guid"], ns))
        lines.append(f"pub const {clsid_const}: windows_core.Guid = {format_blood_guid(raw['Guid'])}")
    if com_classes:
        lines.append("")

    structs: list[StructSpec] = []
    for s_name in module_cfg.get("structs", []):
        spec = build_struct_spec(s_name, global_types, ns)
        structs.append(spec)
        lines.extend(render_struct_block(spec))

    com_ifaces: list[ComInterfaceSpec] = []
    for iface_name, wanted_methods in module_cfg.get("com_interfaces", {}).items():
        spec = build_com_interface_spec(iface_name, wanted_methods, api_index, global_types, ns)
        com_ifaces.append(spec)
        lines.append(f"pub const {spec.iid_const}: windows_core.Guid = {format_blood_guid(spec.guid_str)}")
        for m in spec.methods:
            lines.append(f"pub const {m.vtbl_const}: u32 = {m.slot}")
        lines.append("@derive(Copy, Eq, Hash)")
        lines.append("@repr(transparent)")
        lines.append(f"pub struct {spec.blood_name} {{")
        lines.append("    pub raw: u64")
        lines.append("}")
        lines.append(f"pub fn {spec.blood_name}.null() -> {spec.blood_name} {{ {spec.blood_name} {{ raw: 0 }} }}")
        lines.append(f"pub fn {spec.blood_name}.from_raw(raw: u64) -> {spec.blood_name} {{ {spec.blood_name} {{ raw }} }}")
        lines.append(f"pub fn {spec.blood_name}.raw(p: {spec.blood_name}) -> u64 {{ p.raw }}")
        lines.append(f"pub fn {spec.blood_name}.is_null(p: {spec.blood_name}) -> bool {{ p.raw == 0 }}")
        lines.append(f"pub fn {spec.blood_name}.as_unknown(p: {spec.blood_name}) -> windows_core.IUnknown {{ windows_core.IUnknown {{ raw: p.raw }} }}")
        lines.append("")

    fn_specs_for_dll: list[FunctionSpec] = []
    functions = module_cfg.get("functions", [])
    typed_buffers = module_cfg.get("typed_buffers", {})
    if not typed_buffers.keys() <= set(functions):
        raise ValueError(f"Typed buffers require a matching raw function in {ns}")
    for fn_name, buffer in [(name, None) for name in functions] + list(typed_buffers.items()):
        fn_def = api_index["functions"][fn_name]
        dll_import = fn_def["DllImport"]
        service_name = resolve_dll_service_name(dll_import)
        method_name = to_snake_case(fn_name)
        ret = resolve_return_type(fn_def["ReturnType"], global_types)
        dll_params = [resolve_param(p, global_types, None, fn_name) for p in fn_def["Params"]]
        mod_params = [resolve_param(p, global_types, ns, fn_name) for p in fn_def["Params"]]
        if buffer:
            names = [p["Name"] for p in fn_def["Params"]]
            for param_name, target in buffer["params"].items():
                index = names.index(param_name)
                typed = typed_buffer_param(fn_def["Params"][index], target, ns)
                dll_params[index] = mod_params[index] = typed
            method_name += "_" + buffer["suffix"]
        fn_specs_for_dll.append(
            FunctionSpec(fn_name, method_name, dll_import, service_name, ns, dll_params, ret)
        )

        ret_part = f" -> {ret}" if ret else ""
        fn_decls = [p.fn_decl for p in mod_params]
        call_args = [p.call_arg for p in mod_params]
        call_expr = f"windows_sys.{service_name}.{method_name}({', '.join(call_args)})"
        last_err_note = ", sets LastError on failure." if fn_def.get("SetLastError") else "."
        lines.append(f"/// Win32 `{fn_name}` (`{dll_import}`){last_err_note}")
        if len(fn_decls) <= 2:
            lines.append(
                f"pub fn {method_name}({', '.join(fn_decls)}){ret_part} needs {{ windows_sys.{service_name} }} {{"
            )
            lines.append(f"    {call_expr}")
            lines.append("}")
        else:
            lines.append(f"pub fn {method_name}(")
            for d in fn_decls:
                lines.append(f"    {d},")
            lines.append(f"){ret_part} needs {{ windows_sys.{service_name} }} {{")
            lines.append(f"    {call_expr}")
            lines.append("}")
    for alias in EXTRA_FUNCTION_ALIASES.get(ns, []):
        service_name = resolve_dll_service_name(alias["dll_import"])
        dll_params = [
            ParamSpec(
                pname,
                raw_decl if ":" in raw_decl else f"{pname}: {raw_decl}",
                fn_decl if ":" in fn_decl else f"{pname}: {fn_decl}",
                call_arg,
            )
            for pname, raw_decl, fn_decl, call_arg in alias["params"]
        ]
        fn_specs_for_dll.append(
            FunctionSpec(
                alias["c_name"],
                alias["method_name"],
                alias["dll_import"],
                service_name,
                ns,
                dll_params,
                alias["ret_type"],
            )
        )
        ret_part = f" -> {alias['ret_type']}" if alias["ret_type"] else ""
        fn_decls = [p.fn_decl for p in dll_params]
        call_args = [p.call_arg for p in dll_params]
        call_expr = f"windows_sys.{service_name}.{alias['method_name']}({', '.join(call_args)})"
        lines.append(f"/// {alias['doc']}")
        if len(fn_decls) <= 2:
            lines.append(
                f"pub fn {alias['method_name']}({', '.join(fn_decls)}){ret_part} needs {{ windows_sys.{service_name} }} {{"
            )
            lines.append(f"    {call_expr}")
            lines.append("}")
        else:
            lines.append(f"pub fn {alias['method_name']}(")
            for d in fn_decls:
                lines.append(f"    {d},")
            lines.append(f"){ret_part} needs {{ windows_sys.{service_name} }} {{")
            lines.append(f"    {call_expr}")
            lines.append("}")
    if fn_specs_for_dll:
        lines.append("")

    return "\n".join(lines), structs, consts, fn_specs_for_dll, com_ifaces, com_classes


def render_handles_gen_blood(auto_handles: dict[str, str], commit: str, version: str, arch: str) -> str:
    lines = [
        "// DO NOT EDIT: generated by packages/tools/bindgen/gen_win32.py",
        f"// Source: marlersoft/win32json@{commit} (win32metadata {version}, {arch})",
        "namespace windows_core",
        "",
    ]
    for c_name, fq_name in sorted(auto_handles.items()):
        struct_name = fq_name.split(".")[-1]
        lines.extend([
            f"/// Opaque Win32 handle (`{c_name}`). Zero represents NULL.",
            "@derive(Copy, Eq, Hash)",
            "@repr(transparent)",
            f"pub struct {struct_name} {{",
            "    pub raw: u64",
            "}",
            f"pub fn {struct_name}.null() -> {struct_name} {{ {struct_name} {{ raw: 0 }} }}",
            f"pub fn {struct_name}.from_raw(raw: u64) -> {struct_name} {{ {struct_name} {{ raw }} }}",
            f"pub fn {struct_name}.raw(h: {struct_name}) -> u64 {{ h.raw }}",
            f"pub fn {struct_name}.is_null(h: {struct_name}) -> bool {{ h.raw == 0 }}",
            "",
        ])
    return "\n".join(lines)


def render_layout_tests(structs: list[StructSpec], auto_handles: dict[str, str] | None = None) -> str:
    lines = [
        "// DO NOT EDIT: generated by packages/tools/bindgen/gen_win32.py",
        "namespace windows_sys.layout_tests",
        "",
        'test "core interop type layouts match x64 Windows ABI" {',
    ]
    all_handles = set(HANDLE_TYPES.values()) | set((auto_handles or {}).values())
    for h in sorted(all_handles):
        lines.append(f"    assert std.mem.size_of<{h}>() == 8")
        lines.append(f"    assert std.mem.align_of<{h}>() == 8")
    lines.extend([
        "    assert std.mem.size_of<windows_core.Guid>() == 16",
        "    assert std.mem.align_of<windows_core.Guid>() == 4",
        "    assert std.mem.size_of<windows_core.IUnknown>() == 8",
        "    assert std.mem.align_of<windows_core.IUnknown>() == 8",
        "    assert std.mem.size_of<windows_core.Socket>() == 8",
        "    assert std.mem.size_of<windows_core.Hbitmap>() == 8",
        "    assert std.mem.size_of<windows_core.FindFileHandle>() == 8",
        "    assert std.mem.size_of<windows_core.Boolean>() == 1",
        "    assert std.mem.align_of<windows_core.Boolean>() == 1",
        "    assert std.mem.size_of<windows_core.Hresult>() == 4",
        "    assert std.mem.align_of<windows_core.Hresult>() == 4",
        "}",
        "",
        'test "generated struct layouts match x64 Windows ABI" {',
    ])
    for s in structs:
        fq = f"{s.namespace}.{s.blood_name}"
        lines.append(f"    assert std.mem.size_of<{fq}>() == {s.size}")
        lines.append(f"    assert std.mem.align_of<{fq}>() == {s.align}")
    lines.append("}")
    lines.append("")
    return "\n".join(lines)


def render_abi_check_c(
    structs: list[StructSpec],
    consts: list[ConstSpec],
    com_ifaces: list[ComInterfaceSpec],
    com_classes: list[ComClassSpec],
    extra_headers: list[str] | tuple[str, ...] = (),
) -> str:
    lines = [
        "/* DO NOT EDIT: generated by packages/tools/bindgen/gen_win32.py */",
        "#define WIN32_LEAN_AND_MEAN",
        "#define COBJMACROS",
        "#include <stddef.h>",
        "#include <stdint.h>",
        "#include <stdio.h>",
        "#include <string.h>",
        "#include <wchar.h>",
        "#include <winsock2.h>",
        "#include <ws2tcpip.h>",
        "#include <windows.h>",
        "#include <winternl.h>",
        "#include <psapi.h>",
        "#include <shellapi.h>",
        "#include <shellscalingapi.h>",
        "#include <shlobj.h>",
        "#include <tlhelp32.h>",
        "#include <commdlg.h>",
        "#include <objbase.h>",
        "#include <shobjidl.h>",
        "#include <dxgi.h>",
        "#include <dcommon.h>",
        "#include <d2d1.h>",
        "#include <dwmapi.h>",
        "#include <wincodec.h>",
        "#include <d3d11.h>",
        "#include <d3dcompiler.h>",
        "#include <d3d12.h>",
        "#include <dxgi1_4.h>",
        "#include <bcrypt.h>",
        "#include <winhttp.h>",
        "#include <xinput.h>",
        "#include <mmdeviceapi.h>",
        "#include <audioclient.h>",
        "#include <gl/GL.h>",
        "#include <wincred.h>",
        "#include <aclapi.h>",
        "#include <sddl.h>",
        "#include <powrprof.h>",
        "#include <iphlpapi.h>",
        "#include <wincrypt.h>",
        "#include <commctrl.h>",
        "#include <avrt.h>",
        "#include <imm.h>",
        "#include <shlwapi.h>",
        "#include <ole2.h>",
        "#include <oleauto.h>",
        "#include <timeapi.h>",
        "#include <mfapi.h>",
        "#include <mfidl.h>",
        "#include <mfreadwrite.h>",
        "#include <roapi.h>",
        "#include <winstring.h>",
        "#include <winver.h>",
        "#include <dbghelp.h>",
        "#include <pdh.h>",
        "#include <pdhmsg.h>",
        "#include <wintrust.h>",
        "#include <softpub.h>",
        "#include <mscat.h>",
    ]
    seen_hdrs = {line.strip() for line in lines}
    for hdr in extra_headers:
        inc = f"#include <{hdr}>"
        if inc not in seen_hdrs:
            lines.append(inc)
            seen_hdrs.add(inc)
    lines.extend([
        "",
        "/* Struct size, alignment, and per-field offset assertions against Windows SDK. */",
    ])
    for s in structs:
        if s.c_name == "DWRITE_TEXT_METRICS":
            continue
        c_type = C_STRUCT_TYPE_OVERRIDES.get(s.c_name, s.c_name)
        lines.append(f'_Static_assert(sizeof({c_type}) == {s.size}, "sizeof({c_type})");')
        lines.append(f'_Static_assert(_Alignof({c_type}) == {s.align}, "alignof({c_type})");')
        offset = 0
        for f in s.fields:
            eff_align = min(f.align, s.packing) if s.packing > 0 else f.align
            offset = align_up(offset, eff_align)
            lines.append(
                f'_Static_assert(offsetof({c_type}, {f.c_name}) == {offset}, '
                f'"offsetof({c_type}, {f.c_name})");'
            )
            offset += f.size

    lines.append("")
    skip_c_const = {
        "FALSE", "TRUE", "INVALID_HANDLE_VALUE", "INVALID_SOCKET", "PROCESS_SYNCHRONIZE",
        "ERROR_SUCCESS", "STD_INPUT_HANDLE", "STD_OUTPUT_HANDLE", "STD_ERROR_HANDLE",
        "HKEY_CLASSES_ROOT", "HKEY_CURRENT_USER", "HKEY_LOCAL_MACHINE",
        "HKEY_USERS", "HKEY_CURRENT_CONFIG", "HWND_MESSAGE", "CW_USEDEFAULT",
        "FILE_SHARE_NONE",
        "DWRITE_FACTORY_TYPE_SHARED", "DWRITE_FACTORY_TYPE_ISOLATED",
        "DWRITE_FONT_WEIGHT_THIN", "DWRITE_FONT_WEIGHT_LIGHT", "DWRITE_FONT_WEIGHT_NORMAL",
        "DWRITE_FONT_WEIGHT_MEDIUM", "DWRITE_FONT_WEIGHT_SEMI_BOLD", "DWRITE_FONT_WEIGHT_BOLD",
        "DWRITE_FONT_STYLE_NORMAL", "DWRITE_FONT_STYLE_OBLIQUE", "DWRITE_FONT_STYLE_ITALIC",
        "DWRITE_FONT_STRETCH_NORMAL", "DWRITE_FONT_STRETCH_CONDENSED", "DWRITE_FONT_STRETCH_EXPANDED",
        "DWRITE_TEXT_ALIGNMENT_LEADING", "DWRITE_TEXT_ALIGNMENT_TRAILING",
        "DWRITE_TEXT_ALIGNMENT_CENTER", "DWRITE_TEXT_ALIGNMENT_JUSTIFIED",
        "DWRITE_PARAGRAPH_ALIGNMENT_NEAR", "DWRITE_PARAGRAPH_ALIGNMENT_FAR",
        "DWRITE_PARAGRAPH_ALIGNMENT_CENTER",
        "DWRITE_MEASURING_MODE_NATURAL", "DWRITE_MEASURING_MODE_GDI_CLASSIC",
        "DWRITE_MEASURING_MODE_GDI_NATURAL",
        "DWRITE_WORD_WRAPPING_WRAP", "DWRITE_WORD_WRAPPING_NO_WRAP",
        "DWRITE_WORD_WRAPPING_EMERGENCY_BREAK", "DWRITE_WORD_WRAPPING_WHOLE_WORD",
        "DWRITE_WORD_WRAPPING_CHARACTER",
        "FIONBIO",
        "HEAP_NONE",
        "PROCESS_NAME_WIN32",
        "THREAD_CREATE_RUN_IMMEDIATELY",
        "THREAD_CREATE_SUSPENDED",
        "IDC_ARROW",
        "IDC_HAND",
        "IDC_SIZEWE",
        "IDC_SIZENS",
        "PDH_MORE_DATA",
    }
    for c in consts:
        if c.c_name in skip_c_const or c.blood_type in ("windows_core.Guid", "str", "windows_core.DpiAwarenessContext"):
            continue
        lines.append(f'_Static_assert((int64_t)({c.c_name}) == (int64_t)({c.c_value_expr}), "{c.c_name}");')

    lines.extend([
        "",
        '_Static_assert((uint64_t)(uintptr_t)INVALID_HANDLE_VALUE == UINT64_C(0xFFFFFFFFFFFFFFFF), "INVALID_HANDLE_VALUE");',
        '_Static_assert((uint64_t)INVALID_SOCKET == UINT64_C(0xFFFFFFFFFFFFFFFF), "INVALID_SOCKET");',
        '_Static_assert((uint64_t)(uintptr_t)HKEY_CLASSES_ROOT == UINT64_C(0xFFFFFFFF80000000), "HKEY_CLASSES_ROOT");',
        '_Static_assert((uint64_t)(uintptr_t)HKEY_CURRENT_USER == UINT64_C(0xFFFFFFFF80000001), "HKEY_CURRENT_USER");',
        '_Static_assert((uint64_t)(uintptr_t)HKEY_LOCAL_MACHINE == UINT64_C(0xFFFFFFFF80000002), "HKEY_LOCAL_MACHINE");',
        '_Static_assert((uint64_t)(uintptr_t)HKEY_USERS == UINT64_C(0xFFFFFFFF80000003), "HKEY_USERS");',
        '_Static_assert((uint64_t)(uintptr_t)HKEY_CURRENT_CONFIG == UINT64_C(0xFFFFFFFF80000005), "HKEY_CURRENT_CONFIG");',
        '_Static_assert((uint64_t)(uintptr_t)HWND_MESSAGE == UINT64_C(0xFFFFFFFFFFFFFFFD), "HWND_MESSAGE");',
        '_Static_assert((int32_t)CW_USEDEFAULT == (int32_t)0x80000000, "CW_USEDEFAULT");',
        '_Static_assert((int32_t)FIONBIO == (int32_t)(-2147195266), "FIONBIO");',
        '_Static_assert((int32_t)PDH_MORE_DATA == (int32_t)(-2147481646), "PDH_MORE_DATA");',
        '_Static_assert((uint32_t)STD_INPUT_HANDLE == (uint32_t)-10, "STD_INPUT_HANDLE");',
        '_Static_assert((uint32_t)STD_OUTPUT_HANDLE == (uint32_t)-11, "STD_OUTPUT_HANDLE");',
        '_Static_assert((uint32_t)STD_ERROR_HANDLE == (uint32_t)-12, "STD_ERROR_HANDLE");',
        '_Static_assert((uint32_t)SYNCHRONIZE == 0x00100000U, "SYNCHRONIZE");',
        '_Static_assert((uint32_t)ERROR_SUCCESS == 0U, "ERROR_SUCCESS");',
        '_Static_assert((uint32_t)CREATE_SUSPENDED == 4U, "CREATE_SUSPENDED");',
        '_Static_assert(sizeof(RTL_OSVERSIONINFOEXW) == sizeof(OSVERSIONINFOEXW), "RTL_OSVERSIONINFOEXW");',
        '_Static_assert(sizeof(D2D_POINT_2F) == 8 && _Alignof(D2D_POINT_2F) == 4, "D2D_POINT_2F");',
        '_Static_assert(sizeof(D2D_SIZE_F) == 8 && _Alignof(D2D_SIZE_F) == 4, "D2D_SIZE_F");',
        '_Static_assert(sizeof(D2D_RECT_F) == 16 && _Alignof(D2D_RECT_F) == 4, "D2D_RECT_F");',
        '_Static_assert(sizeof(D2D_MATRIX_3X2_F) == 24 && _Alignof(D2D_MATRIX_3X2_F) == 4, "D2D_MATRIX_3X2_F");',
        "",
        "/* COM vtable slot assertions against Windows SDK C vtbl headers. */",
    ])
    c_vtbl_ifaces = {
        "IUnknown", "IDXGIObject", "IDXGIFactory", "IDXGIAdapter", "IDXGISwapChain",
        "IModalWindow", "IFileDialog", "IFileOpenDialog",
        "IWICImagingFactory", "IWICBitmapDecoder", "IWICBitmapSource", "IWICFormatConverter",
        "ID3D11Device", "ID3D11DeviceContext", "ID3D11Texture2D",
        "ID3D12Device", "ID3D12CommandQueue", "ID3D12CommandAllocator", "ID3D12GraphicsCommandList", "ID3D12DescriptorHeap", "ID3D12Fence",
        "IDXGIFactory2", "IDXGISwapChain3",
        "IFileSaveDialog", "IShellItem",
        "IMMDeviceEnumerator", "IMMDevice", "IAudioClient", "IAudioRenderClient", "IAudioCaptureClient",
    }
    vtbl_checks = 0
    for iface in com_ifaces:
        if iface.c_name in c_vtbl_ifaces:
            for m in iface.methods:
                lines.append(
                    f'_Static_assert(offsetof({iface.c_name}Vtbl, {m.method_c_name}) == {m.slot} * sizeof(void*), '
                    f'"vtbl {iface.c_name}::{m.method_c_name}");'
                )
                vtbl_checks += 1
    lines.extend([
        "",
        "/* Core interop types (GUID, HRESULT, BOOLEAN) and HRESULT constants. */",
        '_Static_assert(sizeof(GUID) == 16, "sizeof(GUID)");',
        '_Static_assert(_Alignof(GUID) == 4, "alignof(GUID)");',
        '_Static_assert(offsetof(GUID, Data1) == 0, "offsetof(GUID, Data1)");',
        '_Static_assert(offsetof(GUID, Data2) == 4, "offsetof(GUID, Data2)");',
        '_Static_assert(offsetof(GUID, Data3) == 6, "offsetof(GUID, Data3)");',
        '_Static_assert(offsetof(GUID, Data4) == 8, "offsetof(GUID, Data4)");',
        '_Static_assert(sizeof(HRESULT) == 4, "sizeof(HRESULT)");',
        '_Static_assert(_Alignof(HRESULT) == 4, "alignof(HRESULT)");',
        '_Static_assert(sizeof(BOOLEAN) == 1, "sizeof(BOOLEAN)");',
        '_Static_assert((int32_t)S_OK == 0, "S_OK");',
        '_Static_assert((int32_t)S_FALSE == 1, "S_FALSE");',
        '_Static_assert((int32_t)E_UNEXPECTED == -2147418113, "E_UNEXPECTED");',
        '_Static_assert((int32_t)E_NOTIMPL == -2147467263, "E_NOTIMPL");',
        '_Static_assert((int32_t)E_NOINTERFACE == -2147467262, "E_NOINTERFACE");',
        '_Static_assert((int32_t)E_POINTER == -2147467261, "E_POINTER");',
        '_Static_assert((int32_t)E_ABORT == -2147467260, "E_ABORT");',
        '_Static_assert((int32_t)E_FAIL == -2147467259, "E_FAIL");',
        '_Static_assert((int32_t)E_ACCESSDENIED == -2147024891, "E_ACCESSDENIED");',
        '_Static_assert((int32_t)E_HANDLE == -2147024890, "E_HANDLE");',
        '_Static_assert((int32_t)E_OUTOFMEMORY == -2147024882, "E_OUTOFMEMORY");',
        '_Static_assert((int32_t)E_INVALIDARG == -2147024809, "E_INVALIDARG");',
        '_Static_assert((int32_t)__HRESULT_FROM_WIN32(ERROR_ACCESS_DENIED) == (int32_t)E_ACCESSDENIED, "__HRESULT_FROM_WIN32(ERROR_ACCESS_DENIED)");',
        "",
        "/* Link-time checks confirming real DLL exports (not C macros or inline wrappers). */",
        "typedef BOOL(WINAPI *PFN_CloseHandle)(HANDLE);",
        "typedef DWORD(WINAPI *PFN_GetLastError)(void);",
        "typedef DWORD(WINAPI *PFN_GetCurrentProcessId)(void);",
        "typedef HANDLE(WINAPI *PFN_CreateToolhelp32Snapshot)(DWORD, DWORD);",
        "typedef HWND(WINAPI *PFN_FindWindowW)(LPCWSTR, LPCWSTR);",
        "typedef BOOL(WINAPI *PFN_GetWindowRect)(HWND, LPRECT);",
        "typedef LSTATUS(WINAPI *PFN_RegOpenKeyExW)(HKEY, LPCWSTR, DWORD, REGSAM, PHKEY);",
        "typedef SC_HANDLE(WINAPI *PFN_OpenSCManagerW)(LPCWSTR, LPCWSTR, DWORD);",
        "typedef BOOL(WINAPI *PFN_GetOpenFileNameW)(LPOPENFILENAMEW);",
        "typedef HRESULT(WINAPI *PFN_CoInitializeEx)(LPVOID, DWORD);",
        "typedef PTP_POOL(WINAPI *PFN_CreateThreadpool)(PVOID);",
        "typedef ATOM(WINAPI *PFN_RegisterClassExW)(const WNDCLASSEXW *);",
        "typedef HINSTANCE(WINAPI *PFN_ShellExecuteW)(HWND, LPCWSTR, LPCWSTR, LPCWSTR, LPCWSTR, INT);",
        "typedef BOOL(WINAPI *PFN_CreateProcessW)(LPCWSTR, LPWSTR, LPSECURITY_ATTRIBUTES, LPSECURITY_ATTRIBUTES, BOOL, DWORD, LPVOID, LPCWSTR, LPSTARTUPINFOW, LPPROCESS_INFORMATION);",
        "typedef BOOL(WINAPI *PFN_OpenClipboard)(HWND);",
        "typedef BOOL(WINAPI *PFN_BitBlt)(HDC, int, int, int, int, HDC, int, int, DWORD);",
        "typedef int(WINAPI *PFN_FillRect)(HDC, const RECT *, HBRUSH);",
        "typedef BOOL(WINAPI *PFN_TextOutW)(HDC, int, int, LPCWSTR, int);",
        "typedef int(WSAAPI *PFN_connect)(SOCKET, const struct sockaddr *, int);",
        "typedef int(WSAAPI *PFN_bind)(SOCKET, const struct sockaddr *, int);",
        "typedef int(WSAAPI *PFN_listen)(SOCKET, int);",
        "typedef SOCKET(WSAAPI *PFN_accept)(SOCKET, struct sockaddr *, int *);",
        "typedef int(WSAAPI *PFN_send)(SOCKET, const char *, int, int);",
        "typedef int(WSAAPI *PFN_recv)(SOCKET, char *, int, int);",
        "typedef INT(WSAAPI *PFN_getaddrinfo)(PCSTR, PCSTR, const ADDRINFOA *, PADDRINFOA *);",
        "typedef INT(WSAAPI *PFN_GetAddrInfoW)(PCWSTR, PCWSTR, const ADDRINFOW *, PADDRINFOW *);",
        "typedef HRESULT(STDAPICALLTYPE *PFN_DwmExtendFrameIntoClientArea)(HWND, const MARGINS *);",
        "typedef HRESULT(STDAPICALLTYPE *PFN_DwmIsCompositionEnabled)(BOOL *);",
        "typedef BOOL(WINAPI *PFN_SetLayeredWindowAttributes)(HWND, COLORREF, BYTE, DWORD);",
        "typedef HRESULT(WINAPI *PFN_D3D11CreateDevice)(IDXGIAdapter *, D3D_DRIVER_TYPE, HMODULE, UINT, const D3D_FEATURE_LEVEL *, UINT, UINT, ID3D11Device **, D3D_FEATURE_LEVEL *, ID3D11DeviceContext **);",
        "typedef HRESULT(WINAPI *PFN_D3D11CreateDeviceAndSwapChain)(IDXGIAdapter *, D3D_DRIVER_TYPE, HMODULE, UINT, const D3D_FEATURE_LEVEL *, UINT, UINT, const DXGI_SWAP_CHAIN_DESC *, IDXGISwapChain **, ID3D11Device **, D3D_FEATURE_LEVEL *, ID3D11DeviceContext **);",
        "typedef HRESULT(WINAPI *PFN_D3DCompile)(LPCVOID, SIZE_T, LPCSTR, const D3D_SHADER_MACRO *, ID3DInclude *, LPCSTR, LPCSTR, UINT, UINT, ID3DBlob **, ID3DBlob **);",
        "typedef HRESULT(WINAPI *PFN_D3D12CreateDevice)(IUnknown *, D3D_FEATURE_LEVEL, REFIID, void **);",
        "typedef int(WINAPI *PFN_ChoosePixelFormat)(HDC, const PIXELFORMATDESCRIPTOR *);",
        "typedef BOOL(WINAPI *PFN_SetPixelFormat)(HDC, int, const PIXELFORMATDESCRIPTOR *);",
        "typedef BOOL(WINAPI *PFN_SwapBuffers)(HDC);",
        "typedef HGLRC(WINAPI *PFN_wglCreateContext)(HDC);",
        "typedef BOOL(WINAPI *PFN_wglDeleteContext)(HGLRC);",
        "typedef BOOL(WINAPI *PFN_wglMakeCurrent)(HDC, HGLRC);",
        "typedef void(APIENTRY *PFN_glClear)(GLbitfield);",
        "typedef void(APIENTRY *PFN_glViewport)(GLint, GLint, GLsizei, GLsizei);",
        "typedef HANDLE(WINAPI *PFN_AvSetMmThreadCharacteristicsW)(LPCWSTR, LPDWORD);",
        "typedef HCERTSTORE(WINAPI *PFN_CertOpenStore)(LPCSTR, DWORD, HCRYPTPROV_LEGACY, DWORD, const void *);",
        "typedef ULONG(WINAPI *PFN_GetAdaptersAddresses)(ULONG, ULONG, PVOID, PIP_ADAPTER_ADDRESSES, PULONG);",
        "typedef HIMC(WINAPI *PFN_ImmGetContext)(HWND);",
        "typedef IStream *(STDAPICALLTYPE *PFN_SHCreateMemStream)(const BYTE *, UINT);",
        "typedef BOOL(WINAPI *PFN_RemoveWindowSubclass)(HWND, SUBCLASSPROC, UINT_PTR);",
        "typedef BSTR(WINAPI *PFN_SysAllocString)(const OLECHAR *);",
        "typedef MMRESULT(WINAPI *PFN_timeBeginPeriod)(UINT);",
        "typedef HRESULT(STDAPICALLTYPE *PFN_MFStartup)(ULONG, DWORD);",
        "typedef HRESULT(WINAPI *PFN_WindowsCreateString)(PCNZWCH, UINT32, HSTRING *);",
        "typedef BOOL(WINAPI *PFN_GetSystemTimes)(PFILETIME, PFILETIME, PFILETIME);",
        "typedef DWORD(WINAPI *PFN_GetPriorityClass)(HANDLE);",
        "typedef BOOL(WINAPI *PFN_SetPriorityClass)(HANDLE, DWORD);",
        "typedef BOOL(WINAPI *PFN_GetProcessIoCounters)(HANDLE, PIO_COUNTERS);",
        "typedef BOOL(WINAPI *PFN_EnumServicesStatusExW)(SC_HANDLE, SC_ENUM_TYPE, DWORD, DWORD, LPBYTE, DWORD, LPDWORD, LPDWORD, LPDWORD, LPCWSTR);",
        "typedef BOOL(WINAPI *PFN_StartServiceW)(SC_HANDLE, DWORD, LPCWSTR *);",
        "typedef BOOL(WINAPI *PFN_ControlService)(SC_HANDLE, DWORD, LPSERVICE_STATUS);",
        "typedef BOOL(WINAPI *PFN_QueryServiceConfigW)(SC_HANDLE, LPQUERY_SERVICE_CONFIGW, DWORD, LPDWORD);",
        "typedef BOOL(WINAPI *PFN_QueryServiceConfig2W)(SC_HANDLE, DWORD, LPBYTE, DWORD, LPDWORD);",
        "typedef DWORD(WINAPI *PFN_GetExtendedTcpTable)(PVOID, PDWORD, BOOL, ULONG, TCP_TABLE_CLASS, ULONG);",
        "typedef DWORD(WINAPI *PFN_GetExtendedUdpTable)(PVOID, PDWORD, BOOL, ULONG, UDP_TABLE_CLASS, ULONG);",
        "typedef BOOL(WINAPI *PFN_LookupAccountSidW)(LPCWSTR, PSID, LPWSTR, LPDWORD, LPWSTR, LPDWORD, PSID_NAME_USE);",
        "typedef BOOL(WINAPI *PFN_GetProcessAffinityMask)(HANDLE, PDWORD_PTR, PDWORD_PTR);",
        "typedef BOOL(WINAPI *PFN_SetProcessAffinityMask)(HANDLE, DWORD_PTR);",
        "typedef BOOL(WINAPI *PFN_IsWow64Process2)(HANDLE, USHORT *, USHORT *);",
        "typedef BOOL(WINAPI *PFN_GetThreadTimes)(HANDLE, LPFILETIME, LPFILETIME, LPFILETIME, LPFILETIME);",
        "typedef DWORD_PTR(WINAPI *PFN_SHGetFileInfoW)(LPCWSTR, DWORD, SHFILEINFOW *, UINT, UINT);",
        "typedef UINT(WINAPI *PFN_ExtractIconExW)(LPCWSTR, int, HICON *, HICON *, UINT);",
        "typedef NTSTATUS(NTAPI *PFN_NtQuerySystemInformation)(SYSTEM_INFORMATION_CLASS, PVOID, ULONG, PULONG);",
        "typedef NTSTATUS(NTAPI *PFN_NtQueryInformationProcess)(HANDLE, PROCESSINFOCLASS, PVOID, ULONG, PULONG);",
        "typedef NTSTATUS(NTAPI *PFN_NtQueryObject)(HANDLE, OBJECT_INFORMATION_CLASS, PVOID, ULONG, PULONG);",
        "typedef NTSTATUS(NTAPI *PFN_NtQueryInformationThread)(HANDLE, THREADINFOCLASS, PVOID, ULONG, PULONG);",
        "typedef BOOL(WINAPI *PFN_TerminateThread)(HANDLE, DWORD);",
        "typedef BOOL(WINAPI *PFN_GetThreadContext)(HANDLE, LPCONTEXT);",
        "typedef BOOL(WINAPI *PFN_SetThreadContext)(HANDLE, const CONTEXT *);",
        "typedef BOOL(WINAPI *PFN_GetExitCodeThread)(HANDLE, LPDWORD);",
        "typedef int(WINAPI *PFN_GetThreadPriority)(HANDLE);",
        "typedef BOOL(WINAPI *PFN_SetThreadPriority)(HANDLE, int);",
        "typedef DWORD_PTR(WINAPI *PFN_SetThreadAffinityMask)(HANDLE, DWORD_PTR);",
        "typedef DWORD(WINAPI *PFN_GetThreadId)(HANDLE);",
        "typedef BOOL(WINAPI *PFN_IsWow64Process)(HANDLE, PBOOL);",
        "typedef BOOL(WINAPI *PFN_GetLogicalProcessorInformationEx)(LOGICAL_PROCESSOR_RELATIONSHIP, PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX, PDWORD);",
        "typedef BOOL(WINAPI *PFN_K32GetPerformanceInfo)(PPERFORMANCE_INFORMATION, DWORD);",
        "typedef DWORD(WINAPI *PFN_GetGuiResources)(HANDLE, DWORD);",
        "typedef BOOL(WINAPI *PFN_ChangeServiceConfigW)(SC_HANDLE, DWORD, DWORD, DWORD, LPCWSTR, LPCWSTR, LPDWORD, LPCWSTR, LPCWSTR, LPCWSTR, LPCWSTR);",
        "typedef BOOL(WINAPI *PFN_ChangeServiceConfig2W)(SC_HANDLE, DWORD, LPVOID);",
        "typedef BOOL(WINAPI *PFN_DeleteService)(SC_HANDLE);",
        "typedef BOOL(WINAPI *PFN_EnumDependentServicesW)(SC_HANDLE, DWORD, LPENUM_SERVICE_STATUSW, DWORD, LPDWORD, LPDWORD);",
        "typedef BOOL(WINAPI *PFN_QueryServiceStatusEx)(SC_HANDLE, SC_STATUS_TYPE, LPBYTE, DWORD, LPDWORD);",
        "typedef BOOL(WINAPI *PFN_LookupPrivilegeNameW)(LPCWSTR, PLUID, LPWSTR, LPDWORD);",
        "typedef PDWORD(WINAPI *PFN_GetSidSubAuthority)(PSID, DWORD);",
        "typedef PUCHAR(WINAPI *PFN_GetSidSubAuthorityCount)(PSID);",
        "typedef DWORD(WINAPI *PFN_SetTcpEntry)(PMIB_TCPROW);",
        "typedef NETIO_STATUS(WINAPI *PFN_GetIfTable2)(PMIB_IF_TABLE2 *);",
        "typedef VOID(WINAPI *PFN_FreeMibTable)(PVOID);",
        "typedef ULONG(WINAPI *PFN_GetPerTcpConnectionEStats)(PMIB_TCPROW, TCP_ESTATS_TYPE, PUCHAR, ULONG, ULONG, PUCHAR, ULONG, ULONG, PUCHAR, ULONG, ULONG);",
        "typedef ULONG(WINAPI *PFN_SetPerTcpConnectionEStats)(PMIB_TCPROW, TCP_ESTATS_TYPE, PUCHAR, ULONG, ULONG, ULONG);",
        "typedef ULONG(WINAPI *PFN_GetPerTcp6ConnectionEStats)(PMIB_TCP6ROW, TCP_ESTATS_TYPE, PUCHAR, ULONG, ULONG, PUCHAR, ULONG, ULONG, PUCHAR, ULONG, ULONG);",
        "typedef ULONG(WINAPI *PFN_SetPerTcp6ConnectionEStats)(PMIB_TCP6ROW, TCP_ESTATS_TYPE, PUCHAR, ULONG, ULONG, ULONG);",
        "typedef BOOL(WINAPI *PFN_MiniDumpWriteDump)(HANDLE, DWORD, HANDLE, MINIDUMP_TYPE, PMINIDUMP_EXCEPTION_INFORMATION, PMINIDUMP_USER_STREAM_INFORMATION, PMINIDUMP_CALLBACK_INFORMATION);",
        "typedef DWORD(WINAPI *PFN_GetFileVersionInfoSizeW)(LPCWSTR, LPDWORD);",
        "typedef BOOL(WINAPI *PFN_GetFileVersionInfoW)(LPCWSTR, DWORD, DWORD, LPVOID);",
        "typedef BOOL(WINAPI *PFN_VerQueryValueW)(LPCVOID, LPCWSTR, LPVOID *, PUINT);",
        "typedef PDH_STATUS(WINAPI *PFN_PdhOpenQueryW)(LPCWSTR, DWORD_PTR, PDH_HQUERY *);",
        "typedef PDH_STATUS(WINAPI *PFN_PdhAddEnglishCounterW)(PDH_HQUERY, LPCWSTR, DWORD_PTR, PDH_HCOUNTER *);",
        "typedef PDH_STATUS(WINAPI *PFN_PdhCollectQueryData)(PDH_HQUERY);",
        "typedef PDH_STATUS(WINAPI *PFN_PdhGetFormattedCounterArrayW)(PDH_HCOUNTER, DWORD, LPDWORD, LPDWORD, PPDH_FMT_COUNTERVALUE_ITEM_W);",
        "typedef PDH_STATUS(WINAPI *PFN_PdhCloseQuery)(PDH_HQUERY);",
        "typedef LONG(WINAPI *PFN_WinVerifyTrust)(HWND, GUID *, LPVOID);",
        "typedef BOOL(WINAPI *PFN_CryptCATAdminAcquireContext)(HCATADMIN *, const GUID *, DWORD);",
        "typedef BOOL(WINAPI *PFN_CryptCATAdminAcquireContext2)(HCATADMIN *, const GUID *, PCWSTR, PCCERT_STRONG_SIGN_PARA, DWORD);",
        "typedef BOOL(WINAPI *PFN_CryptCATAdminCalcHashFromFileHandle)(HANDLE, DWORD *, BYTE *, DWORD);",
        "typedef BOOL(WINAPI *PFN_CryptCATAdminCalcHashFromFileHandle2)(HCATADMIN, HANDLE, DWORD *, BYTE *, DWORD);",
        "typedef HCATINFO(WINAPI *PFN_CryptCATAdminEnumCatalogFromHash)(HCATADMIN, BYTE *, DWORD, DWORD, HCATINFO *);",
        "typedef BOOL(WINAPI *PFN_CryptCATCatalogInfoFromContext)(HCATINFO, CATALOG_INFO *, DWORD);",
        "typedef BOOL(WINAPI *PFN_CryptCATAdminReleaseCatalogContext)(HCATADMIN, HCATINFO, DWORD);",
        "typedef BOOL(WINAPI *PFN_CryptCATAdminReleaseContext)(HCATADMIN, DWORD);",
        "typedef LRESULT(WINAPI *PFN_CallWindowProcW)(WNDPROC, HWND, UINT, WPARAM, LPARAM);",
        "typedef HRESULT(STDAPICALLTYPE *PFN_SetWindowTheme)(HWND, LPCWSTR, LPCWSTR);",
        "typedef HTHEME(STDAPICALLTYPE *PFN_OpenThemeData)(HWND, LPCWSTR);",
        "typedef HRESULT(STDAPICALLTYPE *PFN_CloseThemeData)(HTHEME);",
        "typedef HRESULT(STDAPICALLTYPE *PFN_DrawThemeBackground)(HTHEME, HDC, int, int, LPCRECT, LPCRECT);",
        "typedef int(WINAPI *PFN_SetScrollInfo)(HWND, int, LPCSCROLLINFO, BOOL);",
        "typedef BOOL(WINAPI *PFN_GetScrollInfo)(HWND, int, LPSCROLLINFO);",
        "typedef BOOL(WINAPI *PFN_ShowScrollBar)(HWND, int, BOOL);",
        "typedef BOOL(WINAPI *PFN_EnableScrollBar)(HWND, UINT, UINT);",
        "typedef BOOL(WINAPI *PFN_InsertMenuItemW)(HMENU, UINT, BOOL, LPCMENUITEMINFOW);",
        "typedef BOOL(WINAPI *PFN_SetMenuItemInfoW)(HMENU, UINT, BOOL, LPCMENUITEMINFOW);",
        "typedef BOOL(WINAPI *PFN_GetMenuItemInfoW)(HMENU, UINT, BOOL, LPMENUITEMINFOW);",
        "typedef int(WINAPI *PFN_FrameRect)(HDC, const RECT *, HBRUSH);",
        "typedef HPEN(WINAPI *PFN_CreatePen)(int, int, COLORREF);",
        "typedef BOOL(WINAPI *PFN_MoveToEx)(HDC, int, int, LPPOINT);",
        "typedef BOOL(WINAPI *PFN_LineTo)(HDC, int, int);",
        "typedef BOOL(WINAPI *PFN_RoundRect)(HDC, int, int, int, int, int, int);",
        "typedef BOOL(WINAPI *PFN_ExtTextOutW)(HDC, int, int, UINT, const RECT *, LPCWSTR, UINT, const INT *);",
        "typedef HIMAGELIST(WINAPI *PFN_ImageList_Create)(int, int, UINT, int, int);",
        "typedef BOOL(WINAPI *PFN_ImageList_Destroy)(HIMAGELIST);",
        "typedef int(WINAPI *PFN_ImageList_ReplaceIcon)(HIMAGELIST, int, HICON);",
        "typedef HANDLE(WINAPI *PFN_AddFontMemResourceEx)(PVOID, DWORD, PVOID, DWORD *);",
        "typedef BOOL(WINAPI *PFN_RemoveFontMemResourceEx)(HANDLE);",
        "typedef int(WINAPI *PFN_AddFontResourceExW)(LPCWSTR, DWORD, PVOID);",
        "typedef BOOL(WINAPI *PFN_RemoveFontResourceExW)(LPCWSTR, DWORD, PVOID);",
        "typedef DWORD(WINAPI *PFN_QueryDosDeviceW)(LPCWSTR, LPWSTR, DWORD);",
        "",
        "int main(void) {",
        "    volatile PFN_CloseHandle p1 = &CloseHandle;",
        "    volatile PFN_GetLastError p2 = &GetLastError;",
        "    volatile PFN_GetCurrentProcessId p3 = &GetCurrentProcessId;",
        "    volatile PFN_CreateToolhelp32Snapshot p4 = &CreateToolhelp32Snapshot;",
        "    volatile PFN_FindWindowW p5 = &FindWindowW;",
        "    volatile PFN_GetWindowRect p6 = &GetWindowRect;",
        "    volatile PFN_RegOpenKeyExW p7 = &RegOpenKeyExW;",
        "    volatile PFN_OpenSCManagerW p8 = &OpenSCManagerW;",
        "    volatile PFN_GetOpenFileNameW p9 = &GetOpenFileNameW;",
        "    volatile PFN_CoInitializeEx p10 = &CoInitializeEx;",
        "    volatile PFN_CreateThreadpool p11 = &CreateThreadpool;",
        "    volatile PFN_RegisterClassExW p12 = &RegisterClassExW;",
        "    volatile PFN_ShellExecuteW p13 = &ShellExecuteW;",
        "    volatile PFN_CreateProcessW p14 = &CreateProcessW;",
        "    volatile PFN_OpenClipboard p15 = &OpenClipboard;",
        "    volatile PFN_BitBlt p16 = &BitBlt;",
        "    volatile PFN_FillRect p17 = &FillRect;",
        "    volatile PFN_TextOutW p18 = &TextOutW;",
        "    volatile PFN_connect p19 = &connect;",
        "    volatile PFN_bind p20 = &bind;",
        "    volatile PFN_listen p21 = &listen;",
        "    volatile PFN_accept p22 = &accept;",
        "    volatile PFN_send p23 = &send;",
        "    volatile PFN_recv p24 = &recv;",
        "    volatile PFN_getaddrinfo p25 = &getaddrinfo;",
        "    volatile PFN_GetAddrInfoW p26 = &GetAddrInfoW;",
        "    volatile PFN_DwmExtendFrameIntoClientArea p27 = &DwmExtendFrameIntoClientArea;",
        "    volatile PFN_DwmIsCompositionEnabled p28 = &DwmIsCompositionEnabled;",
        "    volatile PFN_SetLayeredWindowAttributes p29 = &SetLayeredWindowAttributes;",
        "    volatile PFN_D3D11CreateDevice p30 = &D3D11CreateDevice;",
        "    volatile PFN_D3D11CreateDeviceAndSwapChain p31 = &D3D11CreateDeviceAndSwapChain;",
        "    volatile PFN_D3DCompile p32 = &D3DCompile;",
        "    volatile PFN_D3D12CreateDevice p33 = &D3D12CreateDevice;",
        "    volatile PFN_ChoosePixelFormat p34 = &ChoosePixelFormat;",
        "    volatile PFN_SetPixelFormat p35 = &SetPixelFormat;",
        "    volatile PFN_SwapBuffers p36 = &SwapBuffers;",
        "    volatile PFN_wglCreateContext p37 = &wglCreateContext;",
        "    volatile PFN_wglDeleteContext p38 = &wglDeleteContext;",
        "    volatile PFN_wglMakeCurrent p39 = &wglMakeCurrent;",
        "    volatile PFN_glClear p40 = &glClear;",
        "    volatile PFN_glViewport p41 = &glViewport;",
        "    volatile PFN_AvSetMmThreadCharacteristicsW p42 = &AvSetMmThreadCharacteristicsW;",
        "    volatile PFN_CertOpenStore p43 = &CertOpenStore;",
        "    volatile PFN_GetAdaptersAddresses p44 = &GetAdaptersAddresses;",
        "    volatile PFN_ImmGetContext p45 = &ImmGetContext;",
        "    volatile PFN_SHCreateMemStream p46 = &SHCreateMemStream;",
        "    volatile PFN_RemoveWindowSubclass p47 = &RemoveWindowSubclass;",
        "    volatile PFN_SysAllocString p48 = &SysAllocString;",
        "    volatile PFN_timeBeginPeriod p49 = &timeBeginPeriod;",
        "    volatile PFN_MFStartup p50 = &MFStartup;",
        "    volatile PFN_WindowsCreateString p51 = &WindowsCreateString;",
        "    volatile PFN_GetSystemTimes p52 = &GetSystemTimes;",
        "    volatile PFN_GetPriorityClass p53 = &GetPriorityClass;",
        "    volatile PFN_SetPriorityClass p54 = &SetPriorityClass;",
        "    volatile PFN_GetProcessIoCounters p55 = &GetProcessIoCounters;",
        "    volatile PFN_EnumServicesStatusExW p56 = &EnumServicesStatusExW;",
        "    volatile PFN_StartServiceW p57 = &StartServiceW;",
        "    volatile PFN_ControlService p58 = &ControlService;",
        "    volatile PFN_QueryServiceConfigW p59 = &QueryServiceConfigW;",
        "    volatile PFN_QueryServiceConfig2W p60 = &QueryServiceConfig2W;",
        "    volatile PFN_GetExtendedTcpTable p61 = &GetExtendedTcpTable;",
        "    volatile PFN_GetExtendedUdpTable p62 = &GetExtendedUdpTable;",
        "    volatile PFN_LookupAccountSidW p63 = &LookupAccountSidW;",
        "    volatile PFN_GetProcessAffinityMask p64 = &GetProcessAffinityMask;",
        "    volatile PFN_SetProcessAffinityMask p65 = &SetProcessAffinityMask;",
        "    volatile PFN_IsWow64Process2 p66 = &IsWow64Process2;",
        "    volatile PFN_GetThreadTimes p67 = &GetThreadTimes;",
        "    volatile PFN_SHGetFileInfoW p68 = &SHGetFileInfoW;",
        "    volatile PFN_ExtractIconExW p69 = &ExtractIconExW;",
        "    volatile PFN_NtQuerySystemInformation p70 = &NtQuerySystemInformation;",
        "    volatile PFN_NtQueryInformationProcess p71 = &NtQueryInformationProcess;",
        "    volatile PFN_NtQueryObject p72 = &NtQueryObject;",
        "    volatile PFN_NtQueryInformationThread p73 = &NtQueryInformationThread;",
        "    volatile PFN_TerminateThread p74 = &TerminateThread;",
        "    volatile PFN_GetThreadContext p75 = &GetThreadContext;",
        "    volatile PFN_SetThreadContext p76 = &SetThreadContext;",
        "    volatile PFN_GetExitCodeThread p77 = &GetExitCodeThread;",
        "    volatile PFN_GetThreadPriority p78 = &GetThreadPriority;",
        "    volatile PFN_SetThreadPriority p79 = &SetThreadPriority;",
        "    volatile PFN_SetThreadAffinityMask p80 = &SetThreadAffinityMask;",
        "    volatile PFN_GetThreadId p81 = &GetThreadId;",
        "    volatile PFN_IsWow64Process p82 = &IsWow64Process;",
        "    volatile PFN_GetLogicalProcessorInformationEx p83 = &GetLogicalProcessorInformationEx;",
        "    volatile PFN_K32GetPerformanceInfo p84 = &K32GetPerformanceInfo;",
        "    volatile PFN_GetGuiResources p85 = &GetGuiResources;",
        "    volatile PFN_ChangeServiceConfigW p86 = &ChangeServiceConfigW;",
        "    volatile PFN_ChangeServiceConfig2W p87 = &ChangeServiceConfig2W;",
        "    volatile PFN_DeleteService p88 = &DeleteService;",
        "    volatile PFN_EnumDependentServicesW p89 = &EnumDependentServicesW;",
        "    volatile PFN_QueryServiceStatusEx p90 = &QueryServiceStatusEx;",
        "    volatile PFN_LookupPrivilegeNameW p91 = &LookupPrivilegeNameW;",
        "    volatile PFN_GetSidSubAuthority p92 = &GetSidSubAuthority;",
        "    volatile PFN_GetSidSubAuthorityCount p93 = &GetSidSubAuthorityCount;",
        "    volatile PFN_SetTcpEntry p94 = &SetTcpEntry;",
        "    volatile PFN_GetIfTable2 p95 = &GetIfTable2;",
        "    volatile PFN_FreeMibTable p96 = &FreeMibTable;",
        "    volatile PFN_GetPerTcpConnectionEStats p97 = &GetPerTcpConnectionEStats;",
        "    volatile PFN_SetPerTcpConnectionEStats p98 = &SetPerTcpConnectionEStats;",
        "    volatile PFN_GetPerTcp6ConnectionEStats p99 = &GetPerTcp6ConnectionEStats;",
        "    volatile PFN_SetPerTcp6ConnectionEStats p100 = &SetPerTcp6ConnectionEStats;",
        "    volatile PFN_MiniDumpWriteDump p101 = &MiniDumpWriteDump;",
        "    volatile PFN_GetFileVersionInfoSizeW p102 = &GetFileVersionInfoSizeW;",
        "    volatile PFN_GetFileVersionInfoW p103 = &GetFileVersionInfoW;",
        "    volatile PFN_VerQueryValueW p104 = &VerQueryValueW;",
        "    volatile PFN_PdhOpenQueryW p105 = &PdhOpenQueryW;",
        "    volatile PFN_PdhAddEnglishCounterW p106 = &PdhAddEnglishCounterW;",
        "    volatile PFN_PdhCollectQueryData p107 = &PdhCollectQueryData;",
        "    volatile PFN_PdhGetFormattedCounterArrayW p108 = &PdhGetFormattedCounterArrayW;",
        "    volatile PFN_PdhCloseQuery p109 = &PdhCloseQuery;",
        "    volatile PFN_WinVerifyTrust p110 = &WinVerifyTrust;",
        "    volatile PFN_CryptCATAdminAcquireContext p111 = &CryptCATAdminAcquireContext;",
        "    volatile PFN_CryptCATAdminAcquireContext2 p112 = &CryptCATAdminAcquireContext2;",
        "    volatile PFN_CryptCATAdminCalcHashFromFileHandle p113 = &CryptCATAdminCalcHashFromFileHandle;",
        "    volatile PFN_CryptCATAdminCalcHashFromFileHandle2 p114 = &CryptCATAdminCalcHashFromFileHandle2;",
        "    volatile PFN_CryptCATAdminEnumCatalogFromHash p115 = &CryptCATAdminEnumCatalogFromHash;",
        "    volatile PFN_CryptCATCatalogInfoFromContext p116 = &CryptCATCatalogInfoFromContext;",
        "    volatile PFN_CryptCATAdminReleaseCatalogContext p117 = &CryptCATAdminReleaseCatalogContext;",
        "    volatile PFN_CryptCATAdminReleaseContext p118 = &CryptCATAdminReleaseContext;",
        "    volatile PFN_CallWindowProcW p119 = &CallWindowProcW;",
        "    volatile PFN_SetWindowTheme p120 = &SetWindowTheme;",
        "    volatile PFN_OpenThemeData p121 = &OpenThemeData;",
        "    volatile PFN_CloseThemeData p122 = &CloseThemeData;",
        "    volatile PFN_DrawThemeBackground p123 = &DrawThemeBackground;",
        "    volatile PFN_SetScrollInfo p124 = &SetScrollInfo;",
        "    volatile PFN_GetScrollInfo p125 = &GetScrollInfo;",
        "    volatile PFN_ShowScrollBar p126 = &ShowScrollBar;",
        "    volatile PFN_EnableScrollBar p127 = &EnableScrollBar;",
        "    volatile PFN_InsertMenuItemW p128 = &InsertMenuItemW;",
        "    volatile PFN_SetMenuItemInfoW p129 = &SetMenuItemInfoW;",
        "    volatile PFN_GetMenuItemInfoW p130 = &GetMenuItemInfoW;",
        "    volatile PFN_FrameRect p131 = &FrameRect;",
        "    volatile PFN_CreatePen p132 = &CreatePen;",
        "    volatile PFN_MoveToEx p133 = &MoveToEx;",
        "    volatile PFN_LineTo p134 = &LineTo;",
        "    volatile PFN_RoundRect p135 = &RoundRect;",
        "    volatile PFN_ExtTextOutW p136 = &ExtTextOutW;",
        "    volatile PFN_ImageList_Create p137 = &ImageList_Create;",
        "    volatile PFN_ImageList_Destroy p138 = &ImageList_Destroy;",
        "    volatile PFN_ImageList_ReplaceIcon p139 = &ImageList_ReplaceIcon;",
        "    volatile PFN_AddFontMemResourceEx p140 = &AddFontMemResourceEx;",
        "    volatile PFN_RemoveFontMemResourceEx p141 = &RemoveFontMemResourceEx;",
        "    volatile PFN_AddFontResourceExW p142 = &AddFontResourceExW;",
        "    volatile PFN_RemoveFontResourceExW p143 = &RemoveFontResourceExW;",
        "    volatile PFN_QueryDosDeviceW p144 = &QueryDosDeviceW;",
        "    if (!p1 || !p2 || !p3 || !p4 || !p5 || !p6 || !p7 || !p8 || !p9 || !p10 || !p11 || !p12 || !p13 || !p14 || !p15 || !p16 || !p17 || !p18 || !p19 || !p20 || !p21 || !p22 || !p23 || !p24 || !p25 || !p26 || !p27 || !p28 || !p29 || !p30 || !p31 || !p32 || !p33 || !p34 || !p35 || !p36 || !p37 || !p38 || !p39 || !p40 || !p41 || !p42 || !p43 || !p44 || !p45 || !p46 || !p47 || !p48 || !p49 || !p50 || !p51 || !p52 || !p53 || !p54 || !p55 || !p56 || !p57 || !p58 || !p59 || !p60 || !p61 || !p62 || !p63 || !p64 || !p65 || !p66 || !p67 || !p68 || !p69 || !p70 || !p71 || !p72 || !p73 || !p74 || !p75 || !p76 || !p77 || !p78 || !p79 || !p80 || !p81 || !p82 || !p83 || !p84 || !p85 || !p86 || !p87 || !p88 || !p89 || !p90 || !p91 || !p92 || !p93 || !p94 || !p95 || !p96 || !p97 || !p98 || !p99 || !p100 || !p101 || !p102 || !p103 || !p104 || !p105 || !p106 || !p107 || !p108 || !p109 || !p110 || !p111 || !p112 || !p113 || !p114 || !p115 || !p116 || !p117 || !p118 || !p119 || !p120 || !p121 || !p122 || !p123 || !p124 || !p125 || !p126 || !p127 || !p128 || !p129 || !p130 || !p131 || !p132 || !p133 || !p134 || !p135 || !p136 || !p137 || !p138 || !p139 || !p140 || !p141 || !p142 || !p143 || !p144) {",
        "        return 1;",
        "    }",
        "    if (wcscmp(WC_LISTVIEWW, L\"SysListView32\") != 0 || wcscmp(WC_HEADERW, L\"SysHeader32\") != 0 || wcscmp(WC_TABCONTROLW, L\"SysTabControl32\") != 0 || wcscmp(STATUSCLASSNAMEW, L\"msctls_statusbar32\") != 0) {",
        "        return 6;",
        "    }",
        "    if ((uintptr_t)IDC_ARROW != 32512U || (uintptr_t)IDC_HAND != 32649U || (uintptr_t)IDC_SIZEWE != 32644U || (uintptr_t)IDC_SIZENS != 32645U) {",
        "        return 5;",
        "    }",
    ])
    sdk_guids = {
        "IUnknown": "IID_IUnknown",
        "IFileDialog": "IID_IFileDialog",
        "IFileOpenDialog": "IID_IFileOpenDialog",
        "IFileSaveDialog": "IID_IFileSaveDialog",
        "IShellItem": "IID_IShellItem",
        "IFileDialogEvents": "IID_IFileDialogEvents",
    }
    guid_checks = 0
    guid_sdk_sym_overrides = {"CLSID_WICImagingFactory": "CLSID_WICImagingFactory1"}
    for c in consts:
        if c.blood_type == "windows_core.Guid":
            sdk_c_sym = guid_sdk_sym_overrides.get(c.c_name, c.c_name)
            lines.append(f"    const GUID cg_{c.c_name} = {c.c_value_expr};")
            lines.append(f"    if (memcmp(&cg_{c.c_name}, &{sdk_c_sym}, sizeof(GUID)) != 0) {{ return 4; }}")
            guid_checks += 1
    for iface in com_ifaces:
        sdk_sym = sdk_guids.get(iface.c_name)
        if sdk_sym:
            lines.append(f"    const GUID g_{iface.c_name} = {format_c_guid(iface.guid_str)};")
            lines.append(f"    if (memcmp(&g_{iface.c_name}, &{sdk_sym}, sizeof(GUID)) != 0) {{ return 2; }}")
            guid_checks += 1
    for cls in com_classes:
        if cls.c_name == "FileOpenDialog":
            lines.append(f"    const GUID c_{cls.c_name} = {format_c_guid(cls.guid_str)};")
            lines.append(f"    if (memcmp(&c_{cls.c_name}, &CLSID_FileOpenDialog, sizeof(GUID)) != 0) {{ return 3; }}")
            guid_checks += 1
        elif cls.c_name == "FileSaveDialog":
            lines.append(f"    const GUID c_{cls.c_name} = {format_c_guid(cls.guid_str)};")
            lines.append(f"    if (memcmp(&c_{cls.c_name}, &CLSID_FileSaveDialog, sizeof(GUID)) != 0) {{ return 3; }}")
            guid_checks += 1
    lines.extend([
        f'    printf("ok: verified {len(structs)} structs, {len(consts)} constants, {vtbl_checks} COM vtbl slots, {guid_checks} GUIDs, and 144 DLL exports against Windows SDK\\n");',
        "    return 0;",
        "}",
        "",
    ])
    return "\n".join(lines)


def render_sys_package_blood(functions: list[FunctionSpec], has_com: bool) -> str:
    symbols = sorted({fn.c_name for fn in functions})
    if has_com:
        symbols.append("@indirect")
    libs = sorted({resolve_dll_link_lib(fn.dll_import) for fn in functions})
    lines = [
        "/// Raw Win32 API FFI bindings for Blood, generated from microsoft/win32metadata.",
        "Package {",
        '    name: "windows_sys"',
        '    version: "0.1.0"',
        "    caps: []",
        "    deps: [",
        '        Dep { name: "windows_core" }',
        "    ]",
        "    ffi: Ffi {",
        "        symbols: [",
    ]
    for sym in symbols:
        lines.append(f'            "{sym}",')
    lines.extend([
        "        ]",
        "        windows: Link {",
        f'            libs: [{", ".join(json.dumps(lib) for lib in libs)}]',
        "        }",
        "    }",
        "}",
        "",
    ])
    return "\n".join(lines)


def render_domain_package_blood(
    domain: str,
    functions: list[FunctionSpec],
    has_com: bool,
    deps: list[str],
    delayload_dlls: list[str],
) -> str:
    pkg_name = f"windows_sys_{domain}"
    desc = DOMAIN_DESCRIPTIONS[domain]
    symbols = sorted({fn.c_name for fn in functions})
    if has_com:
        symbols.append("@indirect")
    libs = sorted({resolve_dll_link_lib(fn.dll_import) for fn in functions})
    lines = [
        f"/// {desc}",
        "Package {",
        f'    name: "{pkg_name}"',
        '    version: "0.1.0"',
        "    caps: []",
        "    deps: [",
    ]
    for dep in deps:
        if dep.startswith("windows_sys_"):
            lines.append(f'        Dep {{ name: "{dep}", allow_ffi: true }}')
        else:
            lines.append(f'        Dep {{ name: "{dep}" }}')
    lines.extend([
        "    ]",
        "    ffi: Ffi {",
        "        symbols: [",
    ])
    for sym in symbols:
        lines.append(f'            "{sym}",')
    lines.extend([
        "        ]",
        "        windows: Link {",
        f'            libs: [{", ".join(json.dumps(lib) for lib in libs)}]',
    ])
    if delayload_dlls:
        ld_flags = [f"-Wl,/DELAYLOAD:{dll}" for dll in delayload_dlls]
        lines.append(f'            ld_flags: [{", ".join(json.dumps(f) for f in ld_flags)}]')
    lines.extend([
        "        }",
        "    }",
        "}",
        "",
    ])
    return "\n".join(lines)


def render_domain_readme(
    domain: str,
    module_keys: list[str],
    libs: list[str],
    fn_count: int,
    struct_count: int,
    com_count: int,
    deps: list[str],
    delayload_dlls: list[str],
) -> str:
    pkg_name = f"windows_sys_{domain}"
    desc = DOMAIN_DESCRIPTIONS[domain]
    lines = [
        f"# `{pkg_name}`",
        "",
        "<!-- DO NOT EDIT: generated by packages/tools/bindgen/gen_win32.py -->",
        "",
        desc,
        "",
        "## Summary",
        "",
        f"- **Modules**: {len(module_keys)}",
        f"- **Functions**: {fn_count}",
        f"- **Structs**: {struct_count}",
        f"- **COM interfaces**: {com_count}",
        f"- **Dependencies**: {', '.join(f'`{d}`' for d in deps)}",
        f"- **Linked import libraries ({len(libs)})**: {', '.join(f'`{lib}`' for lib in libs)}",
    ]
    if delayload_dlls:
        lines.append(
            f"- **Delay-loaded DLLs**: {', '.join(f'`{dll}`' for dll in delayload_dlls)}"
        )
    lines.extend([
        "",
        "## Modules",
        "",
    ])
    for mod_key in sorted(module_keys):
        lines.append(f"- `{mod_key}`")
    lines.append("")
    return "\n".join(lines)


def build_all_outputs(manifest: dict[str, Any]) -> dict[pathlib.Path, str]:
    _AUTO_HANDLES.clear()
    arch = manifest["metadata"]["arch"]
    commit, version = read_submodule_provenance()
    global_types, per_api = load_global_index(manifest)
    outputs: dict[pathlib.Path, str] = {}
    all_structs: list[StructSpec] = []
    all_consts: list[ConstSpec] = []
    all_functions: list[FunctionSpec] = []
    all_com_ifaces: list[ComInterfaceSpec] = []
    all_com_classes: list[ComClassSpec] = []
    extra_headers: list[str] = []

    ns_to_domain: dict[str, str] = {
        cfg["namespace"]: classify_module_domain(mod_key)
        for mod_key, cfg in manifest["modules"].items()
    }
    domain_data: dict[str, dict[str, Any]] = {
        d: {"modules": [], "functions": [], "structs": [], "com_ifaces": []}
        for d in DOMAIN_NAMES
    }

    for mod_key, cfg in manifest["modules"].items():
        api_index = per_api[cfg["api"]]
        extra_headers.extend(cfg.get("c_headers", []))
        content, structs, consts, fn_specs, com_ifaces, com_classes = render_namespace_module(
            cfg, api_index, global_types, commit, version, arch
        )
        outputs[ROOT / cfg["output"]] = content
        all_structs.extend(structs)
        all_consts.extend(consts)
        all_functions.extend(fn_specs)
        all_com_ifaces.extend(com_ifaces)
        all_com_classes.extend(com_classes)

        domain = classify_module_domain(mod_key)
        dom_rel_out = cfg["output"].replace("packages/libs/sys/", f"packages/libs/sys_{domain}/", 1)
        outputs[ROOT / dom_rel_out] = rewrite_windows_sys_namespace(content, domain, ns_to_domain)
        dd = domain_data[domain]
        dd["modules"].append(mod_key)
        dd["functions"].extend(fn_specs)
        dd["structs"].extend(structs)
        dd["com_ifaces"].extend(com_ifaces)

    if _AUTO_HANDLES:
        outputs[CORE_HANDLES_GEN_PATH] = render_handles_gen_blood(_AUTO_HANDLES, commit, version, arch)
    outputs[SYS_DLLS_PATH] = render_dlls_blood(all_functions, all_com_ifaces, commit, version, arch)
    outputs[SYS_PKG_PATH] = render_sys_package_blood(all_functions, bool(all_com_ifaces))
    outputs[LAYOUT_TESTS_PATH] = render_layout_tests(all_structs, _AUTO_HANDLES)
    outputs[ABI_CHECK_PATH] = render_abi_check_c(
        all_structs, all_consts, all_com_ifaces, all_com_classes, extra_headers
    )

    for domain in DOMAIN_NAMES:
        dd = domain_data[domain]
        dom_dir = ROOT / "packages" / "libs" / f"sys_{domain}"
        deps = DOMAIN_DEPS[domain]
        delayload = DOMAIN_DELAYLOAD_DLLS.get(domain, [])
        dom_fns: list[FunctionSpec] = dd["functions"]
        dom_com: list[ComInterfaceSpec] = dd["com_ifaces"]
        dom_libs = sorted({resolve_dll_link_lib(fn.dll_import) for fn in dom_fns})

        dlls_text = render_dlls_blood(
            dom_fns,
            dom_com,
            commit,
            version,
            arch,
            namespace=f"windows_sys_{domain}",
            include_rtl_get_version=False,
        )
        outputs[dom_dir / "src" / "dlls.blood"] = rewrite_windows_sys_namespace(dlls_text, domain, ns_to_domain)
        outputs[dom_dir / "package.blood"] = render_domain_package_blood(
            domain, dom_fns, bool(dom_com), deps, delayload
        )
        outputs[dom_dir / "readme.md"] = render_domain_readme(
            domain,
            dd["modules"],
            dom_libs,
            len(dom_fns),
            len(dd["structs"]),
            len(dom_com),
            deps,
            delayload,
        )
    return outputs


def cmd_generate(manifest: dict[str, Any]) -> int:
    outputs = build_all_outputs(manifest)
    written = 0
    for path, content in outputs.items():
        if path.exists():
            actual = path.read_text(encoding="utf-8").replace("\r\n", "\n")
            if actual == content:
                continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
        written += 1
        print(f"wrote {path.relative_to(ROOT)} ({len(content)} bytes)")
    if written == 0:
        print(f"ok: all {len(outputs)} generated files are already up to date")
    return 0


def cmd_check(manifest: dict[str, Any]) -> int:
    outputs = build_all_outputs(manifest)
    drift: list[str] = []
    for path, expected in outputs.items():
        if not path.exists():
            drift.append(f"missing: {path.relative_to(ROOT)}")
            continue
        actual = path.read_text(encoding="utf-8").replace("\r\n", "\n")
        if actual != expected:
            drift.append(f"out of date: {path.relative_to(ROOT)}")
    if drift:
        for line in drift:
            print(line, file=sys.stderr)
        return 1
    print(f"ok: {len(outputs)} generated files are up to date")
    return 0


def _search_symbol_in_win32json(
    raw_spec: str,
    kind_filter: str,
    arch: str,
) -> list[dict[str, Any]]:
    if "::" in raw_spec:
        ns_filter, sym_name = raw_spec.split("::", 1)
    else:
        ns_filter, sym_name = None, raw_spec

    hits: list[dict[str, Any]] = []
    for path in sorted(WIN32JSON_API_DIR.glob("*.json")):
        mod_key = f"Win32.{path.stem}"
        if ns_filter and mod_key != ns_filter and path.stem != ns_filter:
            continue
        doc = json.loads(path.read_text(encoding="utf-8"))
        if kind_filter in ("auto", "function"):
            for fn in doc.get("Functions", []):
                archs = fn.get("Architectures") or []
                if fn["Name"] == sym_name and (not archs or arch in archs):
                    hits.append({
                        "kind": "function",
                        "name": sym_name,
                        "api": path.name,
                        "mod_key": mod_key,
                        "entry": fn,
                    })
        if kind_filter in ("auto", "struct"):
            for t in doc.get("Types", []):
                archs = t.get("Architectures") or []
                if t["Name"] == sym_name and t.get("Kind") == "Struct" and (not archs or arch in archs):
                    hits.append({
                        "kind": "struct",
                        "name": sym_name,
                        "api": path.name,
                        "mod_key": mod_key,
                        "entry": t,
                    })
        if kind_filter in ("auto", "constant"):
            for c in doc.get("Constants", []):
                if c["Name"] == sym_name:
                    hits.append({
                        "kind": "constant",
                        "name": sym_name,
                        "api": path.name,
                        "mod_key": mod_key,
                        "entry": c,
                    })
        if kind_filter in ("auto", "enum"):
            for t in doc.get("Types", []):
                if t.get("Kind") == "Enum":
                    for v in t.get("Values", []):
                        if v["Name"] == sym_name:
                            hits.append({
                                "kind": "enum_value",
                                "name": sym_name,
                                "enum_name": t["Name"],
                                "api": path.name,
                                "mod_key": mod_key,
                                "entry": v,
                            })
    return hits


def _ensure_manifest_module(manifest: dict[str, Any], mod_key: str, api_file: str) -> dict[str, Any]:
    modules = manifest["modules"]
    if mod_key not in modules:
        ns, out = api_filename_to_namespace_and_output(api_file)
        modules[mod_key] = {
            "namespace": ns,
            "output": out,
            "api": api_file,
            "structs": [],
            "constants": [],
            "enum_values": {},
            "functions": [],
        }
        manifest["modules"] = dict(sorted(modules.items()))
    return manifest["modules"][mod_key]


def _collect_same_ns_structs_for_entry(
    entry: dict[str, Any],
    api_types: dict[str, Any],
    out: list[str],
    seen: set[str],
) -> None:
    def _walk(node: dict[str, Any] | None) -> None:
        if not node:
            return
        if node.get("Kind") in ("PointerTo", "LPArray", "Array"):
            _walk(node.get("Child"))
            return
        if node.get("Kind") == "ApiRef":
            rn = node.get("Name", "")
            td = api_types.get(rn)
            if not td or td.get("Kind") != "Struct" or rn in seen:
                return
            if any(
                (f.get("Type") or {}).get("Kind") == "ApiRef"
                and (api_types.get(f["Type"]["Name"]) or {}).get("Kind") == "Union"
                for f in td.get("Fields", [])
            ):
                return
            seen.add(rn)
            out.append(rn)
            for f in td.get("Fields", []):
                _walk(f.get("Type"))

    for param in entry.get("Params", []):
        _walk(param.get("Type"))
    for field in entry.get("Fields", []):
        _walk(field.get("Type"))


def cmd_add(
    manifest: dict[str, Any],
    symbols: list[str],
    kind_filter: str = "auto",
    with_structs: bool = False,
    no_generate: bool = False,
    dry_run: bool = False,
) -> int:
    arch = manifest["metadata"]["arch"]
    updated = json.loads(json.dumps(manifest))
    planned_changes: list[str] = []
    api_types_cache: dict[str, dict[str, Any]] = {}

    for raw_spec in symbols:
        hits = _search_symbol_in_win32json(raw_spec, kind_filter, arch)
        if not hits:
            print(f"error: symbol not found in win32json: {raw_spec}", file=sys.stderr)
            return 1
        unique_keys = {(h["mod_key"], h["kind"], h.get("enum_name")) for h in hits}
        if len(unique_keys) > 1:
            choices = ", ".join(f"{h['mod_key']}::{h['name']} ({h['kind']})" for h in hits)
            print(f"error: ambiguous symbol {raw_spec}: {choices}", file=sys.stderr)
            return 1
        hit = hits[0]
        mod_cfg = _ensure_manifest_module(updated, hit["mod_key"], hit["api"])
        kind = hit["kind"]
        name = hit["name"]

        if kind == "function":
            fns = mod_cfg.setdefault("functions", [])
            if name not in fns:
                fns.append(name)
                planned_changes.append(f"+ {hit['mod_key']} function {name} ({hit['entry']['DllImport']})")
        elif kind == "struct":
            structs = mod_cfg.setdefault("structs", [])
            if name not in structs:
                structs.append(name)
                planned_changes.append(f"+ {hit['mod_key']} struct {name}")
        elif kind == "constant":
            consts = mod_cfg.setdefault("constants", [])
            if name not in consts:
                consts.append(name)
                planned_changes.append(f"+ {hit['mod_key']} constant {name}")
        elif kind == "enum_value":
            enum_map = mod_cfg.setdefault("enum_values", {})
            vals = enum_map.setdefault(hit["enum_name"], [])
            if name not in vals:
                vals.append(name)
                planned_changes.append(f"+ {hit['mod_key']} enum {hit['enum_name']}.{name}")

        if with_structs and kind in ("function", "struct"):
            api_file = hit["api"]
            if api_file not in api_types_cache:
                doc = json.loads((WIN32JSON_API_DIR / api_file).read_text(encoding="utf-8"))
                api_types_cache[api_file] = {t["Name"]: t for t in doc.get("Types", [])}
            extra_structs: list[str] = []
            seen = set(mod_cfg.get("structs", []))
            _collect_same_ns_structs_for_entry(hit["entry"], api_types_cache[api_file], extra_structs, seen)
            for s_name in extra_structs:
                mod_cfg.setdefault("structs", []).append(s_name)
                planned_changes.append(f"+ {hit['mod_key']} struct {s_name} (--with-structs)")

    if not planned_changes:
        print("ok: all requested symbols are already present in manifest.json")
        return 0
    for line in planned_changes:
        print(line)
    if dry_run:
        print("dry-run: manifest.json and generated files were not modified")
        return 0
    MANIFEST_PATH.write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"updated {MANIFEST_PATH.relative_to(ROOT)}")
    if no_generate:
        return 0
    return cmd_generate(updated)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="windows_sys Blood code generator")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("generate", help="Generate all windows_sys files and abi_check.c")
    sub.add_parser("check", help="Verify generated files match manifest.json")
    add_parser = sub.add_parser("add", help="Lookup Win32 symbols in win32json and add them to manifest.json")
    add_parser.add_argument("symbols", nargs="+", help="Bare name (Beep) or qualified (Win32.System.RemoteDesktop::WTSQuerySessionInformationW)")
    add_parser.add_argument("--kind", choices=["auto", "function", "struct", "constant", "enum"], default="auto")
    add_parser.add_argument("--with-structs", action="store_true", help="Also add same-namespace non-union structs referenced by the symbol")
    add_parser.add_argument("--no-generate", action="store_true", help="Update manifest.json without running generate")
    add_parser.add_argument("--dry-run", action="store_true", help="Show planned manifest changes without writing files")
    args = parser.parse_args(argv)
    manifest = load_manifest()
    if args.command == "generate":
        return cmd_generate(manifest)
    if args.command == "check":
        return cmd_check(manifest)
    return cmd_add(
        manifest,
        args.symbols,
        kind_filter=args.kind,
        with_structs=args.with_structs,
        no_generate=args.no_generate,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    raise SystemExit(main())
