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
  ca-certificates debian-archive-keyring cpio zstd gnupg rsync file

echo "==> Making hooks and tools executable"
find config/hooks -type f -exec chmod +x {} \;
chmod +x config/includes.chroot/usr/local/bin/* tools/*.py || true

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
  --bootappend-live "boot=live components quiet hostname=nebulaos locales=en_US.UTF-8 keyboard-layouts=us"

echo "==> Building ISO (this takes a while)"
lb build 2>&1 | tee build.log

ISO="$(ls -1 ./*.iso | head -n 1)"
STAMP="$(date +%Y%m%d)"
FINAL="nebulaos-${STAMP}-amd64.iso"
mv "$ISO" "$FINAL"
sha256sum "$FINAL" > "${FINAL}.sha256"

echo "==> Done: $FINAL"
ls -lh "$FINAL"
