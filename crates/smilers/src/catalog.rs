use anyhow::{Context, Result};
use serde::{Deserialize, Serialize};
use std::{
    cmp::Reverse,
    collections::BTreeMap,
    env, fs,
    io::ErrorKind,
    path::{Path, PathBuf},
};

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

#[derive(Default, Serialize, Deserialize)]
pub struct History {
    pub favorites: Vec<String>,
    recent: Vec<String>,
    #[serde(default)]
    counts: BTreeMap<String, u64>,
}

#[derive(Clone, Copy, PartialEq)]
pub enum Tab {
    All,
    Favorites,
    Frequent,
    Recent,
    Group(usize),
}

pub fn state_path() -> Result<PathBuf> {
    let base = env::var_os("XDG_STATE_HOME")
        .map(PathBuf::from)
        .filter(|p| p.is_absolute())
        .or_else(|| env::var_os("HOME").map(|home| PathBuf::from(home).join(".local/state")))
        .context("Missing HOME and XDG_STATE_HOME")?;
    Ok(base.join("smilers/history.json"))
}

impl History {
    pub fn load(path: &Path) -> Result<Self> {
        match fs::read(path) {
            Ok(bytes) => Ok(serde_json::from_slice(&bytes)?),
            Err(e) if e.kind() == ErrorKind::NotFound => Ok(Self::default()),
            Err(e) => Err(e.into()),
        }
    }

    pub fn save(&self, path: &Path) -> Result<()> {
        fs::create_dir_all(path.parent().context("missing state directory")?)?;
        let temp = path.with_extension("tmp");
        fs::write(&temp, serde_json::to_vec(self)?)?;
        fs::rename(temp, path)?;
        Ok(())
    }

    pub fn toggle(&mut self, glyph: &str) {
        if let Some(i) = self.favorites.iter().position(|v| v == glyph) {
            self.favorites.remove(i);
        } else {
            self.favorites.push(glyph.into());
        }
    }

    pub fn count(&self, glyph: &str) -> u64 {
        self.counts.get(glyph).copied().unwrap_or(0)
    }

    pub fn remember(&mut self, glyph: &str) {
        let count = self.counts.entry(glyph.into()).or_insert(0);
        *count = count.saturating_add(1);
        self.recent.retain(|v| v != glyph);
        self.recent.insert(0, glyph.into());
        self.recent.truncate(36);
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
                    Tab::Recent => self.recent.iter().any(|f| f == e.glyph),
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
            let priority = if tab == Tab::Recent {
                &self.recent
            } else {
                &self.favorites
            };
            rows.sort_by_cached_key(|e| {
                (
                    e.glyph != query && e.label != query,
                    priority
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
    fn frequency_is_independent_of_favorites_and_recency() -> Result<()> {
        let mut history: History = serde_json::from_str(r#"{"favorites":["😀"],"recent":["🐈"]}"#)?;
        let all = catalog();
        assert!(history.filter(&all, Tab::Frequent, "").is_empty());
        for glyph in ["👩‍💻", "🐈", "👩‍💻", "😀"] {
            history.remember(glyph);
        }
        let ranked = history.filter(&all, Tab::Frequent, "");
        assert_eq!(
            ranked.iter().map(|e| e.glyph).collect::<Vec<_>>(),
            ["👩‍💻", "😀", "🐈"]
        );
        for item in all.iter().take(40) {
            history.remember(item.glyph);
        }
        assert!(!history.recent.iter().any(|e| e == "👩‍💻"));
        assert_eq!(history.count("👩‍💻"), 2);
        Ok(())
    }

    #[test]
    fn pins_and_recents_have_independent_order() {
        let all = catalog();
        let mut history = History::default();
        history.toggle("🐈");
        history.toggle("😀");
        history.remember("😀");
        history.remember("🐈");
        history.remember("😀");
        let glyphs = |tab| {
            history
                .filter(&all, tab, "")
                .into_iter()
                .map(|e| e.glyph)
                .collect::<Vec<_>>()
        };
        assert_eq!(glyphs(Tab::Favorites), ["🐈", "😀"]);
        assert_eq!(glyphs(Tab::Recent), ["😀", "🐈"]);
        assert_eq!(glyphs(Tab::All).len(), all.len());
        for item in all.iter().take(40) {
            history.remember(item.glyph);
        }
        assert_eq!(history.recent.len(), 36);
        assert_eq!(history.favorites, ["🐈", "😀"]);
    }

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
    #[test]
    fn persistence() -> Result<()> {
        let dir = env::temp_dir().join(format!("smilers-{}", std::process::id()));
        fs::create_dir(&dir)?;
        let path = dir.join("history.json");
        let mut history = History::load(&path)?;
        history.toggle("👩‍💻");
        history.remember("🐈");
        history.remember("🐈");
        history.save(&path)?;
        let mut history = History::load(&path)?;
        fs::write(&path, "{")?;
        assert!(History::load(&path).is_err());
        fs::remove_file(path)?;
        fs::remove_dir(dir)?;
        assert_eq!(history.filter(&catalog(), Tab::All, "")[0].glyph, "👩‍💻");
        history.toggle("👩‍💻");
        assert!(history.favorites.is_empty());
        assert_eq!(history.recent, ["🐈"]);
        assert_eq!(history.count("🐈"), 2);
        Ok(())
    }
}
