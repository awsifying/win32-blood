#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define WIN32_LEAN_AND_MEAN
#include <windows.h>

typedef struct WbGuid {
    uint32_t data1;
    uint16_t data2;
    uint16_t data3;
    uint8_t data4[8];
} WbGuid;

typedef struct WbComObject {
    const void *vtbl;
    volatile LONG ref_count;
    int32_t hit_count;
    WbGuid iid;
    uint64_t user_data;
} WbComObject;

typedef struct WbIUnknownVtbl {
    uint64_t query_interface;
    uint64_t add_ref;
    uint64_t release;
} WbIUnknownVtbl;

typedef struct WbFileDialogEventsVtbl {
    uint64_t query_interface;
    uint64_t add_ref;
    uint64_t release;
    uint64_t on_file_ok;
    uint64_t on_folder_changing;
    uint64_t on_folder_change;
    uint64_t on_selection_change;
    uint64_t on_share_violation;
    uint64_t on_type_change;
    uint64_t on_overwrite;
} WbFileDialogEventsVtbl;

/* Forward declarations for Blood @c_fn callbacks */
extern int32_t wb_com_query_interface(uint64_t this_ptr, uint64_t riid_ptr, uint64_t ppv_ptr);
extern uint32_t wb_com_add_ref(uint64_t this_ptr);
extern uint32_t wb_com_release(uint64_t this_ptr);
extern int32_t wb_fde_on_file_ok(uint64_t this_ptr, uint64_t pfd);
extern int32_t wb_fde_on_folder_changing(uint64_t this_ptr, uint64_t pfd, uint64_t psi);
extern int32_t wb_fde_on_folder_change(uint64_t this_ptr, uint64_t pfd);
extern int32_t wb_fde_on_selection_change(uint64_t this_ptr, uint64_t pfd);
extern int32_t wb_fde_on_share_violation(uint64_t this_ptr, uint64_t pfd, uint64_t psi, uint64_t p_response);
extern int32_t wb_fde_on_type_change(uint64_t this_ptr, uint64_t pfd);
extern int32_t wb_fde_on_overwrite(uint64_t this_ptr, uint64_t pfd, uint64_t psi, uint64_t p_response);

static WbIUnknownVtbl g_unknown_vtbl;
static WbFileDialogEventsVtbl g_fde_vtbl;
static LONG g_vtbls_init = 0;

static void ensure_vtbls_init(void) {
    if (InterlockedCompareExchange(&g_vtbls_init, 1, 0) == 0) {
        g_unknown_vtbl.query_interface = (uint64_t)(uintptr_t)&wb_com_query_interface;
        g_unknown_vtbl.add_ref = (uint64_t)(uintptr_t)&wb_com_add_ref;
        g_unknown_vtbl.release = (uint64_t)(uintptr_t)&wb_com_release;

        g_fde_vtbl.query_interface = (uint64_t)(uintptr_t)&wb_com_query_interface;
        g_fde_vtbl.add_ref = (uint64_t)(uintptr_t)&wb_com_add_ref;
        g_fde_vtbl.release = (uint64_t)(uintptr_t)&wb_com_release;
        g_fde_vtbl.on_file_ok = (uint64_t)(uintptr_t)&wb_fde_on_file_ok;
        g_fde_vtbl.on_folder_changing = (uint64_t)(uintptr_t)&wb_fde_on_folder_changing;
        g_fde_vtbl.on_folder_change = (uint64_t)(uintptr_t)&wb_fde_on_folder_change;
        g_fde_vtbl.on_selection_change = (uint64_t)(uintptr_t)&wb_fde_on_selection_change;
        g_fde_vtbl.on_share_violation = (uint64_t)(uintptr_t)&wb_fde_on_share_violation;
        g_fde_vtbl.on_type_change = (uint64_t)(uintptr_t)&wb_fde_on_type_change;
        g_fde_vtbl.on_overwrite = (uint64_t)(uintptr_t)&wb_fde_on_overwrite;
    }
}

