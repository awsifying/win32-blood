#include <stdint.h>

typedef struct Win32BloodWndClassExW {
    uint32_t cbSize;
    uint32_t style;
    uint64_t lpfnWndProc;
    int32_t cbClsExtra;
    int32_t cbWndExtra;
    uint64_t hInstance;
    uint64_t hIcon;
    uint64_t hCursor;
    uint64_t hbrBackground;
    const uint16_t *lpszMenuName;
    const uint16_t *lpszClassName;
    uint64_t hIconSm;
} Win32BloodWndClassExW;

_Static_assert(sizeof(Win32BloodWndClassExW) == 80, "WNDCLASSEXW x64 size must be 80");

__declspec(dllimport) uint16_t __stdcall RegisterClassExW(const Win32BloodWndClassExW *lpwcx);
__declspec(dllimport) int64_t __stdcall DefWindowProcW(uint64_t hWnd, uint32_t Msg, uint64_t wParam, int64_t lParam);
__declspec(dllimport) int64_t __stdcall CallWindowProcW(uint64_t lpPrevWndFunc, uint64_t hWnd, uint32_t Msg, uint64_t wParam, int64_t lParam);
__declspec(dllimport) uint64_t __stdcall CreateWindowExW(
    uint32_t dwExStyle,
    const uint16_t *lpClassName,
    const uint16_t *lpWindowName,
    uint32_t dwStyle,
    int32_t X,
    int32_t Y,
    int32_t nWidth,
    int32_t nHeight,
    uint64_t hWndParent,
    uint64_t hMenu,
    uint64_t hInstance,
    void *lpParam
);
__declspec(dllimport) void __stdcall PostQuitMessage(int32_t nExitCode);

typedef int64_t (__stdcall *WbSubclassProc)(
    uint64_t hWnd,
    uint32_t uMsg,
    uint64_t wParam,
    int64_t lParam,
    uint64_t uIdSubclass,
    uint64_t dwRefData
);

__declspec(dllimport) int32_t __stdcall SetWindowSubclass(uint64_t hWnd, WbSubclassProc pfnSubclass, uint64_t uIdSubclass, uint64_t dwRefData);
__declspec(dllimport) int32_t __stdcall RemoveWindowSubclass(uint64_t hWnd, WbSubclassProc pfnSubclass, uint64_t uIdSubclass);
__declspec(dllimport) int64_t __stdcall DefSubclassProc(uint64_t hWnd, uint32_t uMsg, uint64_t wParam, int64_t lParam);

typedef struct WbSrwLock {
    void *ptr;
} WbSrwLock;

__declspec(dllimport) void __stdcall AcquireSRWLockExclusive(WbSrwLock *lock);
__declspec(dllimport) void __stdcall ReleaseSRWLockExclusive(WbSrwLock *lock);

int64_t wb_def_window_proc_w(uint64_t hwnd, uint32_t msg, uint64_t wparam, int64_t lparam) {
    return DefWindowProcW(hwnd, msg, wparam, lparam);
}

void wb_post_quit_message(int32_t exit_code) {
    PostQuitMessage(exit_code);
}

uint16_t wb_register_class_ex_w(
    uint32_t style,
    uint64_t wnd_proc,
    uint64_t h_instance,
    uint64_t h_icon,
    uint64_t h_cursor,
    uint64_t h_brush,
    const uint16_t *menu_name,
    const uint16_t *class_name,
    uint64_t h_icon_sm
) {
    Win32BloodWndClassExW wc;
    wc.cbSize = sizeof(Win32BloodWndClassExW);
    wc.style = style;
    wc.lpfnWndProc = wnd_proc;
    wc.cbClsExtra = 0;
    wc.cbWndExtra = 0;
    wc.hInstance = h_instance;
    wc.hIcon = h_icon;
    wc.hCursor = h_cursor;
    wc.hbrBackground = h_brush;
    wc.lpszMenuName = menu_name;
    wc.lpszClassName = class_name;
    wc.hIconSm = h_icon_sm;
    return RegisterClassExW(&wc);
}

