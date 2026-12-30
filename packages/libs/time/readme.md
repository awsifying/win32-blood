# windows_time

Windows `DateTime` and `TimeSpan` types (100-nanosecond ticks since 1601-01-01 UTC), plus conversions to/from `FILETIME`, `SYSTEMTIME`, and Unix timestamps.

## Types

- `TimeSpan` (8 bytes, signed 100 ns intervals)
- `DateTime` (8 bytes, UTC 100 ns intervals since Windows epoch)

## Verification

Pure conversion tests run in the Blood VM, and live `GetSystemTimeAsFileTime` / `GetSystemTimePreciseAsFileTime` / `FileTimeToSystemTime` tests run natively via [`windows_time_tests`](../../tests/time/tests/time_tests.blood).
