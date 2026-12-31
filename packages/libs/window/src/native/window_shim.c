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
__declspec(dllimport) void __stdcall PostQuitMessage(int32_t nExitCode);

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
