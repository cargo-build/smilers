use crate::catalog::History;
use anyhow::{Context, Result};
use redb::{Database, ReadableTable, TableDefinition, WriteTransaction};
use std::{
    env, fs,
    io::ErrorKind,
    path::{Path, PathBuf},
};

const COUNTS: TableDefinition<&str, u64> = TableDefinition::new("counts");
const PINS: TableDefinition<u64, &str> = TableDefinition::new("favorites");

pub struct Store(Database);

impl Store {
    pub fn open() -> Result<(Self, History)> {
        let base = env::var_os("XDG_STATE_HOME")
            .map(PathBuf::from)
            .filter(|p| p.is_absolute())
            .or_else(|| env::var_os("HOME").map(|home| PathBuf::from(home).join(".local/state")))
            .context("Missing HOME and XDG_STATE_HOME")?;
        Self::open_at(&base.join("smilers"))
    }

    fn open_at(dir: &Path) -> Result<(Self, History)> {
        fs::create_dir_all(dir)?;
        let db = Database::create(dir.join("usage.redb"))?;
        let tx = db.begin_write()?;
        // Creating both tables and importing in one transaction makes a failed import retryable.
        if tx.list_tables()?.next().is_none() {
            let legacy = match fs::read(dir.join("history.json")) {
                Ok(bytes) => serde_json::from_slice::<History>(&bytes)?,
                Err(e) if e.kind() == ErrorKind::NotFound => History::default(),
                Err(e) => return Err(e.into()),
            };
            write_pins(&tx, &legacy.favorites)?;
            let mut table = tx.open_table(COUNTS)?;
            for (glyph, count) in legacy.counts {
                table.insert(glyph.as_str(), count)?;
            }
        }
        let mut history = History::default();
        for row in tx.open_table(COUNTS)?.iter()? {
            let (glyph, count) = row?;
            history
                .counts
                .insert(glyph.value().to_owned(), count.value());
        }
        for row in tx.open_table(PINS)?.iter()? {
            history.favorites.push(row?.1.value().to_owned());
        }
        tx.commit()?;
        Ok((Self(db), history))
    }

    pub fn record(&self, history: &mut History, glyph: &str) -> Result<()> {
        let next = history.count(glyph).saturating_add(1);
        let tx = self.0.begin_write()?;
        tx.open_table(COUNTS)?.insert(glyph, next)?;
        tx.commit()?;
        history.counts.insert(glyph.to_owned(), next);
        Ok(())
    }

    pub fn toggle(&self, history: &mut History, glyph: &str) -> Result<()> {
        let mut pins = history.favorites.clone();
        if let Some(index) = pins.iter().position(|g| g == glyph) {
            pins.remove(index);
        } else {
            pins.push(glyph.into());
        }
        let tx = self.0.begin_write()?;
        write_pins(&tx, &pins)?;
        tx.commit()?;
        history.favorites = pins;
        Ok(())
    }
}

fn write_pins(tx: &WriteTransaction, pins: &[String]) -> Result<()> {
    let mut table = tx.open_table(PINS)?;
    table.retain(|_, _| false)?;
    for (index, glyph) in pins.iter().enumerate() {
        table.insert(index as u64, glyph.as_str())?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::catalog::{Tab, catalog};

    #[test]
    fn ranking_survives_restart_without_a_recent_limit() -> Result<()> {
        let dir = env::temp_dir().join(format!("smilers-counts-{}", std::process::id()));
        fs::create_dir(&dir)?;
        let all = catalog();
        let (store, mut history) = Store::open_at(&dir)?;
        assert!(history.filter(&all, Tab::Frequent, "").is_empty());
        store.toggle(&mut history, "🐈")?;
        store.toggle(&mut history, "😀")?;
        for _ in 0..3 {
            store.record(&mut history, "👩‍💻")?;
        }
        for item in all.iter().take(55) {
            store.record(&mut history, item.glyph)?;
        }
        store.record(&mut history, "🐈")?;
        store.record(&mut history, "🐈")?;
        drop(store);
        let (store, mut history) = Store::open_at(&dir)?;
        let ranked = history.filter(&all, Tab::Frequent, "");
        assert_eq!(ranked.len(), 57);
        assert_eq!(
            ranked.iter().take(3).map(|e| e.glyph).collect::<Vec<_>>(),
            ["👩‍💻", "🐈", "😀"]
        );
        assert_eq!(history.count("👩‍💻"), 3);
        assert_eq!(history.favorites, ["🐈", "😀"]);
        store.toggle(&mut history, "🐈")?;
        assert_eq!(history.count("🐈"), 2);
        assert_eq!(history.favorites, ["😀"]);
        drop(store);
        fs::remove_dir_all(dir)?;
        Ok(())
    }

    #[test]
    fn import_is_atomic_and_once_only() -> Result<()> {
        let dir = env::temp_dir().join(format!("smilers-import-{}", std::process::id()));
        fs::create_dir(&dir)?;
        let legacy = dir.join("history.json");
        fs::write(&legacy, "{")?;
        assert!(Store::open_at(&dir).is_err());
        fs::write(
            &legacy,
            r#"{"favorites":["😀"],"recent":["🐈"],"counts":{"👩‍💻":5}}"#,
        )?;
        let (store, mut history) = Store::open_at(&dir)?;
        assert_eq!(history.count("🐈"), 0);
        assert_eq!(history.count("👩‍💻"), 5);
        assert_eq!(history.favorites, ["😀"]);
        store.record(&mut history, "👩‍💻")?;
        store.toggle(&mut history, "😀")?;
        drop(store);
        let (store, history) = Store::open_at(&dir)?;
        assert_eq!(history.count("👩‍💻"), 6);
        assert!(history.favorites.is_empty());
        drop(store);
        fs::remove_dir_all(dir)?;
        Ok(())
    }
}
