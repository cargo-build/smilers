use serde::Deserialize;
use std::{cmp::Reverse, collections::HashMap};

#[derive(Clone, Copy, Debug)]
pub struct Emoji {
    pub group: usize,
    pub glyph: &'static str,
    pub label: &'static str,
    tags: &'static str,
}

pub fn catalog() -> Vec<Emoji> {
    include_str!("../data/emoji.tsv")
        .lines()
        .map(|line| {
            let mut fields = line.split('\t');
            Emoji {
                group: fields
                    .next()
                    .and_then(|v| v.parse().ok())
                    .expect("embedded group"),
                glyph: fields.next().expect("embedded glyph"),
                label: fields.next().expect("embedded label"),
                tags: fields.next().expect("embedded tags"),
            }
        })
        .collect()
}

#[derive(Default, Deserialize)]
pub struct History {
    pub favorites: Vec<String>,
    #[serde(default)]
    pub counts: HashMap<String, u64>,
}

#[derive(Clone, Copy, PartialEq)]
pub enum Tab {
    All,
    Favorites,
    Frequent,
    Group(usize),
}

impl History {
    pub fn count(&self, glyph: &str) -> u64 {
        self.counts.get(glyph).copied().unwrap_or(0)
    }

    pub fn filter(&self, all: &[Emoji], tab: Tab, query: &str) -> Vec<Emoji> {
        let query = query.trim().to_lowercase().replace('ё', "е");
        let mut rows: Vec<_> = all
            .iter()
            .copied()
            .filter(|e| {
                let visible = match tab {
                    Tab::All => true,
                    Tab::Favorites => self.favorites.iter().any(|f| f == e.glyph),
                    Tab::Frequent => self.count(e.glyph) > 0,
                    Tab::Group(group) => e.group == group,
                };
                visible
                    && query
                        .split_whitespace()
                        .all(|q| e.glyph.contains(q) || e.label.contains(q) || e.tags.contains(q))
            })
            .collect();
        if tab == Tab::Frequent {
            rows.sort_by_cached_key(|e| Reverse(self.count(e.glyph)));
        } else if !matches!(tab, Tab::Group(_))
            && (!query.is_empty() || tab != Tab::All || !self.favorites.is_empty())
        {
            rows.sort_by_cached_key(|e| {
                (
                    e.glyph != query && e.label != query,
                    self.favorites
                        .iter()
                        .position(|g| g == e.glyph)
                        .unwrap_or(usize::MAX),
                )
            });
        }
        rows
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn search() {
        assert_eq!(
            History::default().filter(&catalog(), Tab::All, "cat")[0].glyph,
            "🐈"
        );
        let all = catalog();
        assert_eq!(all.len(), 1914);
        for term in ["КОТ", "cat", "🐈"] {
            assert!(
                History::default()
                    .filter(&all, Tab::All, term)
                    .iter()
                    .any(|e| e.glyph == "🐈")
            );
        }
        assert!(
            History::default()
                .filter(&all, Tab::Group(0), "🐈")
                .is_empty()
        );
    }
}
