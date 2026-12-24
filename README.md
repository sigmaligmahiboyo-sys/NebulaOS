# NebulaOS

A friendly Linux distro (Debian 13 + Nebula DE) you build from GitHub with no setup on your computer.

- Familiar desktop with a dock, Files, Settings, Firefox and an app store (Software + Flathub)
- Wi-Fi, graphics, sound and Bluetooth firmware included, so drivers work out of the box
- Graphical installer (Calamares) and a Welcome app so you do not need a terminal

## How to build the ISO on GitHub

1. Create a new repository on github.com (Add file > Upload files works for normal folders).
2. Upload everything from this folder, keeping the same folder structure.
   The `.github/workflows/build-iso.yml` file must be at exactly that path. If your upload
   skips the hidden `.github` folder, use Add file > Create new file, type
   `.github/workflows/build-iso.yml` as the name and paste the contents.
3. Open the **Actions** tab. If asked, click **I understand my workflows, enable them**.
4. Pick **Build NebulaOS ISO** on the left, then **Run workflow** > **Run workflow**.
5. Wait about 40-90 minutes. When the run turns green, open it and download **nebulaos-iso**
   from the **Artifacts** section at the bottom. Unzip it to get `nebulaos-YYYYMMDD-amd64.iso`.
6. If the run fails, open it and download the **build-log** artifact to see why.

## Try it

- Virtual machine: create a VM in VirtualBox or VMware with 4 GB RAM and attach the ISO.
- Real PC: write the ISO to a USB stick with Balena Etcher or Rufus, then boot from the stick.
- In the live session, click **Install NebulaOS** in the Welcome window.

## Only in NebulaOS

- Vibes: one click changes the wallpaper, accent colour and terminal colours together.
- Sky painter: "New sky" in quick settings makes a wallpaper nobody else has.
- Nova: a small companion on the taskbar who reacts to your computer and gives tips.
- Desktop clock and sticky note widgets, and a 25 minute focus timer.
- Sums and settings shortcuts typed straight into the start menu.
- Move or resize the taskbar, put window buttons on the left, choose corner roundness.

## Installer choices

The installer has pages for your look, taskbar layout, more desktops (KDE Plasma, GNOME, Xfce and others) and extra apps. Click items to tick them. Desktops and apps are downloaded while installing, so they need internet, and several desktops need a bigger disk (give a VM 40 GB). Pick your desktop on the login screen.

## Make the desktop yours

Drag icons and widgets anywhere. Right-click the desktop to add widgets (clock, sticky note, system monitor, music, weather, calendar), or right-click a widget to remove it. In Settings you can put the taskbar on any side, hide it, and choose where each part of it sits.

## Advanced customise and wallpapers
Settings > **Advanced customise**: title bar and button size, window colour, font, icons, pointer, window behaviour, taskbar gap, roundness, solidness and icon size, and the start menu.
Settings > **Appearance**: search for free photos (Openverse) and click one to use it, or open Google Images in Firefox, save a picture, then press Refresh.
Type `fastfetch` in Terminal to see the NebulaOS logo.

## Built-in apps
Files, Terminal, Settings, App Store, **Notes** (saves by itself), **Clock** (world clock, stopwatch, timer), **Paint** (draw, then use it as your background) and Star Catcher, each with its own NebulaOS icon.

## Website
`docs/index.html` is a NebulaOS website. To put it online: repository **Settings > Pages**, choose your main branch and the **/docs** folder.

## Customize

- Apps: add package names to `config/package-lists/nebulaos.list.chroot`.
- Look and animations: edit `config/includes.chroot/etc/nebulaos/`.
- Installer pages: apps and desktops are listed in `config/includes.chroot/usr/local/lib/nebulaos/configure-calamares.py`.
- Boot menu look: `config/includes.chroot/usr/share/grub/themes/nebulaos/theme.txt`.
- Artwork: edit the SVG files in `assets/` (wallpaper, logo, boot animation ring, boot menu background).
- Branding hook: `config/hooks/live/0200-nebulaos-branding.hook.chroot` (installer name, system name).
- Hooks: `config/hooks/live/0300-*` remove leftover Debian wording and the welcome tour.
- Extra desktops: the Welcome app (on the installed system) can add Nebula DE, XFCE, Cinnamon, MATE or LXQt.
- Welcome window: edit `config/includes.chroot/usr/local/bin/nebulaos-welcome`.
- Name: change `NebulaOS` and `nebulaos` in `build.sh`.

## Notes

- The workflow only validates and builds; check the Actions log if a package name has changed.
- GitHub Releases limit files to 2 GB, so the ISO is published as a workflow artifact instead.
