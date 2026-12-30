# windows_numerics

Pure Blood graphics vectors, matrices, quaternions, planes, and rectangles matching `D2D_*` / Windows numerics C layouts (`@repr(C)`).

## Types

- `Vector2`, `Vector3`, `Vector4`
- `Matrix3x2`, `Matrix4x4`
- `Quaternion`, `Plane`
- `PointF`, `SizeF`, `RectF`

## Verification

Tested in both the Blood VM and native Windows executables via [`windows_numerics_tests`](../../tests/numerics/tests/numerics_tests.blood). Layout parity for `D2D_POINT_2F`, `D2D_SIZE_F`, `D2D_RECT_F`, and `D2D_MATRIX_3X2_F` is verified against Windows SDK `<dcommon.h>` in [`abi_check.c`](../../tools/bindgen/generated/abi_check.c).
