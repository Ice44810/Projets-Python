# Coffre MDP 2.0

Générateur de mots de passe + coffre-fort local chiffré (Python / Tkinter).

## Fonctionnalités
- Génération avec `secrets` : longueur 8–100, choix des types de caractères, exclusion des caractères ambigus, indicateur de force (entropie).
- Copie dans le presse-papiers, **vidé automatiquement après 30 s**.
- Coffre-fort chiffré **AES-256-GCM**, clé dérivée du mot de passe maître par **scrypt** (N=2^15). Recherche, ajout, modification, suppression, copie de l'identifiant ou du mot de passe.
- Verrouillage manuel et **automatique après 5 min** d'inactivité.

Emplacement du coffre :
- Windows : `%APPDATA%\CoffreMDP\coffre.vault`
- Linux : `~/.local/share/coffre-mdp/coffre.vault`

⚠️ Le mot de passe maître ne peut pas être récupéré. Sauvegardez le fichier `coffre.vault` (il est chiffré, il peut aller sur une clé USB ou un cloud).

## Installation
- **Debian / Ubuntu** : `sudo apt install ./coffre-mdp_2.0.0_amd64.deb`
- **Autres distributions** : extraire le `.tar.gz` puis `./install.sh` (sans sudo, `./install.sh --uninstall` pour retirer)
- **Windows** : lancer `CoffreMDP-Setup-2.0.0.exe`

## Construire
- Linux : `./packaging/build_linux.sh`
- Windows : `packaging\build_windows.bat` (Python + Inno Setup 6)
- Les deux d'un coup : lancer le workflow « Coffre MDP - installateurs » (onglet Actions) ; les installateurs sont dans les artefacts.

## Lancer depuis les sources
```
pip install -r requirements.txt
python src/generateur_mdp.py
```
