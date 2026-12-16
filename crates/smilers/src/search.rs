//! Single-line catalogue search using GPUI's platform text input.

use std::ops::Range;

use gpui::{
    Bounds, ClipboardItem, Context, ElementInputHandler, EntityInputHandler, EventEmitter,
    FocusHandle, IntoElement, KeyDownEvent, MouseButton, Pixels, Point, Render, UTF16Selection,
    Window, canvas, div, prelude::*, px, rgb, utf8_to_utf16_offset, utf16_to_utf8_offset,
};
use unicode_segmentation::UnicodeSegmentation;

pub(crate) struct SearchChanged;

pub(crate) struct SearchField {
    text: String,
    selection: Range<usize>,
    marked: Option<Range<usize>>,
    pub focus: FocusHandle,
}

impl EventEmitter<SearchChanged> for SearchField {}

impl SearchField {
    pub fn new(cx: &mut Context<Self>) -> Self {
        Self {
            text: String::new(),
            selection: 0..0,
            marked: None,
            focus: cx.focus_handle(),
        }
    }

    pub fn reset(&mut self, cx: &mut Context<Self>) {
        self.replace(0..self.text.len(), "", cx);
    }

    pub fn text(&self) -> &str {
        &self.text
    }

    fn utf8_range(&self, range: Range<usize>) -> Range<usize> {
        let start = utf16_to_utf8_offset(&self.text, range.start);
        let end = utf16_to_utf8_offset(&self.text, range.end);
        start.min(end)..end
    }

    fn utf16_range(&self, bytes: Range<usize>) -> Range<usize> {
        utf8_to_utf16_offset(&self.text, bytes.start)..utf8_to_utf16_offset(&self.text, bytes.end)
    }

    fn replace(&mut self, range: Range<usize>, text: &str, cx: &mut Context<Self>) {
        let text = text.replace(['\r', '\n'], " ");
        let end = range.start + text.len();
        self.text.replace_range(range, &text);
        self.selection = end..end;
        self.marked = None;
        cx.emit(SearchChanged);
        cx.notify();
    }

    fn move_to(&mut self, position: usize, cx: &mut Context<Self>) {
        self.selection = position..position;
        cx.notify();
    }

    fn key_down(&mut self, event: &KeyDownEvent, _window: &mut Window, cx: &mut Context<Self>) {
        let key = &event.keystroke;
        let shortcut = key.modifiers.control || key.modifiers.platform;
        if shortcut {
            match key.key.as_str() {
                "a" => {
                    self.selection = 0..self.text.len();
                    cx.notify();
                }
                "c" | "x" if !self.selection.is_empty() => {
                    cx.write_to_clipboard(ClipboardItem::new_string(
                        self.text[self.selection.clone()].to_owned(),
                    ));
                    if key.key == "x" {
                        self.replace(self.selection.clone(), "", cx);
                    }
                }
                "v" => {
                    if let Some(text) = cx.read_from_clipboard().and_then(|item| item.text()) {
                        self.replace(self.selection.clone(), &text, cx);
                    }
                }
                _ => return,
            }
            cx.stop_propagation();
            return;
        }
        let start = self.selection.start;
        let end = self.selection.end;
        let previous = self.text[..start]
            .grapheme_indices(true)
            .next_back()
            .map_or(0, |(i, _)| i);
        let next = self.text[end..]
            .graphemes(true)
            .next()
            .map_or(end, |part| end + part.len());
        match key.key.as_str() {
            "backspace" => {
                let from = if self.selection.is_empty() {
                    previous
                } else {
                    start
                };
                self.replace(from..end, "", cx);
            }
            "delete" => {
                let to = if self.selection.is_empty() { next } else { end };
                self.replace(start..to, "", cx);
            }
            "home" => self.move_to(0, cx),
            "end" => self.move_to(self.text.len(), cx),
            _ => return,
        }
        cx.stop_propagation();
    }
}

impl EntityInputHandler for SearchField {
    fn text_for_range(
        &mut self,
        range: Range<usize>,
        actual_range: &mut Option<Range<usize>>,
        _window: &mut Window,
        _cx: &mut Context<Self>,
    ) -> Option<String> {
        let bytes = self.utf8_range(range);
        *actual_range = Some(self.utf16_range(bytes.clone()));
        Some(self.text[bytes].to_owned())
    }

