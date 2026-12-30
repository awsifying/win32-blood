# windows_core

Shared Win32/COM core types for Blood (handles, `BOOL`/`BOOLEAN`, and `GUID`). Re-uses [`windows_result`](../result/readme.md) for errors/`HRESULT` and [`windows_strings`](../strings/readme.md) for UTF-16 strings.

## Setup

```blood
Package {
    name: "my_app"
    entry: "my_app.main"
    deps: [
        Dep { name: "windows_core", source: .Path { path: "../win32-blood/packages/libs/core" } }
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
| [`src/handle.blood`](src/handle.blood) | `INVALID_HANDLE_VALUE`, `INVALID_SOCKET`, and 22 distinct `@repr(transparent)` handles: `Handle`, `Hwnd`, `Hinstance`, `Hicon`, `Hcursor`, `Hbrush`, `Hdc`, `Hmenu`, `Hgdiobj`, `Hkey`, `ScHandle`, `ServiceStatusHandle`, `PtpPool`, `PtpWork`, `Socket`, `Hbitmap`, `FindFileHandle`, `Hglrc`, `BcryptAlgHandle`, `BcryptHashHandle`, `BcryptKeyHandle`, `DpiAwarenessContext`. |
| [`src/bool.blood`](src/bool.blood) | `BOOL` (`i32`) helpers (`FALSE`, `TRUE`, `is_true`, `to_bool_i32`) and 1-byte `Boolean`. |
| [`src/guid.blood`](src/guid.blood) | `@repr(C)` `Guid` (`zero`, `from_parts`, `std.Show`). |
| [`src/com.blood`](src/com.blood) | `IID_IUNKNOWN`, `IUnknown`, `ComUnknown` (`@indirect` vtable dispatch), and `vtable_slot`. |
| [`src/com_server.blood`](src/com_server.blood) | Blood-authored COM server vtables (`IUnknownVtbl`, `FileDialogEventsVtbl`), `@c_fn` `QueryInterface`/`AddRef`/`Release` with atomic refcounting, `create_com_object`, and `create_file_dialog_events`. |
