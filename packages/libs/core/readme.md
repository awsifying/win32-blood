# windows_core

Pure-Blood Win32/COM core types: errors (`Error`, `Hresult`), UTF-16 string helpers (`wide`, `WideString`), typed handles, `BOOL`/`Boolean`, `GUID`, and the `IUnknown` pointer wrapper.

Contains zero `extern` declarations and requires no `allow_ffi` flag. For live COM vtable dispatch use `windows_sys.ComVtbl`; for Blood-authored COM servers (`ComServerShim`) use `windows_com_server`.

## Setup

```sh
blood pkg add github:awsifying/win32-blood@v0.5.1 --name windows_core --path packages/libs/core
```

```blood
Package {
    name: "my_app"
    entry: "my_app.main"
    deps: [
        Dep { name: "windows_core" }
    ]
}
```

## Example

```blood
let h: windows_core.Handle = windows_core.Handle.invalid()
assert h.is_invalid()
assert !h.is_valid()

let g: windows_core.Guid = windows_core.Guid.from_parts(
    0x12345678,
    0x1234,
    0x5678,
    [0x9A, 0xBC, 0xDE, 0xF0, 0x11, 0x22, 0x33, 0x44],
)
assert "$g" == "12345678-1234-5678-9abc-def011223344"
```

## Modules

| File | Contents |
| --- | --- |
| [`src/error.blood`](src/error.blood) | `Error`, `ERROR_*` / `WAIT_*` constants, `error_name`. |
| [`src/hresult.blood`](src/hresult.blood) | `Hresult`, `S_*` / `E_*` constants, `succeeded`, `failed`, `hresult_name`. |
| [`src/wide.blood`](src/wide.blood) | `wide.*` UTF-8/UTF-16LE codec helpers (`encode`, `encode_checked`, `decode_nul`, `decode_nul_lossy`). |
| [`src/wide_string.blood`](src/wide_string.blood) | Owned NUL-terminated UTF-16LE `WideString`. |
| [`src/handle.blood`](src/handle.blood) | `INVALID_HANDLE_VALUE`, `INVALID_SOCKET`, and 35 distinct `@repr(transparent)` handles (`Handle`, `Hwnd`, `Hinstance`, `Hicon`, `Hcursor`, `Hbrush`, `Hdc`, `Hmenu`, `Hgdiobj`, `Hkey`, `ScHandle`, `ServiceStatusHandle`, `PtpPool`, `PtpWork`, `Socket`, `Hbitmap`, `FindFileHandle`, `Hglrc`, `BcryptAlgHandle`, `BcryptHashHandle`, `BcryptKeyHandle`, `DpiAwarenessContext`, `Hmonitor`, `Hwineventhook`, `HeapHandle`, `Hpowernotify`, `Hfont`, `Hrgn`, `Hrsrc`, `Hcertstore`, `Hcertchainengine`, `Hdrop`, `Himc`, `Hkl`, `Hstring`), plus generated `src/handles_gen.blood` (`Himagelist`, `Hpen`, `Hwaveout`). |
| [`src/bool.blood`](src/bool.blood) | `BOOL` (`i32`) helpers (`FALSE`, `TRUE`, `is_true`, `to_bool_i32`) and 1-byte `Boolean`. |
| [`src/guid.blood`](src/guid.blood) | `@repr(C)` `Guid` (`zero`, `from_parts`, `std.Show`). |
| [`src/com.blood`](src/com.blood) | `IID_IUNKNOWN` and `IUnknown` (`null`, `from_raw`, `raw`, `is_null`). |
