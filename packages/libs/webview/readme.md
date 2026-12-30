# windows_webview

Edge WebView2 Runtime discovery and dynamic `WebView2Loader.dll` loading for Blood.

## API

- `runtime_version() -> Option<str>`: checks the official EdgeUpdate registry keys:
  - `HKLM\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}` (`pv`)
  - `HKCU\SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}` (`pv`)
- `load_loader(dll_path: str) -> windows_link.Library`: dynamically loads `WebView2Loader.dll` via `windows_link.Library.load`.

## Scope & Metadata Limitation

This package intentionally contains **zero** `ICoreWebView2*` IIDs or vtable indices.
Full `ICoreWebView2*` COM projections require external `Microsoft.Web.WebView2` metadata, which is not included in `vendor/win32json`.
