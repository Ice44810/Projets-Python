"""Générateur de mots de passe + coffre-fort local chiffré."""

from __future__ import annotations

import math
import secrets
import string
import sys
import time
import tkinter as tk
from tkinter import messagebox, ttk

from coffre import Coffre, MotDePasseMaitreInvalide

APP_TITRE = "Coffre MDP"
APP_VERSION = "2.0.0"

MINUSCULES = string.ascii_lowercase
MAJUSCULES = string.ascii_uppercase
CHIFFRES = string.digits
SPECIAL_CHARS = string.punctuation
AMBIGUS = set("O0oIl1|`'\"")

DELAI_EFFACEMENT_PRESSE_PAPIERS = 30  # secondes
DELAI_VERROUILLAGE_AUTO = 5 * 60  # secondes
LONGUEUR_MIN_MAITRE = 10

# Palette — style moderne et sobre
COULEUR_FOND = "#f5f7fb"
COULEUR_CARTE = "#ffffff"
COULEUR_TEXTE = "#1f2937"
COULEUR_DISCRET = "#6b7280"
COULEUR_ACCENT = "#2563eb"
COULEUR_ACCENT_SURVOL = "#1d4ed8"
COULEUR_BORDURE = "#e5e7eb"
COULEUR_DANGER = "#dc2626"
POLICE = "Segoe UI" if sys.platform.startswith("win") else "DejaVu Sans"
POLICE_MONO = "Consolas" if sys.platform.startswith("win") else "DejaVu Sans Mono"


# ---------------------------------------------------------------------------
# Génération
# ---------------------------------------------------------------------------
def generer_mot_de_passe(
    longueur: int,
    minuscules: bool = True,
    majuscules: bool = True,
    chiffres: bool = True,
    symboles: bool = True,
    exclure_ambigus: bool = False,
) -> str:
    """Génère un mot de passe avec au moins un caractère de chaque classe choisie
    (et au moins 2 chiffres / 1 symbole quand ces classes sont actives)."""
    classes = []
    if minuscules:
        classes.append((MINUSCULES, 1))
    if majuscules:
        classes.append((MAJUSCULES, 1))
    if chiffres:
        classes.append((CHIFFRES, 2))
    if symboles:
        classes.append((SPECIAL_CHARS, 1))
    if not classes:
        raise ValueError("Choisissez au moins un type de caractères.")
    if exclure_ambigus:
        classes = [("".join(c for c in jeu if c not in AMBIGUS), mini) for jeu, mini in classes]
    if longueur < sum(m for _, m in classes):
        raise ValueError("Longueur trop courte pour les options choisies.")

    alphabet = "".join(jeu for jeu, _ in classes)
    while True:
        pwd = "".join(secrets.choice(alphabet) for _ in range(longueur))
        if all(sum(c in jeu for c in pwd) >= mini for jeu, mini in classes):
            return pwd


def entropie_bits(pwd: str) -> float:
    taille = 0
    if any(c in MINUSCULES for c in pwd):
        taille += 26
    if any(c in MAJUSCULES for c in pwd):
        taille += 26
    if any(c in CHIFFRES for c in pwd):
        taille += 10
    if any(c in SPECIAL_CHARS for c in pwd):
        taille += len(SPECIAL_CHARS)
    if any(not c.isascii() for c in pwd):
        taille += 50
    return len(pwd) * math.log2(taille) if taille else 0.0


def evaluer_force(pwd: str) -> tuple[str, str, int]:
    bits = entropie_bits(pwd)
    if bits < 40:
        return "Faible", "#dc2626", 20
    if bits < 60:
        return "Moyen", "#f59e0b", 45
    if bits < 80:
        return "Bon", "#10b981", 70
    if bits < 110:
        return "Fort", "#059669", 88
    return "Très fort", "#047857", 100


