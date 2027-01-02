# Security Policy

## Supported Versions

Security and ABI-safety fixes target the `master` branch (`Blood 0.0.30`, Windows x64) and the latest `v0.4.x` release (`Blood 0.0.28`, Windows x64).

## What to Report

- Struct layout, packing, alignment, constant, or COM vtable-slot mismatches between generated bindings and Windows SDK headers (`windows.h`).
- Memory-safety issues in safe wrappers (`packages/libs/windows/`) or opt-in C shims (`windows_window`, `windows_pickers`, `windows_threading`, `windows_com_server`), including buffer overflows, integer truncation, invalid pointer dereferences, and handle or UTF-16 lifetime bugs.
- Unsafe DLL/path resolution or command-line handling in wrapper helpers (`LoadLibraryW`, `CreateProcessW`, `ShellExecuteW`).
- Code-generation bugs in `packages/tools/bindgen/gen_win32.py` that emit unsound FFI signatures.

## Reporting a Vulnerability

- For non-sensitive ABI mismatches or wrapper bugs, open an issue on [GitHub Issues](https://github.com/awsifying/win32-blood/issues) with the affected symbol, Blood version, and Windows SDK version.
- For sensitive vulnerabilities, use [GitHub Security Advisories](https://github.com/awsifying/win32-blood/security/advisories) to report privately instead of posting exploit details in a public issue.
