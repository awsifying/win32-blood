# windows_com_server

Opt-in Blood-authored COM server helpers (`IUnknown` and `IFileDialogEvents`) backed by `@c_fn` callbacks and a small native C vtable shim.

Most Win32 consumers do not need this package. Keep it separate from `windows_core` and `windows` so callback permissions (`allow_callbacks`) are only requested when you actually author COM objects in Blood.

## Install

```sh
blood pkg add github:awsifying/win32-blood@v0.4.1 --name windows_com_server --path packages/libs/com_server --allow-ffi
```
