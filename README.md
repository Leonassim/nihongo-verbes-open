# Nihongo Verbes Open

Application libre pour apprendre les verbes japonais : conjugaison, vocabulaire, découverte et révisions espacées.

- Application Python (Ubuntu et macOS).
- PWA installable sur iPhone et dans un navigateur.
- Catalogue commun de 190 verbes, utilisable hors ligne.
- Progression personnelle synchronisée dans un dépôt GitHub privé.

## Installation

Forker ce dépôt, puis :

```bash
git clone https://github.com/VOTRE_COMPTE/nihongo-verbes-open.git
cd nihongo-verbes-open
bash setup.sh --pages
```

Prérequis : Python 3 avec Tkinter, Git et GitHub CLI (`gh`).

Le script installe l'application, crée un dépôt privé de progression au besoin et active GitHub Pages sur le fork public. Il guide ensuite l'association des appareils.

```bash
~/.local/bin/nihongo-verbes-open
```

Pour les détails de configuration, la confidentialité et les tests, voir le [guide](GUIDE.md).

## Licence

[GPL-3.0](LICENSE). La progression et les jetons GitHub ne doivent jamais être placés dans le dépôt public.

Version bêta : tests sur Ubuntu et Web réalisés ; macOS et iPhone restent à valider.
