#include <stdint.h>

typedef struct Win32BloodOpenFileNameW {
    uint32_t lStructSize;
    uint32_t _pad0;
    uint64_t hwndOwner;
    uint64_t hInstance;
    const uint16_t *lpstrFilter;
    uint16_t *lpstrCustomFilter;
    uint32_t nMaxCustFilter;
    uint32_t nFilterIndex;
    uint16_t *lpstrFile;
    uint32_t nMaxFile;
    uint32_t _pad1;
    uint16_t *lpstrFileTitle;
    uint32_t nMaxFileTitle;
    uint32_t _pad2;
    const uint16_t *lpstrInitialDir;
    const uint16_t *lpstrTitle;
    uint32_t Flags;
    uint16_t nFileOffset;
    uint16_t nFileExtension;
    const uint16_t *lpstrDefExt;
    int64_t lCustData;
    uint64_t lpfnHook;
    const uint16_t *lpTemplateName;
    void *pvReserved;
    uint32_t dwReserved;
    uint32_t FlagsEx;
} Win32BloodOpenFileNameW;

_Static_assert(sizeof(Win32BloodOpenFileNameW) == 152, "OPENFILENAMEW x64 size must be 152");

__declspec(dllimport) int32_t __stdcall GetOpenFileNameW(Win32BloodOpenFileNameW *lpofn);
__declspec(dllimport) int32_t __stdcall GetSaveFileNameW(Win32BloodOpenFileNameW *lpofn);

static void fill_ofn(
    Win32BloodOpenFileNameW *ofn,
    uint64_t owner,
    const uint16_t *filter,
    uint16_t *file_buf,
    uint32_t file_buf_chars,
    const uint16_t *initial_dir,
    const uint16_t *title,
    const uint16_t *def_ext,
    uint32_t flags
) {
    uint8_t *p = (uint8_t *)ofn;
    for (uint32_t i = 0; i < sizeof(Win32BloodOpenFileNameW); ++i) {
        p[i] = 0;
    }
    ofn->lStructSize = sizeof(Win32BloodOpenFileNameW);
    ofn->hwndOwner = owner;
    ofn->lpstrFilter = filter;
    ofn->lpstrFile = file_buf;
    ofn->nMaxFile = file_buf_chars;
    ofn->lpstrInitialDir = initial_dir;
    ofn->lpstrTitle = title;
    ofn->lpstrDefExt = def_ext;
    ofn->Flags = flags;
}

int32_t wb_get_open_file_name_w(
    uint64_t owner,
    const uint16_t *filter,
    uint16_t *file_buf,
    uint32_t file_buf_chars,
    const uint16_t *initial_dir,
    const uint16_t *title,
    const uint16_t *def_ext,
    uint32_t flags
) {
    Win32BloodOpenFileNameW ofn;
    fill_ofn(&ofn, owner, filter, file_buf, file_buf_chars, initial_dir, title, def_ext, flags);
    return GetOpenFileNameW(&ofn);
}

int32_t wb_get_save_file_name_w(
    uint64_t owner,
    const uint16_t *filter,
    uint16_t *file_buf,
    uint32_t file_buf_chars,
    const uint16_t *initial_dir,
    const uint16_t *title,
    const uint16_t *def_ext,
    uint32_t flags
) {
    Win32BloodOpenFileNameW ofn;
    fill_ofn(&ofn, owner, filter, file_buf, file_buf_chars, initial_dir, title, def_ext, flags);
    return GetSaveFileNameW(&ofn);
}
