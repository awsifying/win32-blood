# bindgen

Python code generator and Windows SDK ABI verifier for [`windows_sys`](../../libs/sys/readme.md).

## Pipeline

```text
vendor/win32json/api/*.json          ──┐
packages/tools/bindgen/manifest.json ──┴─> gen_win32.py ──┬─> packages/libs/sys/src/win32/*.blood
                                                          ├─> packages/libs/sys/src/dlls.blood
                                                          ├─> packages/libs/sys/package.blood
                                                          ├─> packages/tests/sys/tests/layout_tests.blood
                                                          └─> generated/abi_check.c ──> verify_sdk_abi.py (MSVC x64)
```

`vendor/win32json` provides the pinned JSON Win32 API metadata consumed by `gen_win32.py`.

## Commands

```powershell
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
| [`manifest.json`](manifest.json) | Target architecture (`X64`) and curated Win32 API allowlist grouped by official `Win32.*` namespace. |
| [`gen_win32.py`](gen_win32.py) | Reads `vendor/win32json/api/*.json` and emits all 31 generated outputs. |
| [`verify_sdk_abi.py`](verify_sdk_abi.py) | Compiles and runs `generated/abi_check.c` with MSVC x64 (`/std:c11 /W4 /WX`) against 11 linked SDK libraries. |
| [`test_gen_win32.py`](test_gen_win32.py) | Unit tests for naming, padding/packing (`#pragma pack(2)`), parameter modes, COM vtable slots/GUIDs, and manifest consistency. |
| [`generated/abi_check.c`](generated/abi_check.c) | Generated `_Static_assert` suite for `sizeof`, `_Alignof`, per-field `offsetof`, constants, COM vtable slots, GUIDs, and real DLL export linkage. |

## Verification scope

- **Target architecture:** `X64`
- **Verified against:** Blood `0.0.28`, MSVC `14.52.37025`, Windows SDK `10.0.26100.0` (31 structs, 274 constants, 11 COM vtbl slots, 4 GUIDs, 12 DLL exports)
