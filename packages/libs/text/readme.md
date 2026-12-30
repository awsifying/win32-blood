# windows_text

DirectWrite wrapper built on COM `IDWriteFactory` and `IDWriteTextFormat` (`DWrite.dll!DWriteCreateFactory` + `@indirect` vtable dispatch).

## API

- `Factory.create_shared()` / `Factory.create_isolated()`
- `Factory.system_font_collection(check_for_updates: bool) -> windows_core.IUnknown`
- `Factory.create_text_format(...)` / `Factory.create_simple_text_format(font_family, font_size) -> TextFormat`
- `TextFormat`: `set_text_alignment(alignment)`, `set_paragraph_alignment(alignment)`, `set_word_wrapping(wrapping)`, `font_size() -> f32`, `as_unknown()`, `close()`
- `Factory.create_text_layout(text, format, max_width, max_height) -> TextLayout`
- `TextLayout`: `metrics() -> DwriteTextMetrics`, `set_max_width`, `set_max_height`, `max_width`, `max_height`, `raw()`, `as_unknown()`, `close()`
- `Factory.as_unknown()` / `Factory.close()`

## Verification

Live Windows tests run via [`windows_text_tests`](../../tests/text/tests/text_tests.blood).
