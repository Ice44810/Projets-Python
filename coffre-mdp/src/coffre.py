"""Coffre-fort local chiffré (AES-256-GCM, clé dérivée par scrypt)."""

from __future__ import annotations

import base64
import json
import os
import secrets
import sys
import tempfile
import uuid
from datetime import datetime
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

APP_NAME = "CoffreMDP"
VERSION_FORMAT = 1
SCRYPT_N = 2**15
SCRYPT_R = 8
SCRYPT_P = 1


class MotDePasseMaitreInvalide(Exception):
    pass


def dossier_donnees() -> Path:
    """Dossier de données propre à l'utilisateur, selon le système."""
    if sys.platform.startswith("win"):
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        return base / APP_NAME
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_NAME
    base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / "coffre-mdp"


def chemin_coffre_defaut() -> Path:
    return dossier_donnees() / "coffre.vault"


def _b64(b: bytes) -> str:
    return base64.b64encode(b).decode("ascii")


def _unb64(s: str) -> bytes:
    return base64.b64decode(s.encode("ascii"))


def _deriver_cle(mot_de_passe: str, sel: bytes, n: int, r: int, p: int) -> bytes:
    kdf = Scrypt(salt=sel, length=32, n=n, r=r, p=p)
    return kdf.derive(mot_de_passe.encode("utf-8"))


class Coffre:
    def __init__(self, chemin: Path | None = None):
        self.chemin = Path(chemin) if chemin else chemin_coffre_defaut()
        self._cle: bytes | None = None
        self._sel: bytes | None = None
        self.entrees: list[dict] = []

    # --- état -------------------------------------------------------------
    def existe(self) -> bool:
        return self.chemin.is_file()

    @property
    def deverrouille(self) -> bool:
        return self._cle is not None

    # --- cycle de vie -----------------------------------------------------
    def creer(self, mot_de_passe_maitre: str) -> None:
        if self.existe():
            raise FileExistsError(f"Un coffre existe déjà : {self.chemin}")
        self._sel = secrets.token_bytes(16)
        self._cle = _deriver_cle(mot_de_passe_maitre, self._sel, SCRYPT_N, SCRYPT_R, SCRYPT_P)
        self.entrees = []
        self.sauvegarder()

    def ouvrir(self, mot_de_passe_maitre: str) -> None:
        contenu = json.loads(self.chemin.read_text(encoding="utf-8"))
        sel = _unb64(contenu["salt"])
        cle = _deriver_cle(mot_de_passe_maitre, sel, contenu["n"], contenu["r"], contenu["p"])
        try:
            clair = AESGCM(cle).decrypt(_unb64(contenu["nonce"]), _unb64(contenu["data"]), b"coffre-mdp")
        except InvalidTag:
            raise MotDePasseMaitreInvalide("Mot de passe maître incorrect.") from None
        self._sel, self._cle = sel, cle
        self.entrees = json.loads(clair.decode("utf-8"))

    def verrouiller(self) -> None:
        self._cle = None
        self._sel = None
        self.entrees = []

    def changer_mot_de_passe_maitre(self, nouveau: str) -> None:
        self._exiger_ouvert()
        self._sel = secrets.token_bytes(16)
        self._cle = _deriver_cle(nouveau, self._sel, SCRYPT_N, SCRYPT_R, SCRYPT_P)
        self.sauvegarder()

    def sauvegarder(self) -> None:
        self._exiger_ouvert()
        nonce = secrets.token_bytes(12)
        donnees = json.dumps(self.entrees, ensure_ascii=False).encode("utf-8")
        chiffre = AESGCM(self._cle).encrypt(nonce, donnees, b"coffre-mdp")
        contenu = {
            "version": VERSION_FORMAT,
            "kdf": "scrypt",
            "n": SCRYPT_N,
            "r": SCRYPT_R,
            "p": SCRYPT_P,
            "salt": _b64(self._sel),
            "nonce": _b64(nonce),
            "data": _b64(chiffre),
        }
        self.chemin.parent.mkdir(parents=True, exist_ok=True)
        # Écriture atomique : fichier temporaire puis remplacement.
        fd, tmp = tempfile.mkstemp(dir=self.chemin.parent, prefix=".coffre-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(contenu, f)
            try:
                os.chmod(tmp, 0o600)
            except OSError:
                pass
            os.replace(tmp, self.chemin)
        except BaseException:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise

    # --- entrées ----------------------------------------------------------
    def ajouter(self, service: str, identifiant: str, mot_de_passe: str, notes: str = "") -> dict:
        self._exiger_ouvert()
        maintenant = datetime.now().isoformat(timespec="seconds")
        entree = {
            "id": uuid.uuid4().hex,
            "service": service.strip(),
            "identifiant": identifiant.strip(),
            "mot_de_passe": mot_de_passe,
            "notes": notes.strip(),
            "cree_le": maintenant,
            "modifie_le": maintenant,
        }
        self.entrees.append(entree)
        self.sauvegarder()
        return entree

    def modifier(self, id_: str, **champs) -> dict:
        self._exiger_ouvert()
        entree = self.obtenir(id_)
        for k in ("service", "identifiant", "mot_de_passe", "notes"):
            if k in champs and champs[k] is not None:
                entree[k] = champs[k] if k == "mot_de_passe" else champs[k].strip()
        entree["modifie_le"] = datetime.now().isoformat(timespec="seconds")
        self.sauvegarder()
        return entree

    def supprimer(self, id_: str) -> None:
        self._exiger_ouvert()
        self.entrees = [e for e in self.entrees if e["id"] != id_]
        self.sauvegarder()

    def obtenir(self, id_: str) -> dict:
        for e in self.entrees:
            if e["id"] == id_:
                return e
        raise KeyError(id_)

    def rechercher(self, texte: str = "") -> list[dict]:
        t = texte.lower().strip()
        res = [e for e in self.entrees
               if not t or t in e["service"].lower() or t in e["identifiant"].lower() or t in e["notes"].lower()]
        return sorted(res, key=lambda e: e["service"].lower())

    def _exiger_ouvert(self) -> None:
        if self._cle is None:
            raise RuntimeError("Le coffre est verrouillé.")
