// Aplicativo Windows da Freya.
// Gerencia o Freya Core local (sidecar), fica na bandeja do sistema e abre
// a mesma interface web usada no navegador.

use tauri::{
    menu::{Menu, MenuItem},
    tray::TrayIconBuilder,
    Manager,
};
use tauri_plugin_shell::ShellExt;

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_autostart::init(
            tauri_plugin_autostart::MacosLauncher::LaunchAgent,
            None,
        ))
        .plugin(tauri_plugin_shell::init())
        .setup(|app| {
            // Inicia o Freya Core empacotado junto do aplicativo.
            let sidecar = app
                .shell()
                .sidecar("freya-core")
                .expect("freya-core sidecar não encontrado");
            let (_rx, _child) = sidecar.spawn().expect("falha ao iniciar o Freya Core");

            let open = MenuItem::with_id(app, "open", "Abrir Freya", true, None::<&str>)?;
            let quit = MenuItem::with_id(app, "quit", "Sair", true, None::<&str>)?;
            let menu = Menu::with_items(app, &[&open, &quit])?;
            TrayIconBuilder::new()
                .menu(&menu)
                .on_menu_event(|app, event| match event.id.as_ref() {
                    "open" => {
                        if let Some(window) = app.get_webview_window("main") {
                            let _ = window.show();
                            let _ = window.set_focus();
                        }
                    }
                    "quit" => app.exit(0),
                    _ => {}
                })
                .build(app)?;
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("erro ao rodar a Freya");
}
