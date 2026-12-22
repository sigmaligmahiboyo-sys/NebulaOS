#!/bin/sh
# Only runs on the live ISO (see the service's condition): log in automatically.
mkdir -p /etc/lightdm/lightdm.conf.d
printf '[Seat:*]\nautologin-user=nebula\nautologin-session=nebula\nautologin-user-timeout=0\n' \
  > /etc/lightdm/lightdm.conf.d/90-nebulaos-live.conf
# live-config may write lightdm.conf, which wins over lightdm.conf.d
if [ -f /etc/lightdm/lightdm.conf ]; then
  sed -i 's/^autologin-user=.*/autologin-user=nebula/; s/^autologin-session=.*/autologin-session=nebula/' /etc/lightdm/lightdm.conf
fi
exit 0
