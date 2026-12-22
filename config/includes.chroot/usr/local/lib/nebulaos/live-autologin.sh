#!/bin/sh
# Only runs on the live ISO (see the service's condition): log in automatically.
mkdir -p /etc/sddm.conf.d
cat > /etc/sddm.conf.d/zz-nebulaos-live.conf <<'EOF'
[Autologin]
User=nebula
Session=nebula.desktop
Relogin=false
EOF
# live-config may write /etc/sddm.conf, which wins over sddm.conf.d
if [ -f /etc/sddm.conf ]; then
  sed -i 's/^User=.*/User=nebula/; s/^Session=.*/Session=nebula.desktop/' /etc/sddm.conf
fi
exit 0
