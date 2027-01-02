# bindgen

Metadata-driven Python code generator and Windows SDK ABI verifier for [`windows_sys`](../../libs/sys/readme.md).

## Pipeline

```text
vendor/win32json/api/*.json          ──┐
packages/tools/bindgen/manifest.json ──┴─> gen_win32.py ──┬─> packages/libs/sys/src/win32/*.blood
                                                          ├─> packages/libs/sys/src/dlls.blood
                                                          ├─> packages/libs/sys/package.blood
                                                          ├─> packages/libs/sys/src/layout_tests.blood
                                                          ├─> packages/libs/core/src/handles_gen.blood (only when new handles are detected)
                                                          └─> generated/abi_check.c ──> verify_sdk_abi.py (MSVC x64)
```

`vendor/win32json` provides the pinned JSON Win32 API metadata consumed by `gen_win32.py`. DLL service names, import libraries, enum underlying types, function pointers, unmanifested struct/union opaque pointers, and new Win32 handle types are derived automatically from metadata; only legacy compatibility overrides remain in Python.

## Commands

```powershell
# Look up symbols in win32json, add them to manifest.json, and regenerate
python packages/tools/bindgen/gen_win32.py add WTSQuerySessionInformationW --with-structs

# Preview additions without modifying any files
python packages/tools/bindgen/gen_win32.py add WTSQuerySessionInformationW --dry-run

# Regenerate all bindings, package.blood symbols, layout tests, and abi_check.c
python packages/tools/bindgen/gen_win32.py generate

# Verify generated files match manifest.json with no drift
python packages/tools/bindgen/gen_win32.py check

# Run generator unit tests
python -m unittest discover -s packages/tools/bindgen -p "test_*.py" -v

# Compile and run abi_check.c (/std:c11 /W4 /WX) against installed Windows SDK
python packages/tools/bindgen/verify_sdk_abi.py
```

## Files

| File | Purpose |
| --- | --- |
| [`manifest.json`](manifest.json) | Target architecture (`X64`) and curated Win32 API allowlist grouped by official `Win32.*` namespace (supports optional per-module `"c_headers"` for `abi_check.c`). |
| [`gen_win32.py`](gen_win32.py) | Reads `vendor/win32json/api/*.json` and emits all `155` generated outputs across `windows_sys`, 6 domain sub-packages (`sys_{core,crypto,net,ui,gfx,media}`), `handles_gen.blood`, and `abi_check.c` (`generate`, `check`, `add`). |
| [`verify_sdk_abi.py`](verify_sdk_abi.py) | Compiles and runs `generated/abi_check.c` with MSVC x64 (`/std:c11 /W4 /WX`) using libs derived from `gen_win32.collect_linked_libs()`. |
| [`test_gen_win32.py`](test_gen_win32.py) | `28` unit tests for naming, padding/packing (`#pragma pack(1/2)`), parameter modes, auto-resolution rules, 6-domain DAG partitioning, `/DELAYLOAD`, `///` docs, `add --dry-run`, COM vtable slots/GUIDs, and manifest consistency. |
| [`generated/abi_check.c`](generated/abi_check.c) | Generated `_Static_assert` suite for `sizeof`, `_Alignof`, per-field `offsetof`, constants, COM vtable slots, GUIDs, and real DLL export linkage. |

## Verification scope

- **Target architecture:** `X64`
- **Verified against:** Blood `0.0.30`, MSVC `14.52.37025`, Windows SDK `10.0.26100.0` (`186` structs, `1197` constants, `96` COM vtbl slots, `11` GUIDs, `144` DLL exports, `40` import libraries)