int64_t wb_custom_wnd_proc(uint64_t hwnd, uint32_t msg, uint64_t wparam, int64_t lparam);

uint64_t wb_custom_wnd_proc_addr(void) {
    return (uint64_t)(uintptr_t)&wb_custom_wnd_proc;
}

int64_t wb_app_wnd_proc(uint64_t hwnd, uint32_t msg, uint64_t wparam, int64_t lparam);

uint64_t wb_app_wnd_proc_addr(void) {
    return (uint64_t)(uintptr_t)&wb_app_wnd_proc;
}

typedef struct WbRawWindowEvent {
    uint64_t hwnd;
    uint32_t msg;
    uint32_t pad;
    uint64_t wparam;
    int64_t lparam;
} WbRawWindowEvent;

#define WB_EVENT_QUEUE_CAP 256u

static WbRawWindowEvent g_wb_events[WB_EVENT_QUEUE_CAP];
static uint32_t g_wb_ev_head = 0;
static uint32_t g_wb_ev_tail = 0;
static uint32_t g_wb_ev_count = 0;
static uint32_t g_wb_ev_dropped = 0;

void wb_push_window_event(uint64_t hwnd, uint32_t msg, uint64_t wparam, int64_t lparam) {
    if (g_wb_ev_count >= WB_EVENT_QUEUE_CAP) {
        g_wb_ev_dropped += 1;
        return;
    }
    g_wb_events[g_wb_ev_tail].hwnd = hwnd;
    g_wb_events[g_wb_ev_tail].msg = msg;
    g_wb_events[g_wb_ev_tail].pad = 0;
    g_wb_events[g_wb_ev_tail].wparam = wparam;
    g_wb_events[g_wb_ev_tail].lparam = lparam;
    g_wb_ev_tail = (g_wb_ev_tail + 1u) % WB_EVENT_QUEUE_CAP;
    g_wb_ev_count += 1;
}

int32_t wb_pop_window_event(WbRawWindowEvent *out) {
    if (out == 0 || g_wb_ev_count == 0) {
        return 0;
    }
    *out = g_wb_events[g_wb_ev_head];
    g_wb_ev_head = (g_wb_ev_head + 1u) % WB_EVENT_QUEUE_CAP;
    g_wb_ev_count -= 1;
    return 1;
}

void wb_clear_window_events(void) {
    g_wb_ev_head = 0;
    g_wb_ev_tail = 0;
    g_wb_ev_count = 0;
    g_wb_ev_dropped = 0;
}

uint32_t wb_dropped_window_events(void) {
    return g_wb_ev_dropped;
}

int64_t wb_events_wnd_proc(uint64_t hwnd, uint32_t msg, uint64_t wparam, int64_t lparam);

uint64_t wb_events_wnd_proc_addr(void) {
    return (uint64_t)(uintptr_t)&wb_events_wnd_proc;
}

/* Synchronous WndProc and child control subclass dispatch */

#define WB_WM_NCCREATE 0x0081u
#define WB_WM_NCDESTROY 0x0082u
#define WB_SYNC_CREATE_MAGIC UINT64_C(0x574253594E433031)
#define WB_SYNC_WINDOW_CAP 256u
#define WB_SUBCLASS_CAP 512u

typedef int64_t (*WbSyncHandler)(
    uint64_t hwnd,
    uint32_t msg,
    uint64_t wparam,
    int64_t lparam,
    uint64_t ref_data,
    int32_t *out_handled
);

typedef struct WbSyncCreateParams {
    uint64_t magic;
    uint64_t handler;
    uint64_t ref_data;
} WbSyncCreateParams;

typedef struct WbSyncWindowSlot {
    uint64_t hwnd;
    uint64_t handler;
    uint64_t ref_data;
    uint32_t in_use;
    uint32_t pad;
} WbSyncWindowSlot;

