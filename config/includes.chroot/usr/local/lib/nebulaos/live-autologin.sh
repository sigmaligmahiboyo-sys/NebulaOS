#!/bin/sh
# Only runs on the live ISO (see the service's condition): log in automatically.
mkdir -p /etc/sddm.conf.d
cat > /etc/sddm.conf.d/zz-nebulaos-live.conf <<'EOF'
[Autologin]
User=user
Session=nebula.desktop
Relogin=false
EOF
exit 0
