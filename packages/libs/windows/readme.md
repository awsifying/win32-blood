# windows

Idiomatic, validated safe wrappers over [`windows_sys`](../sys/readme.md), mirroring the official `Win32.*` namespace hierarchy. Never contains raw `extern` declarations.

## Migrating from v0.4.3 to the working tree

The install commands below pin v0.4.3, which uses the old names. When upgrading, replace these type names in annotations, constructors, and static calls. Namespaces stay the same.

| Namespace | v0.4.3 | Working tree |
|---|---|---|
| `windows.text` | `TextFormat`, `TextLayout` | `Format`, `Layout` |
| `windows.time` | `TimeSpan` | `Span` |
| `windows.win32.media.audio` | `AudioDeviceEnumerator`, `AudioDevice`, `AudioClient` | `DeviceEnumerator`, `Device`, `Client` |
| `windows.win32.system.io` | `IoCompletionPacket`, `IoCompletionPort` | `CompletionPacket`, `CompletionPort` |

## Setup

```sh
blood pkg add github:awsifying/win32-blood@v0.4.3 --name windows_core --path packages/libs/core
blood pkg add github:awsifying/win32-blood@v0.4.3 --name windows_sys --path packages/libs/sys --allow-ffi
blood pkg add github:awsifying/win32-blood@v0.4.3 --name windows --path packages/libs/windows --allow-ffi
```

```blood
Package {
    name: "my_app"
    entry: "my_app.main"
    deps: [
        Dep { name: "windows_core" },
        Dep { name: "windows_sys", allow_ffi: true },
        Dep { name: "windows", allow_ffi: true }
    ]
}
```

## Trust boundary

`windows` delegates all OS calls to `windows_sys` and requires `allow_ffi: true` transitively. It validates inputs, handles, and return codes before returning to callers.

## Example

```blood
provide { std.sys.Host, windows_sys.Kernel32, windows_sys.User32 } {
    let pid: u32 = windows.win32.system.threading.current_process_id()
    let procs: Vec<windows.win32.system.diagnostics.tool_help.ProcessInfo> =
        windows.win32.system.diagnostics.tool_help.list_processes()?

    if windows.win32.ui.windows_and_messaging.find_window(.None, .Some("Program Manager")) is .Some(hwnd) {
        let rect: windows_sys.win32.foundation.Rect =
            windows.win32.ui.windows_and_messaging.window_rect(hwnd)?
    }
}
```

## Modules

