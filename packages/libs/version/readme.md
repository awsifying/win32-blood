# windows_version

Queries the true Windows OS version at runtime via `ntdll.dll!RtlGetVersion` (unaffected by application compatibility manifests).

## API

- `OsVersion { major, minor, pack, build, product_type }`
- `OsVersion.current()`
- `is_server()`, `is_workstation()`, `is_domain_controller()`
- `is_at_least(major, minor, build)`, `is_windows_10()`, `is_windows_11()`

## Verification

Tested in both VM (comparison logic) and live Windows (`RtlGetVersion`) via [`windows_version_tests`](../../tests/version/tests/version_tests.blood). `RTL_OSVERSIONINFOEXW` layout parity with `OSVERSIONINFOEXW` is verified in [`abi_check.c`](../../tools/bindgen/generated/abi_check.c).