typedef struct WbSubclassSlot {
    uint64_t hwnd;
    uint64_t subclass_id;
    uint64_t handler;
    uint64_t ref_data;
    uint32_t in_use;
    uint32_t pad;
} WbSubclassSlot;

static WbSrwLock g_wb_sync_lock = { 0 };
static WbSyncWindowSlot g_wb_sync_windows[WB_SYNC_WINDOW_CAP];
static WbSubclassSlot g_wb_subclasses[WB_SUBCLASS_CAP];

static _Thread_local uint64_t g_wb_creating_handler = 0;
static _Thread_local uint64_t g_wb_creating_ref_data = 0;
static _Thread_local uint32_t g_wb_creating_active = 0;

int64_t wb_def_subclass_proc(uint64_t hwnd, uint32_t msg, uint64_t wparam, int64_t lparam) {
    return DefSubclassProc(hwnd, msg, wparam, lparam);
}

int64_t wb_call_window_proc_w(uint64_t prev_wnd_proc, uint64_t hwnd, uint32_t msg, uint64_t wparam, int64_t lparam) {
    if (prev_wnd_proc == 0) {
        return DefWindowProcW(hwnd, msg, wparam, lparam);
    }
    return CallWindowProcW(prev_wnd_proc, hwnd, msg, wparam, lparam);
}

static int32_t wb_sync_window_set_locked(uint64_t hwnd, uint64_t handler, uint64_t ref_data) {
    uint32_t free_idx = WB_SYNC_WINDOW_CAP;
    for (uint32_t i = 0; i < WB_SYNC_WINDOW_CAP; ++i) {
        if (g_wb_sync_windows[i].in_use && g_wb_sync_windows[i].hwnd == hwnd) {
            g_wb_sync_windows[i].handler = handler;
            g_wb_sync_windows[i].ref_data = ref_data;
            return 1;
        }
        if (!g_wb_sync_windows[i].in_use && free_idx == WB_SYNC_WINDOW_CAP) {
            free_idx = i;
        }
    }
    if (free_idx == WB_SYNC_WINDOW_CAP) {
        return 0;
    }
    g_wb_sync_windows[free_idx].hwnd = hwnd;
    g_wb_sync_windows[free_idx].handler = handler;
    g_wb_sync_windows[free_idx].ref_data = ref_data;
    g_wb_sync_windows[free_idx].in_use = 1;
    g_wb_sync_windows[free_idx].pad = 0;
    return 1;
}

static void wb_sync_window_clear_locked(uint64_t hwnd) {
    for (uint32_t i = 0; i < WB_SYNC_WINDOW_CAP; ++i) {
        if (g_wb_sync_windows[i].in_use && g_wb_sync_windows[i].hwnd == hwnd) {
            g_wb_sync_windows[i].hwnd = 0;
            g_wb_sync_windows[i].handler = 0;
            g_wb_sync_windows[i].ref_data = 0;
            g_wb_sync_windows[i].in_use = 0;
            g_wb_sync_windows[i].pad = 0;
            return;
        }
    }
}

int32_t wb_set_window_sync_handler(uint64_t hwnd, uint64_t handler, uint64_t ref_data) {
    if (hwnd == 0 || handler == 0) {
        return 0;
    }
    AcquireSRWLockExclusive(&g_wb_sync_lock);
    int32_t ok = wb_sync_window_set_locked(hwnd, handler, ref_data);
    ReleaseSRWLockExclusive(&g_wb_sync_lock);
    return ok;
}

void wb_clear_window_sync_handler(uint64_t hwnd) {
    if (hwnd == 0) {
        return;
    }
    AcquireSRWLockExclusive(&g_wb_sync_lock);
    wb_sync_window_clear_locked(hwnd);
    ReleaseSRWLockExclusive(&g_wb_sync_lock);
}