| Namespace | Path | Functions & Types |
| --- | --- | --- |
| `windows.canvas` | [`src/canvas.blood`](src/canvas.blood) | Direct2D wrappers: `Factory`, `HwndRenderTarget`, `SolidColorBrush`, `GradientStopCollection`, `LinearGradientBrush`, `RadialGradientBrush`, `PathGeometry`, `GeometrySink`, `Layer`, `Bitmap`. |
| `windows.registry` | [`src/registry.blood`](src/registry.blood) | `Key` (`classes_root`, `current_user`, `local_machine`, `users`, `current_config`, `open`, `open_with_flags`, `create`, `close`, value read/write helpers). |
| `windows.services` | [`src/services.blood`](src/services.blood) | `ServiceState`, `ServiceStatusInfo`, `ServiceManager`, `Service` (SCM query/status wrappers). |
| `windows.text` | [`src/text.blood`](src/text.blood) | DirectWrite wrappers: `Factory`, `Format`, `Layout`. |
| `windows.time` | [`src/time.blood`](src/time.blood) | `Span`, `DateTime` (`now`, `now_precise`, `FileTime` / `SystemTime` / Unix conversions). |
| `windows.version` | [`src/version.blood`](src/version.blood) | `OsVersion` (`current`, `is_workstation`, `is_domain_controller`, `is_server`, `is_at_least`, `is_windows_10`, `is_windows_11`). |
| `Win32.Foundation` | [`src/win32/foundation.blood`](src/win32/foundation.blood) | `last_error`, `close_handle`, `close_handle_quiet`, `format_error`. |
| `Win32.Security` | [`src/win32/security.blood`](src/win32/security.blood) | `ProcessToken`, `lookup_privilege_value`, `adjust_token_privilege`. |
| `Win32.Security.Cryptography` | [`src/win32/security/cryptography.blood`](src/win32/security/cryptography.blood) | `AesGcmCiphertext`, `random_bytes`, `sha256`, `sha512`, `hmac_sha256`, `aes_gcm_encrypt`, `aes_gcm_decrypt`. |
| `Win32.Graphics.DirectComposition` | [`src/win32/graphics/direct_composition.blood`](src/win32/graphics/direct_composition.blood) | `create_device`, `commit`, `create_target_for_hwnd`, `create_visual`, `target_set_root`, `visual_*`. |
| `Win32.Graphics.Direct3D11` | [`src/win32/graphics/direct3d11.blood`](src/win32/graphics/direct3d11.blood) | `D3d11SwapChainHandles`, `create_device_and_swap_chain`, `compile_hlsl`, `blob_buffer`, `swap_chain_*`, RTV/DSV/SRV/buffer/texture2D/sampler/shader/input_layout helpers (incl. `*_with_data`), `clear_*`, `om_set_render_targets`, `rs_set_viewport`, `ia_set_*`, `vs_set_*`, `ps_set_*`, `map_resource`, `unmap_resource`, `draw`, `draw_indexed`, `flush`. |
| `Win32.Graphics.Direct3D12` | [`src/win32/graphics/direct3d12.blood`](src/win32/graphics/direct3d12.blood) | `create_device`, `get_node_count`, `create_command_queue`, `create_command_allocator`, `create_command_list`, `create_descriptor_heap`, `get_descriptor_handle_increment_size`, `heap_cpu_start`, `create_render_target_view`, `execute_command_list`, `command_list_*`, `create_fence`, `fence_set_event_on_completion`, `create_dxgi_factory2`, `create_swap_chain_for_hwnd`, `swap_chain3_current_back_buffer_index`. |
| `Win32.Graphics.Dwm` | [`src/win32/graphics/dwm.blood`](src/win32/graphics/dwm.blood) | `is_composition_enabled`, `extend_frame_into_client_area`. |
| `Win32.Graphics.Dxgi` | [`src/win32/graphics/dxgi.blood`](src/win32/graphics/dxgi.blood) | `create_factory`, `enum_adapter`, `adapter_description`. |
| `Win32.Graphics.Gdi` | [`src/win32/graphics/gdi.blood`](src/win32/graphics/gdi.blood) | `rgb`, `get_dc`, `release_dc`, `create_compatible_dc`, `delete_dc`, `create_compatible_bitmap`, `create_solid_brush`, `select_object`, `delete_object`, `get_stock_object`, `bit_blt`, `fill_rect`, `text_out`, `set_bk_mode`, `set_text_color`, `get_pixel`, `set_pixel`. |
| `Win32.Graphics.Imaging` | [`src/win32/graphics/imaging.blood`](src/win32/graphics/imaging.blood) | `DecodedImage`, `WicFactory`, `WicConverter` (`decode_file_to_converter`, `decode_file_to_pbgra`, `size`, `copy_pixels`). |
| `Win32.Graphics.OpenGL` | [`src/win32/graphics/open_gl.blood`](src/win32/graphics/open_gl.blood) | `default_rgba_pfd`, `choose_and_set_pixel_format`, `create_context`, `make_current`, `delete_context`, `swap_buffers`, `viewport`, `clear_color`, `clear`, `get_error`, `get_string`. |
| `Win32.Media.Audio` | [`src/win32/media/audio.blood`](src/win32/media/audio.blood) | `DeviceEnumerator`, `Device`, `Client` (WASAPI). |
| `Win32.Networking.WinHttp` | [`src/win32/networking/win_http.blood`](src/win32/networking/win_http.blood) | `WinHttpHandle`, `open_session`, `connect`, `open_request`, `send_request`, `receive_response`, `query_status_code`, `read_available`. |
| `Win32.Networking.WinSock` | [`src/win32/networking/win_sock.blood`](src/win32/networking/win_sock.blood) | `ipv4_addr`, `sockaddr_in_to_sockaddr`, `sockaddr_to_sockaddr_in`, `wsa_startup`, `wsa_cleanup`, `socket_tcp_v4`, `socket_udp_v4`, `close_socket`, `bind_v4`, `listen`, `accept_v4`, `connect_v4`, `local_addr_v4`, `send`, `recv`, `resolve_v4`, `set_nonblocking`, `poll`, `send_to`, `recv_from`, `set_reuse_addr`, `get_sock_opt_i32`. |
| `Win32.Storage.FileSystem` | [`src/win32/storage/file_system.blood`](src/win32/storage/file_system.blood) | `DirEntry`, `create_file`, `read_file`, `write_file`, `file_size`, `seek`, `delete_file`, `file_attributes`, `list_dir`. |
| `Win32.System.Com` | [`src/win32/system/com.blood`](src/win32/system/com.blood) | `co_initialize_ex`, `co_uninitialize`. |
| `Win32.System.Console` | [`src/win32/system/console.blood`](src/win32/system/console.blood) | `alloc_console`, `free_console`, `std_handle`, `set_console_title`. |
| `Win32.System.DataExchange` | [`src/win32/system/data_exchange.blood`](src/win32/system/data_exchange.blood) | `has_unicode_text`, `set_clipboard_text`, `get_clipboard_text`. |
| `Win32.System.Diagnostics.Debug` | [`src/win32/system/diagnostics/debug.blood`](src/win32/system/diagnostics/debug.blood) | `is_debugger_present`, `check_remote_debugger_present`, `output_debug_string`, `read_process_memory`, `write_process_memory`, `flush_instruction_cache`. |
| `Win32.System.Diagnostics.ToolHelp` | [`src/win32/system/diagnostics/tool_help.blood`](src/win32/system/diagnostics/tool_help.blood) | `ProcessInfo`, `list_processes`, `ModuleInfo`, `list_modules`, `ThreadInfo`, `list_threads`. |
| `Win32.System.IO` | [`src/win32/system/io.blood`](src/win32/system/io.blood) | `CompletionPacket`, `CompletionPort` (`create`, `associate`, `post`, `get_queued`, `close`). |
| `Win32.System.Pipes` | [`src/win32/system/pipes.blood`](src/win32/system/pipes.blood) | `AnonymousPipe`, `NamedPipeServer`, `create_anonymous_pipe`, `wait_named_pipe`. |
| `Win32.System.LibraryLoader` | [`src/win32/system/library_loader.blood`](src/win32/system/library_loader.blood) | `module_handle`, `module_file_name`. |
| `Win32.System.Memory` | [`src/win32/system/memory.blood`](src/win32/system/memory.blood) | `virtual_alloc`, `virtual_free`, `virtual_protect`, `virtual_query`, `virtual_alloc_ex`, `virtual_free_ex`, `virtual_protect_ex`, `virtual_query_ex`, `FileMapping`, `MappedView`. |
| `Win32.System.Performance` | [`src/win32/system/performance.blood`](src/win32/system/performance.blood) | `performance_counter`, `performance_frequency`. |
| `Win32.System.Power` | [`src/win32/system/power.blood`](src/win32/system/power.blood) | `system_power_status`, `set_thread_execution_state`. |
| `Win32.System.ProcessStatus` | [`src/win32/system/process_status.blood`](src/win32/system/process_status.blood) | `process_memory_info`. |
| `Win32.System.SystemInformation` | [`src/win32/system/system_information.blood`](src/win32/system/system_information.blood) | `tick_count_ms`. |
| `Win32.System.Threading` | [`src/win32/system/threading.blood`](src/win32/system/threading.blood) | `ProcessHandles`, `open_process`, `create_process`, `wait_for_single_object`, `exit_code_process`, `current_process_id`, `current_thread_id`, `sleep_ms`. |
| `Win32.UI.Controls.Dialogs` | [`src/win32/ui/controls/dialogs.blood`](src/win32/ui/controls/dialogs.blood) | `extended_error`. |
| `Win32.UI.HiDpi` | [`src/win32/ui/hi_dpi.blood`](src/win32/ui/hi_dpi.blood) | `set_per_monitor_v2_dpi_awareness`, `dpi_for_window`, `dpi_for_system`. |
| `Win32.UI.Input` | [`src/win32/ui/input.blood`](src/win32/ui/input.blood) | `list_raw_input_devices`, `register_raw_input_devices`. |
| `Win32.UI.Shell` | [`src/win32/ui/shell.blood`](src/win32/ui/shell.blood) | `shell_execute`, `TrayIcon`, `shell_item_display_name`. |
| `Win32.UI.WindowsAndMessaging` | [`src/win32/ui/windows_and_messaging.blood`](src/win32/ui/windows_and_messaging.blood) | `message_box`, `find_window`, `window_text`, `window_rect`, `window_thread_id`, `system_metrics`. |
| `Win32.UI.Input.KeyboardAndMouse` | [`src/win32/ui/input/keyboard_and_mouse.blood`](src/win32/ui/input/keyboard_and_mouse.blood) | `is_key_down`, `register_hot_key`, `unregister_hot_key`. |
| `Win32.UI.Input.XboxController` | [`src/win32/ui/input/xbox_controller.blood`](src/win32/ui/input/xbox_controller.blood) | `get_state`, `set_vibration`, `get_capabilities`. |

## Conventions

- Failures return `windows_core.Error { code, api }` (never silently swallowed).
- Strings accept and return Blood UTF-8 `str`; UTF-16LE encoding/decoding is handled internally via `windows_core.wide`.
- Handle validity checks enforce the exact Win32 sentinel (`NULL` vs `INVALID_HANDLE_VALUE`).
