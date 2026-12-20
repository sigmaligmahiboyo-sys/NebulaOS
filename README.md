# Lumen OS (working name): Fedora base, own session, Mint/Windows-style desktop

## Build
./build.sh   (on Fedora, needs ~20 GB free). Test the panel without building:
  sudo dnf install python3-gobject libwnck3 xprop && python3 lumen-panel.py

## Roadmap
1. Phase 1 (this kit): Openbox + picom + Lumen panel/menu + dark theme. Boots to a usable desktop.
2. Phase 2: own app menu with search and favourites, system tray, settings app, icon/GTK theme "Lumen".
3. Phase 3: own WM (python-xlib first, then Rust/C with smithay or wlroots for Wayland), swap in lumen-session.
4. Phase 4: welcome app, installer branding (Anaconda), repo + updates.

## Notes
- Fedora gives you dnf/rpm, current kernel and drivers. Ubuntu is not needed.
- Mint look = bottom panel, green accent, categorised menu. Zorin look = rounded corners, translucency, layout switcher (add later).

## Build on GitHub (no local PC needed)
1. Create a free GitHub repo, upload this whole folder (including the hidden .github folder).
2. Open the Actions tab, pick "Build Lumen ISO", click Run workflow.
3. When it finishes (30-60 min), open the run and download the `lumen-iso` artifact.
