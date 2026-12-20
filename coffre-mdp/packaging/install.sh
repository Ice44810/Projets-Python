#!/bin/sh
# Installe Coffre MDP pour l'utilisateur courant (sans sudo). Désinstaller : ./install.sh --uninstall
set -e
BIN="$HOME/.local/bin"; APPS="$HOME/.local/share/applications"; ICONS="$HOME/.local/share/icons/hicolor/512x512/apps"
if [ "$1" = "--uninstall" ]; then
  rm -f "$BIN/coffre-mdp" "$APPS/coffre-mdp.desktop" "$ICONS/coffre-mdp.png"
  echo "Coffre MDP désinstallé (votre coffre ~/.local/share/coffre-mdp/ est conservé)."; exit 0
fi
cd "$(dirname "$0")"
mkdir -p "$BIN" "$APPS" "$ICONS"
install -m 755 coffre-mdp "$BIN/coffre-mdp"
install -m 644 coffre-mdp.png "$ICONS/coffre-mdp.png"
sed "s|^Exec=.*|Exec=$BIN/coffre-mdp|" coffre-mdp.desktop > "$APPS/coffre-mdp.desktop"
command -v update-desktop-database >/dev/null && update-desktop-database -q "$APPS" || true
echo "Coffre MDP installé. Lancez-le depuis le menu des applications ou avec : $BIN/coffre-mdp"