    fn selected_text_range(
        &mut self,
        _ignore_disabled_input: bool,
        _window: &mut Window,
        _cx: &mut Context<Self>,
    ) -> Option<UTF16Selection> {
        Some(UTF16Selection {
            range: self.utf16_range(self.selection.clone()),
            reversed: false,
        })
    }

    fn marked_text_range(
        &self,
        _window: &mut Window,
        _cx: &mut Context<Self>,
    ) -> Option<Range<usize>> {
        self.marked.clone().map(|bytes| self.utf16_range(bytes))
    }

    fn unmark_text(&mut self, _window: &mut Window, _cx: &mut Context<Self>) {
        self.marked = None;
    }

    fn replace_text_in_range(
        &mut self,
        range: Option<Range<usize>>,
        text: &str,
        _window: &mut Window,
        cx: &mut Context<Self>,
    ) {
        let target = range
            .map(|range| self.utf8_range(range))
            .or_else(|| self.marked.clone())
            .unwrap_or_else(|| self.selection.clone());
        self.replace(target, text, cx);
    }

    fn replace_and_mark_text_in_range(
        &mut self,
        range: Option<Range<usize>>,
        text: &str,
        selected: Option<Range<usize>>,
        _window: &mut Window,
        cx: &mut Context<Self>,
    ) {
        let target = range
            .map(|range| self.utf8_range(range))
            .or_else(|| self.marked.clone())
            .unwrap_or_else(|| self.selection.clone());
        let start = target.start;
        self.replace(target, text, cx);
        if !text.is_empty() {
            self.marked = Some(start..self.selection.end);
        }
        if let Some(range) = selected {
            let selection_start = start + utf16_to_utf8_offset(text, range.start);
            let selection_end = start + utf16_to_utf8_offset(text, range.end);
            self.selection = selection_start.min(selection_end)..selection_end;
        }
    }

    fn bounds_for_range(
        &mut self,
        _range: Range<usize>,
        bounds: Bounds<Pixels>,
        _window: &mut Window,
        _cx: &mut Context<Self>,
    ) -> Option<Bounds<Pixels>> {
        Some(bounds)
    }

    fn character_index_for_point(
        &mut self,
        _point: Point<Pixels>,
        _window: &mut Window,
        _cx: &mut Context<Self>,
    ) -> Option<usize> {
        Some(utf8_to_utf16_offset(&self.text, self.selection.end))
    }
}

impl Render for SearchField {
    fn render(&mut self, window: &mut Window, cx: &mut Context<Self>) -> impl IntoElement {
        let focused = self.focus.is_focused(window);
        let field = cx.entity();
        let input_focus = self.focus.clone();
        let start = self.selection.start;
        let end = self.selection.end;
        let text = div()
            .flex()
            .items_center()
            .overflow_hidden()
            .whitespace_nowrap()
            .child(self.text[..start].to_owned())
            .when(!self.selection.is_empty(), |row| {
                row.child(
                    div()
                        .bg(rgb(0x514486))
                        .child(self.text[start..end].to_owned()),
                )
            })
            .when(focused && start == end, |row| {
                row.child(div().w(px(1.)).h(px(20.)).bg(rgb(0xc4adff)).flex_shrink_0())
            })
            .child(self.text[end..].to_owned())
            .when(self.text.is_empty(), |row| {
                row.child(div().text_color(rgb(0xa5a3b8)).child("Search emoji…"))
            });
        div()
            .id("catalogue-search")
            .relative()
            .h(px(40.))
            .w_full()
            .px_3()
            .flex()
            .items_center()
            .rounded_md()
            .border_1()
            .border_color(rgb(if focused { 0x735dc1 } else { 0x383744 }))
            .bg(rgb(0x23232f))
            .cursor_text()
            .key_context("SmilersSearch")
            .track_focus(&self.focus)
            .on_key_down(cx.listener(Self::key_down))
            .on_mouse_down(
                MouseButton::Left,
                cx.listener(|field, _, window, cx| {
                    field.focus.focus(window, cx);
                    field.move_to(field.text.len(), cx);
                }),
            )
            .child(text)
            .child(
                canvas(
                    |_, _, _| (),
                    move |bounds, (), window, cx| {
                        window.handle_input(
                            &input_focus,
                            ElementInputHandler::new(bounds, field),
                            cx,
                        );
                    },
                )
                .absolute()
                .size_full(),
            )
    }
}
