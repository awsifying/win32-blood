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
