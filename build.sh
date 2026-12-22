#!/usr/bin/env bash
# Builds the NebulaOS live ISO with Debian live-build.
# Meant to run as root inside a debian:trixie container (the GitHub Action does this),
# but it also works on any Debian 13 machine:  sudo ./build.sh
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive

cd "$(dirname "$(readlink -f "$0")")"

if [ "$(id -u)" -ne 0 ]; then
  echo "Please run as root (sudo ./build.sh)" >&2
  exit 1
fi

echo "==> Installing build tools"
apt-get update
apt-get install -y --no-install-recommends \
  live-build debootstrap squashfs-tools xorriso mtools dosfstools \
  isolinux syslinux syslinux-common grub-pc-bin grub-efi-amd64-bin \
  ca-certificates debian-archive-keyring cpio zstd gnupg rsync file librsvg2-bin

echo "==> Checking package names against the Debian archive"
for srcfile in /etc/apt/sources.list.d/debian.sources; do
  [ -f "$srcfile" ] && sed -i 's/^Components: main$/Components: main contrib non-free non-free-firmware/' "$srcfile"
done
[ -f /etc/apt/sources.list ] && sed -i -E 's/^(deb .* trixie[a-z-]* main)$/\1 contrib non-free non-free-firmware/' /etc/apt/sources.list
apt-get update
if apt-cache show firmware-misc-nonfree >/dev/null 2>&1; then
  for list in config/package-lists/*.list.chroot; do
    tmp="$(mktemp)"
    while IFS= read -r line || [ -n "$line" ]; do
      pkg="$(echo "$line" | sed 's/#.*//' | tr -d '[:space:]')"
      if [ -z "$pkg" ]; then
        echo "$line" >> "$tmp"
      elif apt-cache show "$pkg" >/dev/null 2>&1; then
        echo "$line" >> "$tmp"
      else
        echo "WARNING: package '$pkg' was not found in trixie, leaving it out"
      fi
    done < "$list"
    mv "$tmp" "$list"
  done
else
  echo "NOTE: non-free sources not available here, skipping the package name check"
fi

echo "==> Making hooks and tools executable"
find config/hooks -type f -exec chmod +x {} \;
chmod +x config/includes.chroot/usr/local/bin/* tools/*.py || true
chmod +x config/includes.chroot/usr/local/lib/nebulaos/* || true

echo "==> Rendering NebulaOS artwork"
install -d config/includes.chroot/usr/share/backgrounds/nebulaos \
  config/includes.chroot/usr/share/plymouth/themes/nebulaos \
  config/includes.chroot/usr/share/nebulaos
rsvg-convert -w 2560 -h 1440 assets/wallpaper.svg -o config/includes.chroot/usr/share/backgrounds/nebulaos/nebula.png
rsvg-convert -w 256 -h 256 assets/logo.svg -o config/includes.chroot/usr/share/plymouth/themes/nebulaos/logo.png
rsvg-convert -w 360 -h 360 assets/ring.svg -o config/includes.chroot/usr/share/plymouth/themes/nebulaos/ring.png
rsvg-convert -w 256 -h 256 assets/logo.svg -o config/includes.chroot/usr/share/nebulaos/logo.png
install -d config/includes.chroot/usr/share/grub/themes/nebulaos
rsvg-convert -w 1920 -h 1080 assets/grub-bg.svg -o config/includes.chroot/usr/share/grub/themes/nebulaos/background.png
cp assets/logo.svg config/includes.chroot/usr/share/nebulaos/logo.svg
install -d config/includes.chroot/usr/share/icons/hicolor/scalable/apps
cp assets/logo.svg config/includes.chroot/usr/share/icons/hicolor/scalable/apps/nebulaos-logo.svg

echo "==> Configuring live-build"
lb config noauto \
  --distribution trixie \
  --architectures amd64 \
  --linux-flavours amd64 \
  --archive-areas "main contrib non-free non-free-firmware" \
  --security true \
  --updates true \
  --debian-installer none \
  --binary-images iso-hybrid \
  --memtest none \
  --iso-application "NebulaOS" \
  --iso-publisher "NebulaOS Project" \
  --iso-volume "NebulaOS" \
  --image-name "nebulaos" \
  --bootappend-live "boot=live components quiet hostname=nebulaos username=nebula locales=en_US.UTF-8 keyboard-layouts=us"

echo "==> Branding boot menus"
if [ -d /usr/share/live/build/bootloaders ]; then
  mkdir -p config/bootloaders
  cp -r /usr/share/live/build/bootloaders/. config/bootloaders/
  grep -rIl 'Debian' config/bootloaders | xargs -r sed -i 's#Debian GNU/Linux#NebulaOS#g; s#Debian#NebulaOS#g' || true
  find config/bootloaders -type f \( -name 'splash.png' -o -name 'background.png' \) | while read -r img || [ -n "$img" ]; do
    dims="$(file "$img" | sed -n 's/.*, \([0-9][0-9]*\) x \([0-9][0-9]*\),.*/\1 \2/p')"
    [ -n "$dims" ] || continue
    read -r w h <<< "$dims"
    rsvg-convert -w "$w" -h "$h" assets/boot-bg.svg -o "$img" || echo "warning: could not brand $img"
  done
fi

echo "==> Building ISO (this takes a while)"
lb build 2>&1 | tee build.log

echo "==> Leftover 'Debian' text in boot menus (should be empty)"
grep -rIn 'Debian' binary/isolinux binary/boot binary/EFI 2>/dev/null | head -n 40 || true

ISO="$(ls -1 ./*.iso | head -n 1)"
STAMP="$(date +%Y%m%d)"
FINAL="nebulaos-${STAMP}-amd64.iso"
mv "$ISO" "$FINAL"
sha256sum "$FINAL" > "${FINAL}.sha256"

echo "==> Done: $FINAL"
ls -lh "$FINAL"
