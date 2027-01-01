#!/usr/bin/env python3
"""Pinned DeckCraft 0.21.0 overlay. Abort on source drift."""
from pathlib import Path
import shutil
import sys
root=Path(sys.argv[1])
branding=Path(__file__).resolve().parent/"branding"
def change(path, old, new, multiple=False):
    p=root/path
    s=p.read_text()
    n=s.count(old)
    if not n or (n!=1 and not multiple):
        raise SystemExit(f"Source inattendue: {path} ({n} occurrences de {old!r})")
    p.write_text(s.replace(old,new))
oswin="crates/ui-egui/src/os_window.rs"
change(oswin, '"ai.storyteller.deckcraft"', '"org.caussens.pigslides"')
change(oswin, '"DeckCraft"', '"pigSlides"')
change(oswin, 'matches!(identity, LaunchIdentity::Stable)', '{ let _ = identity; false }')
change(oswin, 'assert!(stable_services_for(LaunchIdentity::Stable));','assert!(!stable_services_for(LaunchIdentity::Stable));')
flavor="crates/ui-egui/src/flavor.rs"
change(flavor,'"DeckCraft"','"pigSlides"',True)
change(flavor,'env!("DECKCRAFT_BUILT_VERSION")','if is_nightly() { env!("DECKCRAFT_BUILT_VERSION") } else { "0.1.0" }')
change(flavor,'assert!(super::version().starts_with(env!("CARGO_PKG_VERSION").split(\'-\').next().unwrap_or_default()));','if !super::is_nightly() { assert_eq!(super::version(), "0.1.0"); }')
change("apps/deckcraft/src/platform_dir.rs",'join("deckcraft")','join("pigslides")')
change("apps/deckcraft/src/app_dirs.rs",'join("deckcraft")','join("pigslides")',True)
change("crates/engine/src/recovery.rs",'"deckcraft/recovery"','"pigslides/recovery"')
change("crates/engine/src/spell.rs",'"deckcraft/dictionaries"','"pigslides/dictionaries"',True)
main="apps/deckcraft/src/main.rs"
change(main,'id: "deckcraft",','id: "pigslides",')
change(main,'version: env!("CARGO_PKG_VERSION"),','version: deckcraft_ui_egui::flavor::version(),')
change(main,'println!("deckcraft {}", env!("CARGO_PKG_VERSION"));','println!("pigslides {}", deckcraft_ui_egui::flavor::version());')
change(main,'if !nightly\n        && let Some(done) = craft_update::self_update::finish','if deckcraft_ui_egui::os_window::stable_services_allowed()\n        && let Some(done) = craft_update::self_update::finish')
change(main,'if !nightly && let Location::Dir(dir) = &settings_location','if deckcraft_ui_egui::os_window::stable_services_allowed() && let Location::Dir(dir) = &settings_location')
change(main,'if !nightly {\n                // Nightly is managed by ArtCraft Launcher: no self-update prompt or stable feed.','if deckcraft_ui_egui::os_window::stable_services_allowed() {\n                // pigOSx gère les paquets de ce fork.')
change("crates/ui-egui/src/dialogs/updates_ui.rs","DeckCraft Nightly is updated by ArtCraft Launcher","pigSlides : les mises à jour seront distribuées par pigOSx.")
about="crates/ui-egui/src/dialogs/about.rs"
change(about,'Presentations and slide shows, rebuilt from scratch in pure Rust.','pigSlides — présentations pigOSx, basé sur DeckCraft 0.21.0.')
change(about,'AboutImage, AboutInfo','AboutInfo')
change(about,')\n    .mark(AboutImage::svg(crate::flavor::app_name(), include_bytes!("../../../../assets/app-icon/deckcraft-mark.svg")));',');')
for size in (128,256):
    shutil.copyfile(branding/f"pigslides-{size}.png",root/f"assets/app-icon/hicolor/{size}x{size}/apps/ai.storyteller.deckcraft.png")
with (root/"ATTRIBUTION.md").open("a") as f:
    f.write("\nPigSlides overlay: original pigOSx pigSlides icon, created for pigOSx from the pigWord mascot; replaces the runtime desktop icon.\n")
print("Identité pigSlides appliquée.")
