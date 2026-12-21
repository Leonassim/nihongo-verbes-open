# Débuter avec Nihongo Verbes Open

## Sur téléphone ou navigateur

1. Ouvre [l’application](https://leonassim.github.io/nihongo-verbes-open/).
2. Sur iPhone, Safari → Partager → Sur l’écran d’accueil.
3. Pour retrouver ta progression sur plusieurs appareils, ouvre **Progression → Relier mes appareils** et suis l’assistant GitHub.

Sans compte, les exercices fonctionnent aussi : la progression reste sur cet appareil.

## Sur Ubuntu ou Mac

Installe Python 3 avec Tkinter, Git et [GitHub CLI](https://cli.github.com/), puis :

```sh
git clone https://github.com/Leonassim/nihongo-verbes-open.git
cd nihongo-verbes-open
bash setup.sh
```

L’installation associe ton compte GitHub et ton dépôt privé. Pour lancer ou mettre à jour :

```sh
~/.local/bin/nihongo-verbes-open
~/.local/bin/nihongo-verbes-open --update
```

## Mon programme

Dans **Mon programme**, choisis ton catalogue, tes formes et les découvertes du jour. Les niveaux JLPT sont indicatifs. Pendant un exercice, déclare une forme ou le vocabulaire d’un verbe déjà maîtrisé pour ne plus le réviser. Dans Mon programme, tu peux déclarer un niveau entier ou réactiver les compétences. Ces déclarations ne comptent pas comme réponses réussies.

## Synchronisation

Utilise le même dépôt privé (par défaut `nihongo-progress`) sur tous tes appareils. Aucun fork n’est nécessaire. La progression est enregistrée localement puis synchronisée lorsque l’application est ouverte et connectée.

Sur le Web, l’assistant ouvre les formulaires GitHub pour créer un dépôt **privé** et un jeton limité à ce seul dépôt (Contents: Read and write). Ne partage jamais ce jeton et ne rends pas le dépôt public. Le jeton reste dans le navigateur, dont le stockage n’est pas un coffre-fort. Pour le renouveler, ouvre **Gérer la connexion**. Sur ordinateur, le lanceur utilise la session GitHub CLI, dont les droits peuvent être plus larges.

## Migrer depuis l’ancienne application

1. Synchronise et ferme l’ancienne application sur un seul ordinateur. Sauvegarde son dossier `~/.local/share/nihongo-verbes`.
2. Dans le nouveau clone, lance `bash setup.sh --migrate`.
3. Confirme le transfert vers un dépôt privé vide et vérifie le résultat avant de connecter tes autres appareils.

Sur les autres ordinateurs, lance simplement `bash setup.sh`. Ne répète pas la migration.

## Développer

```sh
python3 -m unittest discover -v
python3 nihongo.py --check
python3 -m http.server 8000 --directory docs
```

Pour héberger ta propre PWA, crée un fork public et lance `bash setup.sh --pages`. Le code public et les données privées restent séparés. Licence [GPL-3.0](LICENSE).
