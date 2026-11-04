"""
utils.py
Fonctions utilitaires : connexion DB, accès aux données, classement,
affichage et saisies utilisateur sécurisées.
"""

import os
from datetime import datetime, timezone

from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import PyMongoError

# ── Configuration (surchargeable par variables d'environnement) ──────────────

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = os.environ.get("MONGO_DB", "jeu_video")
TAILLE_CLASSEMENT = 3
LONGUEUR_NOM_MAX = 20

SEPARATEUR = "═" * 56
LIGNE = "─" * 56


class ErreurBaseDeDonnees(Exception):
    """Erreur lisible liée à MongoDB (connexion, données manquantes...)."""


# ── Connexion (un seul client partagé) ───────────────────────────────────────

_client = None


def get_db():
    """Retourne la base MongoDB (le client est créé une seule fois)."""
    global _client
    if _client is None:
        _client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
    return _client[DB_NAME]


def verifier_connexion():
    """Vérifie que MongoDB répond, sinon lève une erreur explicite."""
    try:
        get_db().client.admin.command("ping")
    except PyMongoError as e:
        raise ErreurBaseDeDonnees(
            f"Impossible de se connecter à MongoDB ({MONGO_URI}).\n"
            "     → Vérifie que le serveur MongoDB est bien démarré."
        ) from e


def fermer_connexion():
    global _client
    if _client is not None:
        _client.close()
        _client = None


def base_est_initialisee():
    db = get_db()
    return (db.personnages.count_documents({}) > 0
            and db.monstres.count_documents({}) > 0)


# ── Récupération des données ─────────────────────────────────────────────────

def get_tous_personnages():
    """Retourne tous les personnages (ordre d'insertion)."""
    return list(get_db().personnages.find({}, {"_id": 0}).sort("_id", ASCENDING))


def get_monstre_aleatoire():
    """Retourne un document monstre tiré aléatoirement."""
    resultats = list(get_db().monstres.aggregate([{"$sample": {"size": 1}}]))
    if not resultats:
        raise ErreurBaseDeDonnees("Aucun monstre en base. Lance d'abord : python db_init.py")
    doc = resultats[0]
    doc.pop("_id", None)
    return doc


# ── Scores / classement ──────────────────────────────────────────────────────

def sauvegarder_score(nom_joueur, vagues):
    """Enregistre le score (tout l'historique est conservé)."""
    get_db().scores.insert_one({
        "joueur": nom_joueur,
        "vagues": int(vagues),
        "date": datetime.now(timezone.utc),
    })


def get_classement(limite=TAILLE_CLASSEMENT):
    """Meilleurs scores ; à égalité, le plus ancien passe devant."""
    return list(
        get_db().scores.find({}, {"_id": 0})
        .sort([("vagues", DESCENDING), ("date", ASCENDING)])
        .limit(limite)
    )


def get_rang(vagues):
    """Rang d'un score parmi tous les scores enregistrés (1 = meilleur)."""
    scores = get_db().scores
    return scores.count_documents({"vagues": {"$gt": vagues}}) + 1, scores.count_documents({})


# ── Affichage ────────────────────────────────────────────────────────────────

def afficher_titre():
    print("\n" + SEPARATEUR)
    print("             ⚔️   JEU DE COMBAT PAR VAGUES   ⚔️")
    print(SEPARATEUR)


def afficher_classement():
    classement = get_classement()
    print("\n" + SEPARATEUR)
    print(f"               🏆  TOP {TAILLE_CLASSEMENT} DES MEILLEURS SCORES  🏆")
    print(SEPARATEUR)
    if not classement:
        print("  Aucun score enregistré pour le moment.")
    else:
        medailles = ["🥇", "🥈", "🥉"]
        for i, entree in enumerate(classement):
            medaille = medailles[i] if i < len(medailles) else f"{i + 1}."
            date = entree.get("date")
            date_txt = date.strftime("%d/%m/%Y") if isinstance(date, datetime) else ""
            print(f"  {medaille}  {entree.get('joueur', '?'):<{LONGUEUR_NOM_MAX}} "
                  f"{entree.get('vagues', 0):>4} vague(s)   {date_txt}")
    print(SEPARATEUR)


def afficher_liste_personnages(personnages, equipe):
    print("\n" + LIGNE)
    print("  PERSONNAGES DISPONIBLES")
    print(LIGNE)
    for i, p in enumerate(personnages, 1):
        deja = "  ✔ déjà choisi" if equipe.contient(p["nom"]) else ""
        print(f"  {i:>2}. {p['nom']:<12} {p['attaque']:>3} ATK - {p['defense']:>3} DEF"
              f" - {p['pv']:>4} PV{deja}")
    print(LIGNE)


def afficher_equipe(equipe, titre="📋 Équipe actuelle"):
    print(f"\n  {titre} ({len(equipe)}/{equipe.taille_max}) :")
    print(str(equipe))


def barre_pv(combattant, largeur=20):
    """Barre de vie textuelle, ex : ██████████░░░░░░░░░░"""
    plein = round(largeur * combattant.pv / combattant.pv_max) if combattant.pv_max else 0
    if combattant.pv > 0:
        plein = max(1, plein)
    return "█" * plein + "░" * (largeur - plein)


# ── Saisies utilisateur sécurisées ───────────────────────────────────────────

def lire(message=""):
    """input() qui transforme une fin de saisie (Ctrl+D / EOF) en interruption propre."""
    try:
        return input(message)
    except EOFError:
        print()
        raise KeyboardInterrupt from None


def pause(message="  [Appuie sur Entrée pour continuer...]"):
    lire(message)


def saisir_entier(message, min_val, max_val):
    """Demande un entier compris entre min_val et max_val (bornes incluses)."""
    while True:
        saisie = lire(message).strip()
        try:
            valeur = int(saisie)
        except ValueError:
            print("  ⚠️  Entrée invalide. Entre un nombre entier.")
            continue
        if min_val <= valeur <= max_val:
            return valeur
        print(f"  ⚠️  Entre un nombre entre {min_val} et {max_val}.")


def saisir_nom():
    """Demande un nom d'utilisateur non vide et de longueur raisonnable."""
    while True:
        nom = " ".join(lire("  Ton nom d'utilisateur : ").split())  # espaces nettoyés
        if not nom:
            print("  ⚠️  Le nom ne peut pas être vide.")
        elif len(nom) > LONGUEUR_NOM_MAX:
            print(f"  ⚠️  {LONGUEUR_NOM_MAX} caractères maximum.")
        elif not nom.isprintable():
            print("  ⚠️  Le nom contient des caractères invalides.")
        else:
            return nom


def demander_confirmation(message):
    """Question oui/non. Retourne True pour oui."""
    while True:
        reponse = lire(message).strip().lower()
        if reponse in ("o", "oui", "y", "yes"):
            return True
        if reponse in ("n", "non", "no"):
            return False
        print("  ⚠️  Réponds par 'o' (oui) ou 'n' (non).")