uint32_t wb_active_sync_window_count(void) {
    uint32_t count = 0;
    AcquireSRWLockExclusive(&g_wb_sync_lock);
    for (uint32_t i = 0; i < WB_SYNC_WINDOW_CAP; ++i) {
        if (g_wb_sync_windows[i].in_use) {
            count += 1;
        }
    }
    ReleaseSRWLockExclusive(&g_wb_sync_lock);
    return count;
}

int64_t wb_sync_wnd_proc(uint64_t hwnd, uint32_t msg, uint64_t wparam, int64_t lparam) {
    uint64_t handler = 0;
    uint64_t ref_data = 0;

    if (msg == WB_WM_NCCREATE && lparam != 0) {
        const uint64_t *cs_lp_param = (const uint64_t *)(uintptr_t)lparam;
        const WbSyncCreateParams *params = (const WbSyncCreateParams *)(uintptr_t)(*cs_lp_param);
        if (params != 0 && params->magic == WB_SYNC_CREATE_MAGIC && params->handler != 0) {
            AcquireSRWLockExclusive(&g_wb_sync_lock);
            wb_sync_window_set_locked(hwnd, params->handler, params->ref_data);
            ReleaseSRWLockExclusive(&g_wb_sync_lock);
        } else if (g_wb_creating_active && g_wb_creating_handler != 0) {
            AcquireSRWLockExclusive(&g_wb_sync_lock);
            wb_sync_window_set_locked(hwnd, g_wb_creating_handler, g_wb_creating_ref_data);
            ReleaseSRWLockExclusive(&g_wb_sync_lock);
        }
    }

    AcquireSRWLockExclusive(&g_wb_sync_lock);
    for (uint32_t i = 0; i < WB_SYNC_WINDOW_CAP; ++i) {
        if (g_wb_sync_windows[i].in_use && g_wb_sync_windows[i].hwnd == hwnd) {
            handler = g_wb_sync_windows[i].handler;
            ref_data = g_wb_sync_windows[i].ref_data;
            break;
        }
    }
    ReleaseSRWLockExclusive(&g_wb_sync_lock);

    if (handler == 0 && g_wb_creating_active && g_wb_creating_handler != 0) {
        handler = g_wb_creating_handler;
        ref_data = g_wb_creating_ref_data;
    }

    int32_t handled = 0;
    int64_t result = 0;
    if (handler != 0) {
        WbSyncHandler fn = (WbSyncHandler)(uintptr_t)handler;
        result = fn(hwnd, msg, wparam, lparam, ref_data, &handled);
    }

    if (msg == WB_WM_NCDESTROY) {
        AcquireSRWLockExclusive(&g_wb_sync_lock);
        wb_sync_window_clear_locked(hwnd);
        ReleaseSRWLockExclusive(&g_wb_sync_lock);
    }

    if (handled != 0) {
        return result;
    }
    return DefWindowProcW(hwnd, msg, wparam, lparam);
}

uint64_t wb_sync_wnd_proc_addr(void) {
    return (uint64_t)(uintptr_t)&wb_sync_wnd_proc;
}

uint64_t wb_create_window_ex_w_sync(
    uint32_t ex_style,
    const uint16_t *class_name,
    const uint16_t *window_name,
    uint32_t style,
    int32_t x,
    int32_t y,
    int32_t width,
    int32_t height,
    uint64_t hwnd_parent,
    uint64_t hmenu,
    uint64_t hinstance,
    uint64_t handler,
    uint64_t ref_data
) {
    if (handler == 0) {
        return 0;
    }
    WbSyncCreateParams params;
    params.magic = WB_SYNC_CREATE_MAGIC;
    params.handler = handler;
    params.ref_data = ref_data;

    uint64_t prev_handler = g_wb_creating_handler;
    uint64_t prev_ref = g_wb_creating_ref_data;
    uint32_t prev_active = g_wb_creating_active;

    g_wb_creating_handler = handler;
    g_wb_creating_ref_data = ref_data;
    g_wb_creating_active = 1;

    uint64_t hwnd = CreateWindowExW(
        ex_style,
        class_name,
        window_name,
        style,
        x,
        y,
        width,
        height,
        hwnd_parent,
        hmenu,
        hinstance,
        &params
    );

    g_wb_creating_handler = prev_handler;
    g_wb_creating_ref_data = prev_ref;
    g_wb_creating_active = prev_active;

    if (hwnd != 0) {
        AcquireSRWLockExclusive(&g_wb_sync_lock);
        wb_sync_window_set_locked(hwnd, handler, ref_data);
        ReleaseSRWLockExclusive(&g_wb_sync_lock);
    }
    return hwnd;
}

