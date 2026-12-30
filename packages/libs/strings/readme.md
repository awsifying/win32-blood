# windows_strings

Windows string types, UTF-8 ↔ UTF-16LE conversions, and distinct string pointer wrappers for Blood. Zero external or FFI dependencies.

## Setup

```blood
Package {
    name: "my_app"
    entry: "my_app.main"
    deps: [
        Dep { name: "windows_strings", source: .Path { path: "../win32-blood/packages/libs/strings" } }
    ]
}
```

## Example

```blood
let w: windows_strings.WideString = windows_strings.WideString.from_str_checked("kernel32.dll")?
assert !w.is_empty()
assert w.to_str()? == "kernel32.dll"

let p: windows_strings.Pcwstr = windows_strings.Pcwstr.null()
assert p.is_null()
```

## Modules

| File | Contents |
| --- | --- |
| [`src/wide.blood`](src/wide.blood) | Pure UTF-8 ↔ UTF-16LE codec (`encode`, `encode_no_nul`, `encode_checked`, `len_nul`, `decode`, `decode_nul`, `decode_lossy`, `decode_nul_lossy`). |
| [`src/wide_string.blood`](src/wide_string.blood) | Owned NUL-terminated `WideString`. |
| [`src/pointers.blood`](src/pointers.blood) | Distinct `@repr(transparent)` raw string pointers: `Pcwstr`, `Pwstr`, `Pcstr`, `Pstr`. |
