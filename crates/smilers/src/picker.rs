use crate::{
    catalog::{Emoji, History, Tab, catalog},
    search::SearchField,
    store::Store,
};
use gpui::{
    ClipboardItem, Context, Entity, KeyDownEvent, MouseButton, ScrollWheelEvent, Window, div,
    prelude::*, px, rgb,
};

const COLUMNS: usize = 9;
const PAGE: usize = COLUMNS * 5;
const TABS: [(Tab, &str, &str); 12] = [
    (Tab::All, "All", "All emoji"),
    (Tab::Favorites, "★", "Favorites"),
    (Tab::Frequent, "📊", "Most used"),
    (Tab::Group(0), "😀", "Smileys"),
    (Tab::Group(1), "👋", "People"),
    (Tab::Group(3), "🐻", "Nature"),
    (Tab::Group(4), "🍉", "Food"),
    (Tab::Group(5), "🚀", "Travel"),
    (Tab::Group(6), "🎯", "Activities"),
    (Tab::Group(7), "💡", "Objects"),
    (Tab::Group(8), "💜", "Symbols"),
    (Tab::Group(9), "🏁", "Flags"),
];

pub struct Picker {
    input: Entity<SearchField>,
    all: Vec<Emoji>,
    rows: Vec<Emoji>,
    history: History,
    store: Option<Store>,
    error: Option<String>,
    tab: Tab,
    selected: usize,
    shown: bool,
}

impl Picker {
    pub fn new(shown: bool, window: &mut Window, cx: &mut Context<Self>) -> Self {
        if let Some(specs) = window.gpu_specs() {
            eprintln!("Smilers GPU: {}", specs.device_name);
        }
        let input = cx.new(SearchField::new);
        let focus = input.read(cx).focus.clone();
        focus.focus(window, cx);
        cx.subscribe(&input, |this, _, _, cx| {
            this.tab = Tab::All;
            this.refresh(cx);
        })
        .detach();
        cx.observe_window_activation(window, |this, window, _| {
            if !window.is_window_active() {
                this.hide(window)
            }
        })
        .detach();
        let (store, history, error) = match Store::open() {
            Ok((store, data)) => (Some(store), data, None),
            Err(e) => (
                None,
                History::default(),
                Some(format!("Cannot load history: {e}")),
            ),
        };
        let all = catalog();
        let rows = history.filter(&all, Tab::All, "");
        Self {
            input,
            all,
            rows,
            history,
            store,
            error,
            tab: Tab::All,
            selected: 0,
            shown,
        }
    }

    fn hide(&mut self, window: &mut Window) {
        self.shown = false;
        window.set_visible(false);
    }

    pub fn toggle(&mut self, window: &mut Window, cx: &mut Context<Self>) {
        if self.shown {
            self.hide(window);
            return;
        }
        self.shown = true;
        self.input.update(cx, |field, cx| field.reset(cx));
        let focus = self.input.read(cx).focus.clone();
        focus.focus(window, cx);
        window.set_visible(true);
        cx.notify();
    }

    fn refresh(&mut self, cx: &mut Context<Self>) {
        self.rows = self
            .history
            .filter(&self.all, self.tab, self.input.read(cx).text());
        self.selected = 0;
        cx.notify();
    }

    fn favorite(&mut self, e: Emoji, cx: &mut Context<Self>) {
        let Some(store) = &self.store else {
            return;
        };
        if let Err(e) = store.toggle(&mut self.history, e.glyph) {
            self.error = Some(format!("Cannot save favorite: {e}"));
            cx.notify();
            return;
        }
        self.error = None;
        let old = self.selected;
        self.refresh(cx);
        self.selected = self
            .rows
            .iter()
            .position(|row| row.glyph == e.glyph)
            .unwrap_or(old.min(self.rows.len().saturating_sub(1)));
    }

    fn copy(&mut self, e: Emoji, window: &mut Window, cx: &mut Context<Self>) {
        cx.write_to_clipboard(ClipboardItem::new_string(e.glyph.to_owned()));
        if let Some(store) = &self.store {
            self.error = store
                .record(&mut self.history, e.glyph)
                .err()
                .map(|e| format!("Cannot save count: {e}"));
        }
        self.hide(window);
    }

    fn navigate(&mut self, delta: isize, cx: &mut Context<Self>) {
        self.selected = self
            .selected
            .saturating_add_signed(delta)
            .min(self.rows.len().saturating_sub(1));
        cx.notify();
    }

    fn key(&mut self, event: &KeyDownEvent, window: &mut Window, cx: &mut Context<Self>) {
        let key = &event.keystroke;
        let item = self.rows.get(self.selected).copied();
        match key.key.as_str() {
            "escape" => self.hide(window),
            "enter" => {
                if let Some(e) = item {
                    self.copy(e, window, cx)
                }
            }
            "d" if key.modifiers.control => {
                if let Some(e) = item {
                    self.favorite(e, cx)
                }
            }
            "up" => self.navigate(-(COLUMNS as isize), cx),
            "down" => self.navigate(COLUMNS as isize, cx),
            "left" if !key.modifiers.control => self.navigate(-1, cx),
            "right" if !key.modifiers.control => self.navigate(1, cx),
            "pageup" => self.navigate(-(PAGE as isize), cx),
            "pagedown" => self.navigate(PAGE as isize, cx),
            _ => return,
        }
        cx.stop_propagation();
        window.prevent_default();
    }

