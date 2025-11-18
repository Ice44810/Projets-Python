import random

# Liste de mots possibles
mots = ["python", "voiture", "ordinateur", "soleil", "maison", "oiseau", "television"]

# Choix du niveau de difficulté
print("Choisissez un niveau de difficulté :")
print("1 - Facile (10 erreurs)")
print("2 - Normal (8 erreurs)")
print("3 - Difficile (5 erreurs)")

choix = input("Votre choix : ")

if choix == "1":
    limite_erreurs = 10
elif choix == "3":
    limite_erreurs = 5
else:
    limite_erreurs = 8  # par défaut

print("\nVous avez droit à", limite_erreurs, "erreurs maximum.\n")

# L'ordinateur choisit un mot
mot = random.choice(mots)

# Le mot caché
mot_cache = ["_"] * len(mot)

erreurs = 0
lettres_jouees = set()   # pour éviter de rejouer la même lettre

print("Bienvenue au jeu du Pendu !")
print("Le mot contient", len(mot), "lettres.")
print(" ".join(mot_cache))

# Boucle de jeu
while "_" in mot_cache and erreurs < limite_erreurs:
    lettre = input("Entrez une lettre : ").lower()

    # Vérifier si la lettre a déjà été jouée
    if lettre in lettres_jouees:
        print("⚠️ Vous avez déjà utilisé cette lettre :", lettre)
        continue  # on recommence la boucle sans pénalité

    # Ajouter la lettre dans les lettres jouées
    lettres_jouees.add(lettre)

    if lettre in mot:
        print("✔️ Bonne lettre !")
        # Remplacer les '_' par la lettre correcte
        for i in range(len(mot)):
            if mot[i] == lettre:
                mot_cache[i] = lettre
    else:
        erreurs += 1
        print("❌ Mauvaise lettre ! (Erreur :", erreurs, "/", limite_erreurs, ")")

    print("Mot :", " ".join(mot_cache))
    print("Lettres utilisées :", ", ".join(sorted(lettres_jouees)))
    print()

# Fin du jeu
if "_" not in mot_cache:
    print("🎉 Bravo ! Vous avez trouvé le mot :", mot)
else:
    print("💀 Vous avez perdu… Le mot était :", mot)
    
# Fin de jeu