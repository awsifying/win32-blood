# windows_threading

Safe wrappers over Win32 synchronization primitives (`Event`, `Mutex`) and the Windows thread pool (`Pool`, `Work`).

## Setup

```sh
blood pkg add github:awsifying/win32-blood@v0.2.1 --name windows_core --path packages/libs/core
blood pkg add github:awsifying/win32-blood@v0.2.1 --name windows_sys --path packages/libs/sys --allow-ffi
blood pkg add github:awsifying/win32-blood@v0.2.1 --name windows_threading --path packages/libs/threading --allow-ffi
```

## Trust boundary

Requires `allow_ffi: true` for `kernel32` threading calls via `windows_sys` and its `threading_shim.c` callback bridge (`wb_tp_work_cb`).

## Types

- `Event` with explicit `EventResetMode` / `EventInitialState` enums (`CreateEventW`, `SetEvent`, `ResetEvent`, `WaitForSingleObject`, `CloseHandle`)
- `Mutex` (`CreateMutexW`, `WaitForSingleObject`, `ReleaseMutex`, `CloseHandle`)
- `Pool` (`CreateThreadpool`, `SetThreadpoolThreadMinimum`, `SetThreadpoolThreadMaximum`, `CloseThreadpool`)
- `Work` (`CreateThreadpoolWork`, `SubmitThreadpoolWork`, `WaitForThreadpoolWorkCallbacks`, `CloseThreadpoolWork`) with `@c_fn` callback (`wb_tp_work_cb`)

## Verification

Live Windows tests live in [`src/threading_tests.blood`](src/threading_tests.blood).
