# windows_threading

Safe wrappers over Win32 synchronization primitives (`Event`, `Mutex`) and the Windows thread pool (`Pool`).

## Types

- `Event` with explicit `EventResetMode` / `EventInitialState` enums (`CreateEventW`, `SetEvent`, `ResetEvent`, `WaitForSingleObject`, `CloseHandle`)
- `Mutex` (`CreateMutexW`, `WaitForSingleObject`, `ReleaseMutex`, `CloseHandle`)
- `Pool` (`CreateThreadpool`, `SetThreadpoolThreadMinimum`, `SetThreadpoolThreadMaximum`, `CloseThreadpool`)
- `Work` (`CreateThreadpoolWork`, `SubmitThreadpoolWork`, `WaitForThreadpoolWorkCallbacks`, `CloseThreadpoolWork`) with `@c_fn` callback (`wb_tp_work_cb`)

## Verification

Live Windows tests run via [`windows_threading_tests`](../../tests/threading/tests/threading_tests.blood).