static int64_t __stdcall wb_sync_subclass_proc(
    uint64_t hwnd,
    uint32_t msg,
    uint64_t wparam,
    int64_t lparam,
    uint64_t subclass_id,
    uint64_t slot_ref
) {
    (void)slot_ref;
    uint64_t handler = 0;
    uint64_t ref_data = 0;

    AcquireSRWLockExclusive(&g_wb_sync_lock);
    for (uint32_t i = 0; i < WB_SUBCLASS_CAP; ++i) {
        if (g_wb_subclasses[i].in_use
            && g_wb_subclasses[i].hwnd == hwnd
            && g_wb_subclasses[i].subclass_id == subclass_id) {
            handler = g_wb_subclasses[i].handler;
            ref_data = g_wb_subclasses[i].ref_data;
            break;
        }
    }
    ReleaseSRWLockExclusive(&g_wb_sync_lock);

    int32_t handled = 0;
    int64_t result = 0;
    if (handler != 0) {
        WbSyncHandler fn = (WbSyncHandler)(uintptr_t)handler;
        result = fn(hwnd, msg, wparam, lparam, ref_data, &handled);
    }

    if (msg == WB_WM_NCDESTROY) {
        RemoveWindowSubclass(hwnd, &wb_sync_subclass_proc, subclass_id);
        AcquireSRWLockExclusive(&g_wb_sync_lock);
        for (uint32_t i = 0; i < WB_SUBCLASS_CAP; ++i) {
            if (g_wb_subclasses[i].in_use
                && g_wb_subclasses[i].hwnd == hwnd
                && g_wb_subclasses[i].subclass_id == subclass_id) {
                g_wb_subclasses[i].hwnd = 0;
                g_wb_subclasses[i].subclass_id = 0;
                g_wb_subclasses[i].handler = 0;
                g_wb_subclasses[i].ref_data = 0;
                g_wb_subclasses[i].in_use = 0;
                g_wb_subclasses[i].pad = 0;
                break;
            }
        }
        ReleaseSRWLockExclusive(&g_wb_sync_lock);
    }

    if (handled != 0) {
        return result;
    }
    return DefSubclassProc(hwnd, msg, wparam, lparam);
}

uint64_t wb_sync_subclass_proc_addr(void) {
    return (uint64_t)(uintptr_t)&wb_sync_subclass_proc;
}

