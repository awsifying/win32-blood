# windows_pickers

Windows common file Open/Save dialogs wrapping `comdlg32.dll` (`GetOpenFileNameW`, `GetSaveFileNameW`, `CommDlgExtendedError`) and modern COM `IFileOpenDialog` / `IFileSaveDialog`.

Uses a zero-dependency C shim ([`pickers_shim.c`](src/native/pickers_shim.c)) to populate `OPENFILENAMEW` with pinned UTF-16 slices.

## Setup

```sh
blood pkg add github:awsifying/win32-blood@v0.3.0 --name windows_core --path packages/libs/core
blood pkg add github:awsifying/win32-blood@v0.3.0 --name windows_sys --path packages/libs/sys --allow-ffi
blood pkg add github:awsifying/win32-blood@v0.3.0 --name windows_pickers --path packages/libs/pickers --allow-ffi
```

## Trust boundary

Requires `allow_ffi: true` for `comdlg32`, `ole32`, `ComVtbl` indirect calls, and its `pickers_shim.c` native bridge. `windows_com_server` is only a `test_deps` dependency.

## API

- `FileFilter { label, pattern }` and `encode_filters(filters)` (double-NUL UTF-16LE filter list)
- `OpenFileDialog`, `SaveFileDialog` (interactive sample: [`win32_sample_pickers`](../../samples/pickers/src/main.blood))
- `ComFileOpenDialog` (modern COM `IFileOpenDialog` via `CoCreateInstance` + `show`/`advise`/`unadvise`)
- `ComFileSaveDialog` (modern COM `IFileSaveDialog` via `CoCreateInstance` + `show`/`advise`/`unadvise`)
- `last_dialog_error()`

## Verification

Pure filter encoding, dialog builder, `CommDlgExtendedError`, and COM dialog tests live in [`src/pickers_tests.blood`](src/pickers_tests.blood).
