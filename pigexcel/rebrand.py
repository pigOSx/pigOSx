#!/usr/bin/env python3
"""Apply a small, fail-closed branding overlay to GridCraft 0.20.0."""
from pathlib import Path
import shutil
import sys

root = Path(sys.argv[1])
branding = Path(__file__).resolve().parent / "branding"

def change(path, old, new, multiple=False):
    p = root / path
    text = p.read_text()
    count = text.count(old)
    if not count or (count != 1 and not multiple):
        raise SystemExit(f"Source inattendue: {path} ({count} occurrences de {old!r})")
    p.write_text(text.replace(old, new))

channel = "crates/ui-egui/src/channel.rs"
change(channel, '"ai.storyteller.gridcraft"', '"org.caussens.pigexcel"', True)
change(channel, '"GridCraft"', '"pigExcel"', True)
change(channel, 'matches!(channel, Channel::Stable)', '{ let _ = channel; false }')
change(channel, 'assert!(stable_services_for(Channel::Stable));', 'assert!(!stable_services_for(Channel::Stable));')
change(channel, '_ => env!("CARGO_PKG_VERSION"),', '_ => "0.1.0",')
change(channel, 'env!("CARGO_PKG_VERSION")', '"0.1.0"', True) if 'env!("CARGO_PKG_VERSION")' in (root/channel).read_text() else None
change("apps/gridcraft/src/app_dirs.rs", '"gridcraft"', '"pigexcel"', True)
change("crates/mcp/src/control_auth.rs", '"gridcraft"', '"pigexcel"', True)
change("crates/ui-egui/src/framework.rs", 'id: "gridcraft", name: "GridCraft", version: env!("CARGO_PKG_VERSION")', 'id: "pigexcel", name: "pigExcel", version: crate::channel::version()')
change("apps/gridcraft/src/main.rs", 'if !nightly\n        && let Some(done) = craft_update::self_update::finish', 'if gridcraft_ui_egui::channel::stable_services_allowed()\n        && let Some(done) = craft_update::self_update::finish')
change("apps/gridcraft/src/main.rs", 'env!("GRIDCRAFT_BUILT_VERSION"));\n        let _ = writeln!', '"0.1.0");\n        let _ = writeln!')
change("apps/gridcraft/src/main.rs", 'println!("GridCraft {}",', 'println!("pigExcel {}",')
change("crates/ui-egui/src/app/prefs.rs", 'GridCraft Nightly is updated by ArtCraft Launcher.', 'pigExcel : mises à jour distribuées par pigOSx. Pour cette version pilote, utilisez le prochain paquet validé.')
change("crates/ui-egui/src/dialogs/about.rs", 'A clean-room, open-source, Rust-native spreadsheet. Part of ArtCraft.', 'Le tableur de pigOSx — basé sur GridCraft 0.20.0, projet libre des contributeurs ArtCraft.')
# Translate original labels without changing lookup keys.
for p in (root/"crates/ui-egui/src/i18n").glob("*.rs"):
    s=p.read_text()
    s2=s.replace('=> "À propos de GridCraft"', '=> "À propos de pigExcel"').replace('=> "À propos de\\nGridCraft"', '=> "À propos de\\npigExcel"')
    if s2 != s: p.write_text(s2)
for size in (128, 256):
    shutil.copyfile(branding/f"pigexcel-{size}.png", root/f"assets/app-icon/hicolor/{size}x{size}/apps/ai.storyteller.gridcraft.png")
shutil.copyfile(branding/"pigexcel-512.png", root/"assets/app-icon/gridcraft-macos-512.png")
with (root/"ATTRIBUTION.md").open("a") as f:
    f.write("\nPigExcel overlay: original pigOSx pigExcel icon, created for Jean from his pigWord icon; replaces the runtime desktop icon.\n")
print("Identité pigExcel appliquée.")
