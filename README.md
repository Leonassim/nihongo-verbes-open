# Nihongo Verbes Open

Application libre pour apprendre les verbes japonais : conjugaison, vocabulaire, découverte et révisions espacées.

## Installation

```bash
git clone https://github.com/Leonassim/nihongo-verbes-open.git
cd nihongo-verbes-open
bash setup.sh
```

Prérequis : Python 3 avec Tkinter, Git et GitHub CLI (`gh`).

Le script installe l'application et associe automatiquement un dépôt privé de progression. Lance ensuite `~/.local/bin/nihongo-verbes-open`. Aucun fork ni jeton manuel nécessaire pour le natif.

La PWA utilise le même dépôt privé. Son assistant intégré guide la création du dépôt et du jeton limité nécessaire pour la connecter. Un fork est facultatif si tu veux héberger ta propre version.

Pour migrer une ancienne progression ou configurer la PWA, voir le [guide](GUIDE.md).

[Licence GPL-3.0](LICENSE) · Bêta · 190 verbes.
