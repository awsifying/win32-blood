#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <objbase.h>
#include <string.h>
#include <stdint.h>

// Blood owns the EXE manifest. Give SxS a separate manifest for this UI thread.
static const char manifest[] =
    "<assembly xmlns='urn:schemas-microsoft-com:asm.v1' manifestVersion='1.0'>"
    "<dependency><dependentAssembly><assemblyIdentity type='win32' "
    "name='Microsoft.Windows.Common-Controls' version='6.0.0.0' "
    "processorArchitecture='*' publicKeyToken='6595b64144ccf1df' language='*'/>"
    "</dependentAssembly></dependency></assembly>";

static DWORD create_context(HANDLE *result) {
    WCHAR path[MAX_PATH + 40];
    DWORD n = GetTempPathW(MAX_PATH, path);
    if (!n) return GetLastError();
    if (n >= MAX_PATH) return ERROR_BUFFER_OVERFLOW;
    GUID id;
    if (FAILED(CoCreateGuid(&id)) || !StringFromGUID2(&id, path + n, 40))
        return ERROR_GEN_FAILURE;

    HANDLE file = CreateFileW(path, GENERIC_WRITE, FILE_SHARE_READ, NULL,
                              CREATE_NEW, FILE_ATTRIBUTE_TEMPORARY, NULL);
    if (file == INVALID_HANDLE_VALUE) return GetLastError();
    DWORD written, error = ERROR_SUCCESS;
    if (!WriteFile(file, manifest, sizeof(manifest) - 1, &written, NULL))
        error = GetLastError();
    else if (written != sizeof(manifest) - 1)
        error = ERROR_WRITE_FAULT;
    CloseHandle(file);
    // SxS needs the writer closed. Verify and hold a read lock during parsing.
    if (!error) {
        file = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, NULL,
                           OPEN_EXISTING, FILE_FLAG_OPEN_REPARSE_POINT, NULL);
        if (file == INVALID_HANDLE_VALUE) error = GetLastError();
        else {
            char bytes[sizeof(manifest)];
            DWORD count;
            if (!ReadFile(file, bytes, sizeof(bytes), &count, NULL))
                error = GetLastError();
            else if (count != sizeof(manifest) - 1 || memcmp(bytes, manifest, count))
                error = ERROR_INVALID_DATA;
        }
    } else {
        file = INVALID_HANDLE_VALUE;
    }
    if (!error) {
        ACTCTXW source = { .cbSize = sizeof(source), .lpSource = path };
        *result = CreateActCtxW(&source);
        if (*result == INVALID_HANDLE_VALUE) error = GetLastError();
    }
    if (file != INVALID_HANDLE_VALUE) CloseHandle(file);
    if (!DeleteFileW(path) && !error) {
        error = GetLastError();
        ReleaseActCtx(*result);
    }
    return error;
}

// Keep the immutable context alive for all UI threads until process exit.
static INIT_ONCE once = INIT_ONCE_STATIC_INIT;
static HANDLE context;
static BOOL CALLBACK initialize_context(PINIT_ONCE init, PVOID param, PVOID *out) {
    (void)init;
    (void)param;
    (void)out;
    DWORD error = create_context(&context);
    if (!error) return TRUE;
    SetLastError(error);
    return FALSE;
}

static __declspec(thread) BOOL active;
static __declspec(thread) ULONG_PTR cookie;
static __declspec(thread) BOOL opted_out;

uint32_t wb_enable_visual_styles(void) {
    if (active) return ERROR_SUCCESS;
    if (!InitOnceExecuteOnce(&once, initialize_context, NULL, NULL)) return GetLastError();
    if (!ActivateActCtx(context, &cookie)) return GetLastError();
    active = TRUE;
    opted_out = FALSE;
    return ERROR_SUCCESS;
}

uint32_t wb_default_visual_styles(void) {
    return opted_out ? ERROR_SUCCESS : wb_enable_visual_styles();
}

uint32_t wb_disable_visual_styles(void) {
    if (active) {
        // Never pop a nested activation owned by the host.
        HANDLE current;
        if (!GetCurrentActCtx(&current)) return GetLastError();
        if (current) ReleaseActCtx(current);
        if (current != context) return ERROR_BUSY;
        if (!DeactivateActCtx(0, cookie)) return GetLastError();
        active = FALSE;
    }
    opted_out = TRUE;
    return ERROR_SUCCESS;
}

// Native test probe. Check the actual owner of a newly created button class.
int32_t wb_test_button_v6(void) {
    HWND button = CreateWindowExW(0, L"BUTTON", L"", 0, 0, 0, 1, 1, NULL, NULL, NULL, NULL);
    if (!button) return -1;
    HMODULE owner = (HMODULE)GetClassLongPtrW(button, GCLP_HMODULE);
    DestroyWindow(button);
    if (!owner) return -1;
    if (owner == GetModuleHandleW(L"user32.dll")) return 0;
    return GetProcAddress(owner, "TaskDialog") ? 1 : -1;
}
