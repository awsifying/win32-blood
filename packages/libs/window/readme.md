# windows_window

Win32 window class registration, window creation (`HWND_MESSAGE` and overlapped windows), title/rect helpers, and message dispatch (`PeekMessageW` / `TranslateMessage` / `DispatchMessageW`).

Uses a tiny zero-dependency C shim ([`window_shim.c`](src/native/window_shim.c)) to pass pinned UTF-16 class names into `WNDCLASSEXW.lpszClassName` and expose the Blood `@c_fn` `WndProc` callback (`custom_wnd_proc_addr`). Also provides `send_message`, blocking `run_message_loop`, and transparent click-through overlay / DWM helpers (`Window.create_overlay`, `set_layered_alpha`, `set_layered_colorkey`, `extend_frame_into_client_area`, `extend_frame_sheet_of_glass`, `is_dwm_composition_enabled`).

## Verification

Live headless `HWND_MESSAGE` window creation, Unicode title round-trip, `PostMessageW` / `PeekMessageW` dispatch, and cleanup run via [`windows_window_tests`](../../tests/window/tests/window_tests.blood).
