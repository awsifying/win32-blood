# windows_link

Runtime dynamic DLL loading and procedure address resolution for Blood (`LoadLibraryW`, `GetModuleHandleW`, `FreeLibrary`, `GetProcAddress`).

## Setup

```blood
Package {
    name: "my_app"
    entry: "my_app.main"
    deps: [
        Dep { name: "windows_result", source: .Path { path: "../win32-blood/packages/libs/result" } },
        Dep { name: "windows_strings", source: .Path { path: "../win32-blood/packages/libs/strings" } },
        Dep { name: "windows_link", source: .Path { path: "../win32-blood/packages/libs/link" }, allow_ffi: true }
    ]
}
```

## Example

```blood
provide { windows_link.LinkLoader } {
    let addr: u64 = windows_link.resolve("kernel32.dll", "GetCurrentProcessId")?
    assert addr != 0

    let lib: windows_link.Library = windows_link.Library.load("kernel32.dll")?
    let sym: u64 = lib.symbol("GetTickCount64")?
    assert sym != 0
    windows_link.Library.close(move lib)?
}
```

## API

| Symbol | Purpose |
| --- | --- |
| `LinkLoader` | `shareable extern service` wrapping `KERNEL32.dll` loader exports. |
| `Library.load(dll_name)` | Loads a DLL with `LoadLibraryW` (owning; release with `Library.close(move lib)`). |
| `Library.loaded(dll_name)` | Looks up an already-loaded module with `GetModuleHandleW` (non-owning). |
| `Library.symbol(proc_name)` | Resolves an exported function address with `GetProcAddress`. |
| `resolve(dll_name, proc_name)` | Convenience helper combining `Library.loaded` and `Library.symbol`. |
