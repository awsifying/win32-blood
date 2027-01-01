# windows_window

Win32 window class registration, window creation (`HWND_MESSAGE` and overlapped windows), title/rect helpers, queued `WindowEvent` decoding, and message dispatch (`PeekMessageW` / `TranslateMessage` / `DispatchMessageW`).

Uses a zero-dependency C shim ([`window_shim.c`](src/native/window_shim.c)) to pass pinned UTF-16 class names into `WNDCLASSEXW.lpszClassName`, expose the Blood `@c_fn` `WndProc` callbacks (`custom_wnd_proc_addr`, `app_wnd_proc_addr`, `events_wnd_proc_addr`), and provide a synchronous per-`HWND` `WndProc` / `SetWindowSubclass` trampoline (`WindowClass.register_sync`, `Window.create_message_only_sync`, `Window.create_overlapped_sync`, `Window.set_sync_handler`, `Window.clear_sync_handler`, `Window.set_subclass`, `Window.remove_subclass`, `set_subclass_hwnd`, `remove_subclass_hwnd`, `def_subclass_proc`, `call_window_proc_w`, `active_sync_window_count`, `active_subclass_count`). Also provides `send_message`, blocking `run_message_loop`, and transparent click-through overlay / DWM helpers (`Window.create_overlay`, `set_layered_alpha`, `set_layered_colorkey`, `extend_frame_into_client_area`, `extend_frame_sheet_of_glass`, `is_dwm_composition_enabled`).

## Setup

```sh
blood pkg add github:awsifying/win32-blood@v0.4.3 --name windows_core --path packages/libs/core
blood pkg add github:awsifying/win32-blood@v0.4.3 --name windows_sys --path packages/libs/sys --allow-ffi
blood pkg add github:awsifying/win32-blood@v0.4.3 --name windows_window --path packages/libs/window --allow-ffi
```

## Common Controls v6

Every `WindowClass.register*` call enables Common Controls v6 by default on the calling UI thread, unless that thread opted out. Use the usual `blood build` command. The executable needs no extra flags or sidecar files.

```blood
provide { windows_window.WindowShim, windows_sys.Kernel32, windows_sys.User32 } {
    let cls = windows_window.WindowClass.register_sync("MyApp")?
    // Create controls here. New buttons use v6.
    cls.unregister()?
}
```

Choose a mode before registering classes or creating controls on each UI thread. Both calls are idempotent and need `windows_window.WindowShim`.

- `windows_window.disable_visual_styles()?` restores the host's default and suppresses automatic activation. A standard Blood executable uses classic controls. An executable with its own v6 manifest keeps v6.
- `windows_window.enable_visual_styles()?` activates v6 explicitly, including before direct `windows_sys` calls or after opting out.

The activation affects new controls on the thread, including controls created outside this package. Existing controls keep their implementation. This API does not select dark mode or change statically linked imports. Call it outside window callbacks and nested activation contexts. Disable styles before handing a borrowed thread back to its host.

On first activation the native bridge writes a temporary manifest, verifies its contents, creates a process-lifetime activation context and deletes the file. The temporary directory must be writable. Setup failures propagate as `windows_core.Error` from registration or explicit activation.

## Trust boundary

Requires `allow_ffi: true` for `user32`, `comctl32`, `kernel32` and `ole32`. [visual_styles.c](src/native/visual_styles.c) uses OLE GUIDs for temporary filenames. The `window_shim.c` bridge registers `WNDCLASSEXW`, buffers incoming messages in a fixed-size ring, and dispatches synchronous `WndProc` / `SetWindowSubclass` callbacks with automatic `WM_NCDESTROY` cleanup.

## Synchronous `WndProc` & Dark Native Controls Example

Callbacks take `(hwnd: u64, msg: u32, wparam: u64, lparam: i64, ref_data: u64, mut out_handled: i32) -> i64` and do not need to call `windows_sys.User32` directly (set `out_handled = 0` to forward to `DefWindowProcW` / `DefSubclassProc`):

```blood
// Main window: register sync class and create overlapped window bound before WM_GETMINMAXINFO / WM_NCCREATE.
let cls = windows_window.WindowClass.register_sync("my_hybrid_ui")?
let wnd = windows_window.Window.create_overlapped_sync(cls, "App", 1280, 720, my_sync_handler_addr(), 0)?

// Child EDIT + SysListView32 (LVS_OWNERDATA) with DarkMode_Explorer scrollbars and WM_KEYDOWN subclass:
let edit_cls = windows_core.wide.encode("EDIT")
let edit_hwnd = windows_sys.win32.ui.windows_and_messaging.create_window_ex_w(
    0, .Some(edit_cls.view_of()), .None,
    windows_sys.win32.ui.windows_and_messaging.WS_CHILD
        | windows_sys.win32.ui.windows_and_messaging.WS_VISIBLE
        | windows_sys.win32.ui.windows_and_messaging.WS_TABSTOP
        | windows_sys.win32.ui.windows_and_messaging.ES_AUTOHSCROLL.to_u32(),
    12, 12, 240, 26, wnd.hwnd(), windows_core.Hmenu.null(), cls.instance(), .None,
)
windows_window.set_subclass_hwnd(edit_hwnd, 1, my_edit_subclass_addr(), 0)?

let lv_cls = windows_core.wide.encode(windows_sys.win32.ui.controls.WC_LISTVIEWW)
let lv_hwnd = windows_sys.win32.ui.windows_and_messaging.create_window_ex_w(
    0, .Some(lv_cls.view_of()), .None,
    windows_sys.win32.ui.windows_and_messaging.WS_CHILD
        | windows_sys.win32.ui.windows_and_messaging.WS_VISIBLE
        | windows_sys.win32.ui.controls.LVS_REPORT
        | windows_sys.win32.ui.controls.LVS_OWNERDATA,
    12, 48, 800, 480, wnd.hwnd(), windows_core.Hmenu.null(), cls.instance(), .None,
)
let dark = windows_core.wide.encode("DarkMode_Explorer")
let _ = windows_sys.win32.ui.controls.set_window_theme(lv_hwnd, .Some(dark.view_of()), .None)
// In my_sync_handler: handle WM_CTLCOLOREDIT (return dark HBRUSH), WM_NOTIFY + NM_CUSTOMDRAW
// (return CDRF_NOTIFYITEMDRAW on CDDS_PREPAINT / CDRF_NOTIFYSUBITEMDRAW on CDDS_ITEMPREPAINT),
// and WM_NOTIFY + LVN_GETDISPINFOW.
```

## Verification

Live headless `HWND_MESSAGE` window creation, Unicode title round-trip, `PostMessageW` / `PeekMessageW` dispatch, event queue tests, synchronous `WndProc` (`WM_CTLCOLOREDIT`, `WM_NOTIFY`, `WM_GETMINMAXINFO`), `SetWindowSubclass` (`WM_KEYDOWN` + `WM_NCDESTROY` auto-removal), and cleanup live in [`src/window_tests.blood`](src/window_tests.blood).