# ---------------------------------------------------------------------------
# Interface
# ---------------------------------------------------------------------------
class Application(tk.Tk):
    def __init__(self, coffre: Coffre | None = None):
        super().__init__()
        self.title(f"{APP_TITRE} — Générateur & coffre-fort")
        self.configure(bg=COULEUR_FOND)
        self.minsize(640, 520)
        self.coffre = coffre or Coffre()
        self._dernier_copie: str | None = None
        self._minuteur_presse_papiers = None
        self._derniere_activite = time.monotonic()

        self._styles()
        self._construire()
        self._afficher_etat_coffre()

        for evt in ("<Any-KeyPress>", "<Any-Button>", "<Motion>"):
            self.bind_all(evt, self._activite, add="+")
        self.after(5000, self._verifier_inactivite)
        self.protocol("WM_DELETE_WINDOW", self._quitter)

    # --- styles -----------------------------------------------------------
    def _styles(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", background=COULEUR_FOND, foreground=COULEUR_TEXTE, font=(POLICE, 10))
        s.configure("Carte.TFrame", background=COULEUR_CARTE, relief="flat")
        s.configure("Carte.TLabel", background=COULEUR_CARTE)
        s.configure("Carte.TCheckbutton", background=COULEUR_CARTE)
        s.map("Carte.TCheckbutton", background=[("active", COULEUR_CARTE)])
        s.configure("Titre.TLabel", font=(POLICE, 16, "bold"), background=COULEUR_FOND)
        s.configure("SousTitre.TLabel", foreground=COULEUR_DISCRET, background=COULEUR_FOND)
        s.configure("Section.TLabel", font=(POLICE, 11, "bold"), background=COULEUR_CARTE)
        s.configure("Discret.TLabel", foreground=COULEUR_DISCRET, background=COULEUR_CARTE)
        s.configure("Statut.TLabel", foreground=COULEUR_DISCRET, background=COULEUR_FOND)

        s.configure("TButton", padding=(12, 6), borderwidth=1, relief="solid",
                    background=COULEUR_CARTE, bordercolor=COULEUR_BORDURE)
        s.map("TButton", background=[("active", "#eef2ff"), ("disabled", "#f3f4f6")])
        s.configure("Accent.TButton", background=COULEUR_ACCENT, foreground="white",
                    bordercolor=COULEUR_ACCENT, font=(POLICE, 10, "bold"))
        s.map("Accent.TButton",
              background=[("disabled", "#93c5fd"), ("active", COULEUR_ACCENT_SURVOL)],
              foreground=[("disabled", "white")])
        s.configure("Danger.TButton", foreground=COULEUR_DANGER)

        s.configure("TNotebook", background=COULEUR_FOND, borderwidth=0, tabmargins=(0, 0, 0, 0))
        s.configure("TNotebook.Tab", padding=(18, 8), font=(POLICE, 10, "bold"),
                    background=COULEUR_FOND, foreground=COULEUR_DISCRET, borderwidth=0)
        s.map("TNotebook.Tab", background=[("selected", COULEUR_CARTE)],
              foreground=[("selected", COULEUR_ACCENT)])

        s.configure("TEntry", padding=6, fieldbackground="white", bordercolor=COULEUR_BORDURE)
        s.configure("Mdp.TEntry", padding=8)
        s.configure("Treeview", rowheight=28, fieldbackground="white", bordercolor=COULEUR_BORDURE)
        s.configure("Treeview.Heading", font=(POLICE, 10, "bold"), background="#f3f4f6", relief="flat")
        s.map("Treeview", background=[("selected", "#dbeafe")], foreground=[("selected", COULEUR_TEXTE)])
        s.configure("Force.Horizontal.TProgressbar", troughcolor="#e5e7eb", thickness=6, borderwidth=0)

    # --- structure --------------------------------------------------------
    def _construire(self):
        entete = ttk.Frame(self, padding=(20, 16, 20, 8))
        entete.pack(fill="x")
        ttk.Label(entete, text="🔐 " + APP_TITRE, style="Titre.TLabel").pack(anchor="w")
        ttk.Label(entete, text="Générez des mots de passe robustes et gardez-les chiffrés sur cet ordinateur.",
                  style="SousTitre.TLabel").pack(anchor="w")

        self.onglets = ttk.Notebook(self)
        self.onglets.pack(fill="both", expand=True, padx=20)
        self.onglet_gen = ttk.Frame(self.onglets, style="Carte.TFrame", padding=20)
        self.onglet_coffre = ttk.Frame(self.onglets, style="Carte.TFrame", padding=20)
        self.onglets.add(self.onglet_gen, text="Générateur")
        self.onglets.add(self.onglet_coffre, text="Coffre-fort")

        self._construire_generateur(self.onglet_gen)

        self.statut_var = tk.StringVar(value="Prêt.")
        ttk.Label(self, textvariable=self.statut_var, style="Statut.TLabel",
                  padding=(20, 8, 20, 12)).pack(fill="x")

    # --- onglet générateur ------------------------------------------------
    def _construire_generateur(self, parent):
        parent.columnconfigure(0, weight=1)

        ttk.Label(parent, text="Mot de passe généré", style="Section.TLabel").grid(row=0, column=0, sticky="w")
        ligne = ttk.Frame(parent, style="Carte.TFrame")
        ligne.grid(row=1, column=0, sticky="ew", pady=(6, 4))
        ligne.columnconfigure(0, weight=1)
        self.pwd_var = tk.StringVar()
        self.pwd_entry = ttk.Entry(ligne, textvariable=self.pwd_var, style="Mdp.TEntry",
                                   font=(POLICE_MONO, 13), state="readonly")
        self.pwd_entry.grid(row=0, column=0, sticky="ew")
        ttk.Button(ligne, text="↻", width=3, command=self._generer).grid(row=0, column=1, padx=(6, 0))

        force = ttk.Frame(parent, style="Carte.TFrame")
        force.grid(row=2, column=0, sticky="ew", pady=(2, 14))
        force.columnconfigure(0, weight=1)
        self.force_barre = ttk.Progressbar(force, style="Force.Horizontal.TProgressbar", maximum=100)
        self.force_barre.grid(row=0, column=0, sticky="ew")
        self.force_var = tk.StringVar(value="")
        self.force_label = ttk.Label(force, textvariable=self.force_var, style="Discret.TLabel", width=22,
                                     anchor="e")
        self.force_label.grid(row=0, column=1, padx=(10, 0))

        ttk.Label(parent, text="Options", style="Section.TLabel").grid(row=3, column=0, sticky="w")
        opts = ttk.Frame(parent, style="Carte.TFrame")
        opts.grid(row=4, column=0, sticky="ew", pady=(6, 16))

        ttk.Label(opts, text="Longueur", style="Carte.TLabel").grid(row=0, column=0, sticky="w")
        self.longueur_var = tk.IntVar(value=20)
        self.longueur_lbl = ttk.Label(opts, text="20", style="Section.TLabel", width=4)
        self.longueur_lbl.grid(row=0, column=2, sticky="w")
        echelle = ttk.Scale(opts, from_=8, to=100, orient="horizontal", length=320,
                            command=self._longueur_changee)
        echelle.set(20)
        echelle.grid(row=0, column=1, sticky="ew", padx=10)
        self.echelle = echelle

        self.opt_min = tk.BooleanVar(value=True)
        self.opt_maj = tk.BooleanVar(value=True)
        self.opt_chi = tk.BooleanVar(value=True)
        self.opt_sym = tk.BooleanVar(value=True)
        self.opt_amb = tk.BooleanVar(value=False)
        cases = [("Minuscules (a-z)", self.opt_min), ("Majuscules (A-Z)", self.opt_maj),
                 ("Chiffres (0-9)", self.opt_chi), ("Symboles (!@#…)", self.opt_sym),
                 ("Exclure les caractères ambigus (O 0 l 1 |)", self.opt_amb)]
        for i, (txt, var) in enumerate(cases):
            ttk.Checkbutton(opts, text=txt, variable=var, style="Carte.TCheckbutton",
                            command=self._generer).grid(row=1 + i // 2, column=(i % 2), sticky="w",
                                                        pady=3, columnspan=1 if i < 4 else 3)

        boutons = ttk.Frame(parent, style="Carte.TFrame")
        boutons.grid(row=5, column=0, sticky="w")
        ttk.Button(boutons, text="Générer", style="Accent.TButton", command=self._generer).pack(side="left")
        self.btn_copier = ttk.Button(boutons, text="Copier", command=self._copier_genere, state="disabled")
        self.btn_copier.pack(side="left", padx=8)
        self.btn_sauver = ttk.Button(boutons, text="Enregistrer dans le coffre…",
                                     command=self._enregistrer_genere, state="disabled")
        self.btn_sauver.pack(side="left")

    def _longueur_changee(self, valeur):
        v = int(float(valeur))
        if v != self.longueur_var.get():
            self.longueur_var.set(v)
            self.longueur_lbl.config(text=str(v))
            if self.pwd_var.get():
                self._generer()

    def _generer(self):
        try:
            pwd = generer_mot_de_passe(
                self.longueur_var.get(), self.opt_min.get(), self.opt_maj.get(),
                self.opt_chi.get(), self.opt_sym.get(), self.opt_amb.get())
        except ValueError as e:
            messagebox.showerror("Erreur", str(e), parent=self)
            return
        self.pwd_var.set(pwd)
        libelle, couleur, pct = evaluer_force(pwd)
        self.force_barre["value"] = pct
        ttk.Style(self).configure("Force.Horizontal.TProgressbar", background=couleur)
        self.force_var.set(f"{libelle} · {entropie_bits(pwd):.0f} bits")
        self.btn_copier.config(state="normal")
        self.btn_sauver.config(state="normal")
        self.statut_var.set("Mot de passe généré.")

    def _copier_genere(self):
        self.copier_dans_presse_papiers(self.pwd_var.get())

    def _enregistrer_genere(self):
        if not self._exiger_coffre_ouvert():
            return
        DialogueEntree(self, titre="Enregistrer dans le coffre", mot_de_passe=self.pwd_var.get(),
                       on_valider=self._ajouter_entree)

    # --- presse-papiers ---------------------------------------------------
    def copier_dans_presse_papiers(self, texte: str):
        if not texte:
            return
        self.clipboard_clear()
        self.clipboard_append(texte)
        self.update()
        self._dernier_copie = texte
        if self._minuteur_presse_papiers:
            self.after_cancel(self._minuteur_presse_papiers)
        self._minuteur_presse_papiers = self.after(DELAI_EFFACEMENT_PRESSE_PAPIERS * 1000,
                                                   self._effacer_presse_papiers)
        self.statut_var.set(f"Copié ! Le presse-papiers sera vidé dans {DELAI_EFFACEMENT_PRESSE_PAPIERS} s.")

    def _effacer_presse_papiers(self):
        self._minuteur_presse_papiers = None
        try:
            actuel = self.clipboard_get()
        except tk.TclError:
            actuel = None
        if actuel is not None and actuel == self._dernier_copie:
            self.clipboard_clear()
            self.clipboard_append("")
            self.statut_var.set("Presse-papiers vidé par sécurité.")
        self._dernier_copie = None

    # --- onglet coffre ----------------------------------------------------
    def _vider_onglet_coffre(self):
        for w in self.onglet_coffre.winfo_children():
            w.destroy()

    def _afficher_etat_coffre(self):
        self._vider_onglet_coffre()
        if self.coffre.deverrouille:
            self._construire_liste()
        elif self.coffre.existe():
            self._construire_deverrouillage()
        else:
            self._construire_creation()

    def _panneau_centre(self, titre, sous_titre):
        p = ttk.Frame(self.onglet_coffre, style="Carte.TFrame")
        p.place(relx=0.5, rely=0.42, anchor="center")
        ttk.Label(p, text=titre, style="Section.TLabel", font=(POLICE, 14, "bold")).pack(anchor="w")
        ttk.Label(p, text=sous_titre, style="Discret.TLabel", wraplength=380, justify="left").pack(
            anchor="w", pady=(4, 14))
        return p

    def _construire_creation(self):
        p = self._panneau_centre(
            "Créer votre coffre-fort",
            "Choisissez un mot de passe maître. Il chiffre tout le coffre et ne peut pas être "
            f"récupéré s'il est perdu. Minimum {LONGUEUR_MIN_MAITRE} caractères.")
        ttk.Label(p, text="Mot de passe maître", style="Carte.TLabel").pack(anchor="w")
        m1 = ttk.Entry(p, show="•", width=40)
        m1.pack(fill="x", pady=(2, 8))
        ttk.Label(p, text="Confirmer", style="Carte.TLabel").pack(anchor="w")
        m2 = ttk.Entry(p, show="•", width=40)
        m2.pack(fill="x", pady=(2, 14))

        def creer(*_):
            a, b = m1.get(), m2.get()
            if len(a) < LONGUEUR_MIN_MAITRE:
                messagebox.showwarning("Mot de passe trop court",
                                       f"Utilisez au moins {LONGUEUR_MIN_MAITRE} caractères.", parent=self)
                return
            if a != b:
                messagebox.showwarning("Erreur", "Les deux mots de passe ne correspondent pas.", parent=self)
                return
            self.config(cursor="watch"); self.update()
            try:
                self.coffre.creer(a)
            finally:
                self.config(cursor="")
            self.statut_var.set(f"Coffre créé : {self.coffre.chemin}")
            self._afficher_etat_coffre()

        ttk.Button(p, text="Créer le coffre", style="Accent.TButton", command=creer).pack(anchor="w")
        m2.bind("<Return>", creer)
        m1.focus_set()

    def _construire_deverrouillage(self):
        p = self._panneau_centre("Coffre verrouillé", "Entrez votre mot de passe maître pour l'ouvrir.")
        m = ttk.Entry(p, show="•", width=40)
        m.pack(fill="x", pady=(0, 14))

        def ouvrir(*_):
            self.config(cursor="watch"); self.update()
            try:
                self.coffre.ouvrir(m.get())
            except MotDePasseMaitreInvalide:
                messagebox.showerror("Accès refusé", "Mot de passe maître incorrect.", parent=self)
                m.delete(0, "end")
                return
            except Exception as e:  # fichier corrompu, etc.
                messagebox.showerror("Erreur", f"Impossible d'ouvrir le coffre :\n{e}", parent=self)
                return
            finally:
                self.config(cursor="")
            self.statut_var.set("Coffre déverrouillé.")
            self._afficher_etat_coffre()

        ttk.Button(p, text="Déverrouiller", style="Accent.TButton", command=ouvrir).pack(anchor="w")
        m.bind("<Return>", ouvrir)
        m.focus_set()

    def _construire_liste(self):
        f = self.onglet_coffre
        f.columnconfigure(0, weight=1)
        f.rowconfigure(1, weight=1)

        barre = ttk.Frame(f, style="Carte.TFrame")
        barre.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        barre.columnconfigure(1, weight=1)
        ttk.Label(barre, text="Rechercher", style="Carte.TLabel").grid(row=0, column=0, padx=(0, 8))
        self.recherche_var = tk.StringVar()
        self.recherche_var.trace_add("write", lambda *_: self._rafraichir_liste())
        ttk.Entry(barre, textvariable=self.recherche_var).grid(row=0, column=1, sticky="ew")
        ttk.Button(barre, text="+ Ajouter", style="Accent.TButton",
                   command=lambda: DialogueEntree(self, "Nouvelle entrée", on_valider=self._ajouter_entree)
                   ).grid(row=0, column=2, padx=(8, 0))
        ttk.Button(barre, text="🔒 Verrouiller", command=self.verrouiller).grid(row=0, column=3, padx=(8, 0))

        cadre_arbre = ttk.Frame(f, style="Carte.TFrame")
        cadre_arbre.grid(row=1, column=0, sticky="nsew")
        cadre_arbre.columnconfigure(0, weight=1)
        cadre_arbre.rowconfigure(0, weight=1)
        self.arbre = ttk.Treeview(cadre_arbre, columns=("service", "identifiant", "modifie"),
                                  show="headings", selectmode="browse")
        for col, titre, larg in (("service", "Service / site", 200), ("identifiant", "Identifiant", 200),
                                 ("modifie", "Modifié le", 140)):
            self.arbre.heading(col, text=titre, anchor="w")
            self.arbre.column(col, width=larg, anchor="w")
        self.arbre.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(cadre_arbre, orient="vertical", command=self.arbre.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.arbre.configure(yscrollcommand=sb.set)
        self.arbre.bind("<Double-1>", lambda e: self._copier_selection("mot_de_passe"))
        self.arbre.bind("<<TreeviewSelect>>", lambda e: self._maj_boutons_liste())

        actions = ttk.Frame(f, style="Carte.TFrame")
        actions.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        self.btns_sel = [
            ttk.Button(actions, text="Copier le mot de passe",
                       command=lambda: self._copier_selection("mot_de_passe")),
            ttk.Button(actions, text="Copier l'identifiant",
                       command=lambda: self._copier_selection("identifiant")),
            ttk.Button(actions, text="Modifier…", command=self._modifier_selection),
            ttk.Button(actions, text="Supprimer", style="Danger.TButton", command=self._supprimer_selection),
        ]
        for i, b in enumerate(self.btns_sel):
            b.pack(side="left", padx=(0 if i == 0 else 8, 0))
        ttk.Label(f, text="Astuce : double-cliquez sur une ligne pour copier son mot de passe.",
                  style="Discret.TLabel").grid(row=3, column=0, sticky="w", pady=(8, 0))
        self._rafraichir_liste()

    def _rafraichir_liste(self):
        if not hasattr(self, "arbre") or not self.arbre.winfo_exists():
            return
        self.arbre.delete(*self.arbre.get_children())
        for e in self.coffre.rechercher(self.recherche_var.get()):
            self.arbre.insert("", "end", iid=e["id"],
                              values=(e["service"], e["identifiant"], e["modifie_le"].replace("T", " ")[:16]))
        self._maj_boutons_liste()

    def _maj_boutons_liste(self):
        etat = "normal" if self.arbre.selection() else "disabled"
        for b in self.btns_sel:
            b.config(state=etat)

    def _selection(self):
        sel = self.arbre.selection()
        return self.coffre.obtenir(sel[0]) if sel else None

    def _copier_selection(self, champ):
        e = self._selection()
        if e:
            self.copier_dans_presse_papiers(e[champ])

    def _modifier_selection(self):
        e = self._selection()
        if not e:
            return

        def valider(service, identifiant, mdp, notes):
            self.coffre.modifier(e["id"], service=service, identifiant=identifiant, mot_de_passe=mdp, notes=notes)
            self._rafraichir_liste()
            self.arbre.selection_set(e["id"])
            self.statut_var.set("Entrée mise à jour.")

        DialogueEntree(self, "Modifier l'entrée", service=e["service"], identifiant=e["identifiant"],
                       mot_de_passe=e["mot_de_passe"], notes=e["notes"], on_valider=valider)

    def _supprimer_selection(self):
        e = self._selection()
        if e and messagebox.askyesno("Supprimer", f"Supprimer définitivement « {e['service']} » ?",
                                     icon="warning", parent=self):
            self.coffre.supprimer(e["id"])
            self._rafraichir_liste()
            self.statut_var.set("Entrée supprimée.")

    def _ajouter_entree(self, service, identifiant, mdp, notes):
        self.coffre.ajouter(service, identifiant, mdp, notes)
        self.statut_var.set(f"« {service} » enregistré dans le coffre.")
        if hasattr(self, "arbre") and self.arbre.winfo_exists():
            self._rafraichir_liste()

    def _exiger_coffre_ouvert(self) -> bool:
        if self.coffre.deverrouille:
            return True
        self.onglets.select(self.onglet_coffre)
        self.statut_var.set("Ouvrez (ou créez) d'abord le coffre-fort, puis réessayez.")
        return False

    # --- sécurité ---------------------------------------------------------
    def verrouiller(self):
        self.coffre.verrouiller()
        self._afficher_etat_coffre()
        self.statut_var.set("Coffre verrouillé.")

    def _activite(self, _evt=None):
        self._derniere_activite = time.monotonic()

    def _verifier_inactivite(self):
        if self.coffre.deverrouille and time.monotonic() - self._derniere_activite > DELAI_VERROUILLAGE_AUTO:
            self.verrouiller()
            self.statut_var.set("Coffre verrouillé automatiquement après 5 min d'inactivité.")
        self.after(5000, self._verifier_inactivite)

    def _quitter(self):
        if self._minuteur_presse_papiers:
            self._effacer_presse_papiers()
        self.coffre.verrouiller()
        self.destroy()


class DialogueEntree(tk.Toplevel):
    def __init__(self, parent: Application, titre: str, service="", identifiant="", mot_de_passe="",
                 notes="", on_valider=None):
        super().__init__(parent)
        self.parent = parent
        self.on_valider = on_valider
        self.title(titre)
        self.configure(bg=COULEUR_CARTE)
        self.transient(parent)
        self.resizable(False, False)

        f = ttk.Frame(self, style="Carte.TFrame", padding=20)
        f.pack(fill="both", expand=True)
        f.columnconfigure(0, weight=1)

        self.v_service = tk.StringVar(value=service)
        self.v_ident = tk.StringVar(value=identifiant)
        self.v_mdp = tk.StringVar(value=mot_de_passe)
        self.v_voir = tk.BooleanVar(value=False)

        ttk.Label(f, text="Service / site *", style="Carte.TLabel").grid(row=0, column=0, sticky="w")
        e_service = ttk.Entry(f, textvariable=self.v_service, width=44)
        e_service.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 10))
        ttk.Label(f, text="Identifiant / e-mail", style="Carte.TLabel").grid(row=2, column=0, sticky="w")
        ttk.Entry(f, textvariable=self.v_ident).grid(row=3, column=0, columnspan=2, sticky="ew", pady=(2, 10))

        ttk.Label(f, text="Mot de passe *", style="Carte.TLabel").grid(row=4, column=0, sticky="w")
        lm = ttk.Frame(f, style="Carte.TFrame")
        lm.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(2, 4))
        lm.columnconfigure(0, weight=1)
        self.e_mdp = ttk.Entry(lm, textvariable=self.v_mdp, show="•", font=(POLICE_MONO, 11))
        self.e_mdp.grid(row=0, column=0, sticky="ew")
        ttk.Button(lm, text="Générer", command=self._generer).grid(row=0, column=1, padx=(6, 0))
        ttk.Checkbutton(f, text="Afficher", variable=self.v_voir, style="Carte.TCheckbutton",
                        command=lambda: self.e_mdp.config(show="" if self.v_voir.get() else "•")
                        ).grid(row=6, column=0, sticky="w", pady=(0, 10))

        ttk.Label(f, text="Notes", style="Carte.TLabel").grid(row=7, column=0, sticky="w")
        self.t_notes = tk.Text(f, height=3, width=44, relief="solid", bd=1, font=(POLICE, 10),
                               highlightthickness=0)
        self.t_notes.grid(row=8, column=0, columnspan=2, sticky="ew", pady=(2, 14))
        self.t_notes.insert("1.0", notes)

        b = ttk.Frame(f, style="Carte.TFrame")
        b.grid(row=9, column=0, columnspan=2, sticky="e")
        ttk.Button(b, text="Annuler", command=self.destroy).pack(side="left")
        ttk.Button(b, text="Enregistrer", style="Accent.TButton", command=self._valider).pack(side="left", padx=(8, 0))

        self.bind("<Escape>", lambda e: self.destroy())
        e_service.focus_set()
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()

    def _generer(self):
        self.v_mdp.set(generer_mot_de_passe(20))

    def _valider(self):
        service, mdp = self.v_service.get().strip(), self.v_mdp.get()
        if not service or not mdp:
            messagebox.showwarning("Champs requis", "Le service et le mot de passe sont obligatoires.", parent=self)
            return
        if self.on_valider:
            self.on_valider(service, self.v_ident.get(), mdp, self.t_notes.get("1.0", "end").strip())
        self.destroy()


def main():
    app = Application()
    app._generer()
    app.mainloop()


if __name__ == "__main__":
    main()