    fn tile(&self, i: usize, e: Emoji, cx: &Context<Self>) -> impl IntoElement {
        let pinned = self.history.favorites.iter().any(|g| g == e.glyph);
        div()
            .id(("emoji", i))
            .relative()
            .flex()
            .items_center()
            .justify_center()
            .size(px(50.))
            .rounded_lg()
            .text_size(px(29.))
            .cursor_pointer()
            .when(self.selected == i, |d| d.bg(rgb(0x504070)))
            .hover(|d| d.bg(rgb(0x39374e)))
            .on_click(cx.listener(move |this, _, window, cx| this.copy(e, window, cx)))
            .on_mouse_down(
                MouseButton::Right,
                cx.listener(move |this, _, _, cx| this.favorite(e, cx)),
            )
            .child(div().font_family("Noto Color Emoji").child(e.glyph))
            .when(self.tab == Tab::Frequent, |d| {
                d.child(
                    div()
                        .absolute()
                        .bottom_0()
                        .right_0()
                        .rounded_sm()
                        .px_1()
                        .bg(rgb(0x413856))
                        .text_size(px(11.))
                        .child(self.history.count(e.glyph).to_string()),
                )
            })
            .when(pinned, |d| {
                d.child(
                    div()
                        .absolute()
                        .top_0()
                        .right_0()
                        .text_size(px(12.))
                        .text_color(rgb(0xffcf67))
                        .child("★"),
                )
            })
    }
}

impl Render for Picker {
    fn render(&mut self, _: &mut Window, cx: &mut Context<Self>) -> impl IntoElement {
        let page = self.selected / PAGE;
        let start = page * PAGE;
        let name = TABS.iter().find(|t| t.0 == self.tab).expect("known tab").2;
        let label = self
            .rows
            .get(self.selected)
            .map_or("No matches", |e| e.label);
        let header = format!("{name}   ·   {}", self.rows.len());
        let pages = format!("{} / {}", page + 1, self.rows.len().div_ceil(PAGE).max(1));
        let tabs = TABS.iter().enumerate().map(|(i, &(tab, icon, _))| {
            div()
                .id(("tab", i))
                .size(px(34.))
                .flex()
                .justify_center()
                .items_center()
                .text_size(px(if i == 0 { 14. } else { 19. }))
                .rounded_md()
                .cursor_pointer()
                .when(self.tab == tab, |d| d.bg(rgb(0x51417a)))
                .hover(|d| d.bg(rgb(0x39374e)))
                .on_click(cx.listener(move |this, _, _, cx| {
                    this.tab = tab;
                    this.refresh(cx)
                }))
                .when(matches!(tab, Tab::Frequent | Tab::Group(_)), |d| {
                    d.font_family("Noto Color Emoji")
                })
                .child(icon)
        });
        let tiles = self
            .rows
            .iter()
            .copied()
            .enumerate()
            .skip(start)
            .take(PAGE)
            .map(|(i, e)| self.tile(i, e, cx));
        let panel = div()
            .w(px(450.))
            .flex()
            .flex_col()
            .gap(px(5.))
            .child(self.input.clone())
            .child(div().flex().justify_between().children(tabs))
            .child(
                div()
                    .flex()
                    .justify_between()
                    .text_color(rgb(0xcab9fd))
                    .text_size(px(13.))
                    .child(header)
                    .child(pages),
            )
            .child(
                div()
                    .h(px(250.))
                    .flex()
                    .flex_wrap()
                    .content_start()
                    .children(tiles)
                    .when(self.rows.is_empty(), |d| {
                        d.child(
                            div()
                                .size_full()
                                .flex()
                                .items_center()
                                .justify_center()
                                .child(match self.tab {
                                    Tab::Favorites => "Right-click an emoji to pin it",
                                    Tab::Frequent => "Copy emoji to build your ranking",
                                    _ => "No matches",
                                }),
                        )
                    }),
            )
            .child(
                div()
                    .overflow_hidden()
                    .whitespace_nowrap()
                    .text_size(px(14.))
                    .child(self.error.clone().unwrap_or_else(|| label.to_owned())),
            )
            .child(div().text_size(px(12.)).text_color(rgb(0xaaa6bf)).child(
                "Enter  Copy       Ctrl+D  Favorite       PgUp / PgDn  Pages       Esc  Close",
            ));
        div()
            .size_full()
            .flex()
            .items_center()
            .justify_center()
            .bg(rgb(0x191922))
            .text_color(rgb(0xf1edff))
            .capture_key_down(cx.listener(Self::key))
            .on_scroll_wheel(cx.listener(|this, event: &ScrollWheelEvent, _, cx| {
                let y = event.delta.pixel_delta(px(20.)).y;
                if y != px(0.) {
                    this.navigate(
                        if y > px(0.) {
                            -(PAGE as isize)
                        } else {
                            PAGE as isize
                        },
                        cx,
                    )
                }
            }))
            .child(panel)
    }
}