int32_t wb_set_subclass(uint64_t hwnd, uint64_t subclass_id, uint64_t handler, uint64_t ref_data) {
    if (hwnd == 0 || handler == 0) {
        return 0;
    }
    uint32_t slot_idx = WB_SUBCLASS_CAP;
    WbSubclassSlot prev_slot;
    int32_t had_prev = 0;

    AcquireSRWLockExclusive(&g_wb_sync_lock);
    for (uint32_t i = 0; i < WB_SUBCLASS_CAP; ++i) {
        if (g_wb_subclasses[i].in_use
            && g_wb_subclasses[i].hwnd == hwnd
            && g_wb_subclasses[i].subclass_id == subclass_id) {
            slot_idx = i;
            prev_slot = g_wb_subclasses[i];
            had_prev = 1;
            break;
        }
        if (!g_wb_subclasses[i].in_use && slot_idx == WB_SUBCLASS_CAP) {
            slot_idx = i;
        }
    }
    if (slot_idx == WB_SUBCLASS_CAP) {
        ReleaseSRWLockExclusive(&g_wb_sync_lock);
        return 0;
    }
    g_wb_subclasses[slot_idx].hwnd = hwnd;
    g_wb_subclasses[slot_idx].subclass_id = subclass_id;
    g_wb_subclasses[slot_idx].handler = handler;
    g_wb_subclasses[slot_idx].ref_data = ref_data;
    g_wb_subclasses[slot_idx].in_use = 1;
    g_wb_subclasses[slot_idx].pad = 0;
    ReleaseSRWLockExclusive(&g_wb_sync_lock);

    if (!SetWindowSubclass(hwnd, &wb_sync_subclass_proc, subclass_id, ref_data)) {
        AcquireSRWLockExclusive(&g_wb_sync_lock);
        if (had_prev) {
            g_wb_subclasses[slot_idx] = prev_slot;
        } else {
            g_wb_subclasses[slot_idx].hwnd = 0;
            g_wb_subclasses[slot_idx].subclass_id = 0;
            g_wb_subclasses[slot_idx].handler = 0;
            g_wb_subclasses[slot_idx].ref_data = 0;
            g_wb_subclasses[slot_idx].in_use = 0;
            g_wb_subclasses[slot_idx].pad = 0;
        }
        ReleaseSRWLockExclusive(&g_wb_sync_lock);
        return 0;
    }
    return 1;
}

int32_t wb_remove_subclass(uint64_t hwnd, uint64_t subclass_id) {
    if (hwnd == 0) {
        return 0;
    }
    int32_t removed_os = RemoveWindowSubclass(hwnd, &wb_sync_subclass_proc, subclass_id);
    int32_t removed_slot = 0;
    AcquireSRWLockExclusive(&g_wb_sync_lock);
    for (uint32_t i = 0; i < WB_SUBCLASS_CAP; ++i) {
        if (g_wb_subclasses[i].in_use
            && g_wb_subclasses[i].hwnd == hwnd
            && g_wb_subclasses[i].subclass_id == subclass_id) {
            g_wb_subclasses[i].hwnd = 0;
            g_wb_subclasses[i].subclass_id = 0;
            g_wb_subclasses[i].handler = 0;
            g_wb_subclasses[i].ref_data = 0;
            g_wb_subclasses[i].in_use = 0;
            g_wb_subclasses[i].pad = 0;
            removed_slot = 1;
            break;
        }
    }
    ReleaseSRWLockExclusive(&g_wb_sync_lock);
    return (removed_os || removed_slot) ? 1 : 0;
}

uint32_t wb_active_subclass_count(void) {
    uint32_t count = 0;
    AcquireSRWLockExclusive(&g_wb_sync_lock);
    for (uint32_t i = 0; i < WB_SUBCLASS_CAP; ++i) {
        if (g_wb_subclasses[i].in_use) {
            count += 1;
        }
    }
    ReleaseSRWLockExclusive(&g_wb_sync_lock);
    return count;
}

static uint32_t g_wb_test_sync_mask = 0;

void wb_test_sync_reset(void) {
    g_wb_test_sync_mask = 0;
}

void wb_test_sync_record(uint32_t bit) {
    g_wb_test_sync_mask |= bit;
}

uint32_t wb_test_sync_seen_mask(void) {
    return g_wb_test_sync_mask;
}

int64_t wb_test_sync_handler(
    uint64_t hwnd,
    uint32_t msg,
    uint64_t wparam,
    int64_t lparam,
    uint64_t ref_data,
    int32_t *out_handled
);

uint64_t wb_test_sync_handler_addr(void) {
    return (uint64_t)(uintptr_t)&wb_test_sync_handler;
}
