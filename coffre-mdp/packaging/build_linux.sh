#!/bin/sh
# Construit dist/linux/coffre-mdp_<V>_amd64.deb et l'archive .tar.gz universelle.
# Prérequis : python3, python3-tk, pip install pyinstaller cryptography, dpkg-deb
set -e
V=2.0.0
cd "$(dirname "$0")/.."
PY=${PYTHON:-python3}
$PY -m PyInstaller --noconfirm --onefile --windowed --name coffre-mdp \
  --distpath dist --workpath build --specpath build src/generateur_mdp.py
P=build/deb/coffre-mdp_${V}_amd64; rm -rf build/deb; mkdir -p dist/linux
mkdir -p $P/DEBIAN $P/opt/coffre-mdp $P/usr/bin $P/usr/share/applications $P/usr/share/icons/hicolor/512x512/apps
cp dist/coffre-mdp $P/opt/coffre-mdp/; ln -sf /opt/coffre-mdp/coffre-mdp $P/usr/bin/coffre-mdp
cp packaging/coffre-mdp.png $P/usr/share/icons/hicolor/512x512/apps/
cp packaging/coffre-mdp.desktop $P/usr/share/applications/
sed "s/@VERSION@/$V/; s/@SIZE@/$(du -sk $P/opt | cut -f1)/" packaging/debian-control > $P/DEBIAN/control
install -m 755 packaging/postinst $P/DEBIAN/postinst
dpkg-deb --root-owner-group --build $P dist/linux/
A=build/tgz/coffre-mdp-$V-linux-x86_64; rm -rf build/tgz; mkdir -p $A
cp dist/coffre-mdp packaging/coffre-mdp.png packaging/coffre-mdp.desktop $A/
install -m 755 packaging/install.sh $A/install.sh
tar -C build/tgz -czf dist/linux/coffre-mdp-$V-linux-x86_64.tar.gz coffre-mdp-$V-linux-x86_64
echo "OK -> dist/linux/"
