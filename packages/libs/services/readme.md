# windows_services

Safe helpers for connecting to the Windows Service Control Manager (SCM), opening services, and querying `SERVICE_STATUS`.

## Types

- `ServiceState` (`Stopped`, `StartPending`, `StopPending`, `Running`, `ContinuePending`, `PausePending`, `Paused`, `Unknown`)
- `ServiceStatusInfo` (decoded from `SERVICE_STATUS`)
- `ServiceManager` (`connect`, `open_service`, `close`)
- `Service` (`query_status`, `close`)

## Verification

Unit tests for state decoding run in the Blood VM, and a live SCM query against `EventLog` runs natively via [`windows_services_tests`](../../tests/services/tests/services_tests.blood).