uint64_t wb_com_alloc_unknown(const WbGuid *iid, uint64_t user_data) {
    ensure_vtbls_init();
    WbComObject *obj = (WbComObject *)calloc(1, sizeof(WbComObject));
    if (!obj) {
        return 0;
    }
    obj->vtbl = &g_unknown_vtbl;
    obj->ref_count = 1;
    obj->hit_count = 0;
    if (iid) {
        memcpy(&obj->iid, iid, sizeof(WbGuid));
    }
    obj->user_data = user_data;
    return (uint64_t)(uintptr_t)obj;
}

uint64_t wb_com_alloc_file_dialog_events(const WbGuid *iid, uint64_t user_data) {
    ensure_vtbls_init();
    WbComObject *obj = (WbComObject *)calloc(1, sizeof(WbComObject));
    if (!obj) {
        return 0;
    }
    obj->vtbl = &g_fde_vtbl;
    obj->ref_count = 1;
    obj->hit_count = 0;
    if (iid) {
        memcpy(&obj->iid, iid, sizeof(WbGuid));
    }
    obj->user_data = user_data;
    return (uint64_t)(uintptr_t)obj;
}

void wb_com_free_object(uint64_t obj_ptr) {
    if (obj_ptr) {
        free((void *)(uintptr_t)obj_ptr);
    }
}

int32_t wb_com_atomic_add_ref(uint64_t obj_ptr) {
    if (!obj_ptr) {
        return 0;
    }
    WbComObject *obj = (WbComObject *)(uintptr_t)obj_ptr;
    return (int32_t)InterlockedIncrement(&obj->ref_count);
}

int32_t wb_com_atomic_release(uint64_t obj_ptr) {
    if (!obj_ptr) {
        return 0;
    }
    WbComObject *obj = (WbComObject *)(uintptr_t)obj_ptr;
    LONG rc = InterlockedDecrement(&obj->ref_count);
    return (int32_t)rc;
}

int32_t wb_com_record_hit(uint64_t obj_ptr) {
    if (!obj_ptr) {
        return 0;
    }
    WbComObject *obj = (WbComObject *)(uintptr_t)obj_ptr;
    return (int32_t)InterlockedIncrement((volatile LONG *)&obj->hit_count);
}

int32_t wb_com_get_ref_count(uint64_t obj_ptr) {
    if (!obj_ptr) {
        return 0;
    }
    WbComObject *obj = (WbComObject *)(uintptr_t)obj_ptr;
    return (int32_t)obj->ref_count;
}

int32_t wb_com_get_hit_count(uint64_t obj_ptr) {
    if (!obj_ptr) {
        return 0;
    }
    WbComObject *obj = (WbComObject *)(uintptr_t)obj_ptr;
    return (int32_t)obj->hit_count;
}

uint64_t wb_com_get_user_data(uint64_t obj_ptr) {
    if (!obj_ptr) {
        return 0;
    }
    WbComObject *obj = (WbComObject *)(uintptr_t)obj_ptr;
    return obj->user_data;
}

int32_t wb_com_matches_iid(uint64_t obj_ptr, uint64_t riid_ptr) {
    if (!obj_ptr || !riid_ptr) {
        return 0;
    }
    static const WbGuid iid_unknown = {
        0x00000000u, 0x0000u, 0x0000u,
        {0xC0, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x46}
    };
    WbComObject *obj = (WbComObject *)(uintptr_t)obj_ptr;
    const WbGuid *riid = (const WbGuid *)(uintptr_t)riid_ptr;
    if (memcmp(riid, &iid_unknown, sizeof(WbGuid)) == 0) {
        return 1;
    }
    if (memcmp(riid, &obj->iid, sizeof(WbGuid)) == 0) {
        return 1;
    }
    return 0;
}

void wb_com_write_u64(uint64_t dst_ptr, uint64_t value) {
    if (dst_ptr) {
        *(uint64_t *)(uintptr_t)dst_ptr = value;
    }
}
