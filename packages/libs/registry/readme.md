# windows_registry

Safe Windows registry access wrapping `advapi32.dll` Unicode (`*W`) APIs.

## API

- Predefined root keys: `CLASSES_ROOT()`, `CURRENT_USER()`, `LOCAL_MACHINE()`, `USERS()`, `CURRENT_CONFIG()`
- `Key`: `open`, `open_with_flags`, `create`, `close`, `raw`, `is_predefined`
- Typed values: `get_u32`, `get_u64`, `get_string`, `get_bytes`, `set_u32`, `set_u64`, `set_string`, `set_bytes`
- Key management: `remove_value`, `remove_tree`, `subkeys`, `value_names`

## Verification

Live Windows tests (reading `HKLM\...\CurrentVersion` and a full create/read/enumerate/delete round-trip under `HKCU\Software\win32_blood_test_<pid>`) run via [`windows_registry_tests`](../../tests/registry/tests/registry_tests.blood).
