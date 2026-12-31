# windows_window

Win32 window class registration, window creation (`HWND_MESSAGE` and overlapped windows), title/rect helpers, queued `WindowEvent` decoding, and message dispatch (`PeekMessageW` / `TranslateMessage` / `DispatchMessageW`).

Uses a zero-dependency C shim ([`window_shim.c`](src/native/window_shim.c)) to pass pinned UTF-16 class names into `WNDCLASSEXW.lpszClassName` and expose the Blood `@c_fn` `WndProc` callbacks (`custom_wnd_proc_addr`, `app_wnd_proc_addr`, `events_wnd_proc_addr`). Also provides `send_message`, blocking `run_message_loop`, and transparent click-through overlay / DWM helpers (`Window.create_overlay`, `set_layered_alpha`, `set_layered_colorkey`, `extend_frame_into_client_area`, `extend_frame_sheet_of_glass`, `is_dwm_composition_enabled`).

## Setup

```sh
blood pkg add github:awsifying/win32-blood@v0.3.0 --name windows_core --path packages/libs/core
blood pkg add github:awsifying/win32-blood@v0.3.0 --name windows_sys --path packages/libs/sys --allow-ffi
blood pkg add github:awsifying/win32-blood@v0.3.0 --name windows_window --path packages/libs/window --allow-ffi
```

## Trust boundary

Requires `allow_ffi: true` for `user32` calls via `windows_sys` and its `window_shim.c` native bridge (which registers `WNDCLASSEXW` and buffers incoming messages in a fixed-size ring).

## Verification

Live headless `HWND_MESSAGE` window creation, Unicode title round-trip, `PostMessageW` / `PeekMessageW` dispatch, event queue tests, and cleanup live in [`src/window_tests.blood`](src/window_tests.blood).
