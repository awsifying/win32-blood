# windows_result

Win32 error handling and `HRESULT` status helpers for Blood. Zero external or FFI dependencies.

## Setup

```blood
Package {
    name: "my_app"
    entry: "my_app.main"
    deps: [
        Dep { name: "windows_result", source: .Path { path: "../win32-blood/packages/libs/result" } }
    ]
}
```

## Example

```blood
let err: windows_result.Error = windows_result.Error {
    code: windows_result.ERROR_ACCESS_DENIED,
    api: "OpenProcess",
}
assert err.is_access_denied()

let hr: windows_result.Hresult = err.hresult()
assert hr.is_err()
assert hr.raw() == windows_result.E_ACCESSDENIED
```

## Modules

| File | Contents |
| --- | --- |
| [`src/hresult.blood`](src/hresult.blood) | `Hresult` (`@repr(transparent)` over `i32`), `S_OK`/`S_FALSE`/`E_*` constants, `succeeded`, `failed`, `from_win32`, `facility`, `code`, `hresult_name`, `std.Show`. |
| [`src/error.blood`](src/error.blood) | `ERROR_*`/`WAIT_*` constants, `Error` (`std.Show`, `.name()`, `.hresult()`, predicates), and `error_name(u32)`. |
