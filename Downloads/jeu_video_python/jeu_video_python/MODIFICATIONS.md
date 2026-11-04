# Modifications apportées au projet

## Robustesse (critère « sans plantage »)

| Problème dans la version d'origine | Correction |
|---|---|
| MongoDB éteint → le jeu plante avec une longue trace d'erreur (après ~30 s d'attente) | Connexion testée au démarrage (`ping`, délai 3 s) et message clair : « Vérifie que le serveur MongoDB est démarré » |
| `Ctrl+C` ou `Ctrl+D` → plantage (`KeyboardInterrupt` / `EOFError`) | Toutes les saisies passent par `lire()`. Au menu, on quitte proprement. Pendant la création d'équipe, on revient au menu. Pendant les combats, la partie est abandonnée et **le score est sauvegardé** |
| Une nouvelle connexion `MongoClient` à chaque requête, jamais fermée | Un seul client partagé, fermé à la sortie |
| Risque de **boucle infinie** si aucun camp ne peut blesser l'autre (ATK ≤ DEF des deux côtés) | Garde-fou `combat_bloque()` : le monstre s'enfuit et la vague est gagnée |
| Base vide → plantage au moment de jouer | `main.py` détecte une base vide et l'initialise automatiquement |
| Nom d'utilisateur sans limite de taille (ce qui casse l'alignement du classement) | Nom limité à 20 caractères, espaces nettoyés, caractères invisibles refusés |
| Données mal formées en base → `KeyError` | `depuis_dict()` valide les données et lève une erreur claire |

## Base de données

- `db_init.py` **n'efface plus le classement** à chaque exécution. Pour le remettre à zéro : `--reset-scores`.
- Tout l'historique des scores est conservé (avec la date). Le top 3 est calculé par requête (tri + `limit(3)`).
  À égalité de vagues, le score le plus ancien passe devant.
- Index ajoutés : `nom` unique sur personnages et monstres, `(vagues, date)` sur les scores.
- Configuration centralisée dans `utils.py`, surchargeable par les variables d'environnement `MONGO_URI` et `MONGO_DB`.
- Correction : `insert_many` modifiait les listes `PERSONNAGES` et `MONSTRES` (ajout d'un `_id`). On insère maintenant des copies.

## Code

- `models.py` : `Personnage` et `Monstre` avaient un code identique. Ils héritent maintenant d'une classe commune `Combattant` (plus de duplication).
- `Equipe` refuse elle-même les doublons et les équipes de plus de 3 personnages.
- Variable inutilisée supprimée dans `main.py`. Codes de retour (`sys.exit`) ajoutés.
- Ajout de `requirements.txt`, `.gitignore` et de **tests unitaires** (`tests/test_models.py`, 11 tests, sans MongoDB).

## Interface joueur

- Menu de création conforme à l'énoncé : l'équipe actuelle s'affiche en premier, au format `Nom - X ATK - X DEF - X PV`.
- Les personnages déjà choisis sont marqués « ✔ déjà choisi ».
- `0` retire le dernier personnage ajouté, et l'équipe est confirmée à la fin (o/n). En cas de refus, on recommence.
- Barres de PV pour le monstre et l'équipe à chaque vague. Numéro du tour affiché pendant le combat.
- Fin de partie : score, **rang du joueur** (« 2e sur 15 parties ») et message « NOUVEAU RECORD ! ».
- Classement avec médailles et date du score.
- Pause après l'affichage du classement, pour que l'écran ne défile pas tout de suite.
