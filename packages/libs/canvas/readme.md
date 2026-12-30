# windows_canvas

Direct2D wrapper built on COM `ID2D1Factory`, `ID2D1HwndRenderTarget`, and `ID2D1SolidColorBrush` (`d2d1.dll!D2D1CreateFactory` + `@indirect` vtable dispatch).

## API

- `Factory.create_single_threaded()` / `Factory.create_multi_threaded()`
- `Factory.desktop_dpi() -> (f32, f32)`
- `Factory.reload_system_metrics()`
- `Factory.create_hwnd_render_target(hwnd, width, height) -> HwndRenderTarget`
- `HwndRenderTarget`: `hwnd()`, `size()`, `pixel_size()`, `resize(w, h)`, `create_solid_color_brush(color)`, `create_gradient_stop_collection(stops)`, `create_linear_gradient_brush(...)`, `create_radial_gradient_brush(...)`, `create_layer()`, `create_bitmap_pbgra(...)`, `create_bitmap_from_wic(src)`, `begin_draw()`, `clear(color)`, `set_transform(m)`, `push_axis_aligned_clip(...)`, `pop_axis_aligned_clip()`, `push_layer(...)`, `pop_layer()`, `draw_line(...)`, `draw_rectangle(...)`, `fill_rectangle(...)`, `draw_rounded_rectangle(...)`, `fill_rounded_rectangle(...)`, `draw_ellipse(...)`, `fill_ellipse(...)`, `draw_geometry(...)`, `fill_geometry(...)`, `draw_bitmap(...)`, `draw_text(...)`, `draw_text_layout(...)`, `end_draw()`, `close()`
- `SolidColorBrush`: `color()` (COM sret), `set_color(color)`, `brush()`, `close()`
- `LinearGradientBrush`, `RadialGradientBrush`, `GradientStopCollection`, `PathGeometry`, `GeometrySink`, `Layer`, `Bitmap`
- Pure helpers: `rgba`, `rect`, `point`, `size_u`, `pack_point_2f`, `pack_size_u`, `ellipse`, `rounded_rect`, `identity_matrix`, `translation_matrix`, `scale_matrix`, `gradient_stop`

## Verification

Live Windows tests run via [`windows_canvas_tests`](../../tests/canvas/tests/canvas_tests.blood).
