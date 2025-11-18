import secrets
import string
import tkinter as tk
from tkinter import simpledialog, messagebox

# définir l'alphabet
lettres = string.ascii_letters       # lettres majuscules et minuscules
chiffres = string.digits             # '0123456789'
special_chars = string.punctuation   # caractères spéciaux
alphabet = lettres + chiffres + special_chars

# créer une fenêtre principale
root = tk.Tk()
root.withdraw()  # on cache la fenêtre principale

# demander la longueur du mot de passe
pwd_length = simpledialog.askinteger("Longueur du mot de passe",
                                     "Entrez la longueur du mot de passe souhaitée:",
                                     minvalue=8, maxvalue=100)

if pwd_length is None:
    messagebox.showinfo("Annulé", "Vous n'avez pas entré de longueur. Le programme va se fermer.")
    exit()

# générer un mot de passe respectant les contraintes
while True:
    pwd = ''
    for i in range(pwd_length):
        pwd += secrets.choice(alphabet)

    if (any(char in special_chars for char in pwd) and
        sum(char in chiffres for char in pwd) >= 2):
        break

# afficher le mot de passe généré dans une fenêtre
messagebox.showinfo("Mot de passe généré", f"Votre mot de passe est :\n{pwd}")

# fermer la fenêtre principale
root.destroy()

# sources : https://geekflare.com/fr/password-generator-python-code/