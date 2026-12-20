#!/bin/sh
# Build the Lumen live ISO on your Fedora machine
set -e
sudo dnf install -y lorax-lmc-novirt fedora-kickstarts pykickstart xorriso
cd "$(dirname "$0")"
sudo livemedia-creator --make-iso --no-virt --ks lumen.ks \
  --project Lumen --releasever "$(rpm -E %fedora)" --volid LUMEN \
  --iso-name lumen.iso --resultdir ./out --tmp /var/tmp --nomacboot
echo "ISO: out/lumen.iso  (test: qemu-system-x86_64 -m 4G -enable-kvm -cdrom out/lumen.iso)"
