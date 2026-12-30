# windows_pickers

Windows common file Open/Save dialogs wrapping `comdlg32.dll` (`GetOpenFileNameW`, `GetSaveFileNameW`, `CommDlgExtendedError`).

Uses a tiny zero-dependency C shim ([`pickers_shim.c`](src/native/pickers_shim.c)) to populate `OPENFILENAMEW` with pinned UTF-16 slices.

## API

- `FileFilter { label, pattern }` and `encode_filters(filters)` (double-NUL UTF-16LE filter list)
- `OpenFileDialog`, `SaveFileDialog` (interactive sample: [`win32_sample_pickers`](../../samples/pickers/src/main.blood))
- `ComFileOpenDialog` (modern COM `IFileOpenDialog` via `CoCreateInstance` + `show`/`advise`/`unadvise`)
- `ComFileSaveDialog` (modern COM `IFileSaveDialog` via `CoCreateInstance` + `show`/`advise`/`unadvise`)
- `last_dialog_error()`

## Verification

Pure filter encoding and dialog builder tests run in the Blood VM, and `CommDlgExtendedError` / `OpenFileNameW` layout tests run natively via [`windows_pickers_tests`](../../tests/pickers/tests/pickers_tests.blood).
