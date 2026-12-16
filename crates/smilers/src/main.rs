mod catalog;
mod picker;
mod search;
mod store;

use anyhow::{Context, Result};
use gpui::{App, Bounds, QuitMode, WindowBounds, WindowOptions, prelude::*, px, size};
use picker::Picker;
use std::{
    env,
    fs::{self, File},
    io::ErrorKind,
    os::unix::net::UnixDatagram,
    path::PathBuf,
    thread,
};

fn main() -> Result<()> {
    let mut args = env::args_os().skip(1);
    let background = match (args.next(), args.next()) {
        (None, None) => false,
        (Some(flag), None) if flag == "--background" => true,
        _ => anyhow::bail!("Usage: smilers [--background]"),
    };
    let runtime = PathBuf::from(env::var_os("XDG_RUNTIME_DIR").context("Missing XDG_RUNTIME_DIR")?);
    let path = runtime.join("smilers.sock");
    let lock = File::create(runtime.join("smilers.lock"))?;

    if let Err(error) = lock.try_lock() {
        match error {
            fs::TryLockError::WouldBlock if background => return Ok(()),
            fs::TryLockError::WouldBlock => {
                UnixDatagram::unbound()?.send_to(b"toggle", path)?;
                return Ok(());
            }
            fs::TryLockError::Error(e) => return Err(e.into()),
        }
    }
    if let Err(e) = fs::remove_file(&path)
        && e.kind() != ErrorKind::NotFound
    {
        return Err(e.into());
    }
    let server = UnixDatagram::bind(path)?;
    let (tx, rx) = async_channel::bounded(1);
    thread::spawn(move || {
        let mut buffer = [0; 32];
        while let Ok(n) = server.recv(&mut buffer) {
            if &buffer[..n] == b"toggle" && tx.send_blocking(()).is_err() {
                break;
            }
        }
    });
    gpui_platform::application()
        .with_quit_mode(QuitMode::Explicit)
        .run(move |app| {
            app.set_app_identity("smilers", "Smilers");
            open(app, !background);
            app.spawn(async move |cx| {
                while rx.recv().await.is_ok() {
                    cx.update(toggle);
                }
            })
            .detach();
        });
    Ok(())
}

fn toggle(app: &mut App) {
    if let Some(window) = app.windows().first().and_then(|w| w.downcast::<Picker>()) {
        if let Err(e) = window.update(app, Picker::toggle) {
            eprintln!("Cannot toggle picker: {e}");
        }
        return;
    }
    open(app, true);
}

fn open(app: &mut App, show: bool) {
    let bounds = Bounds::centered(None, size(px(480.), px(436.)), app);
    let options = WindowOptions {
        app_id: Some("smilers".into()),
        window_bounds: Some(WindowBounds::Windowed(bounds)),
        titlebar: None,
        linux_window_background: gpui::LinuxWindowBackground::Transparent,
        focus: false,
        show,
        ..Default::default()
    };
    if let Err(e) = app.open_window(options, |window, app| {
        app.new(|cx| Picker::new(show, window, cx))
    }) {
        eprintln!("Cannot open picker: {e}");
        app.quit();
    }
}
