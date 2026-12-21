# Guide d’installation et de synchronisation

Version expérimentale, sans serveur ChatGPT. Cette copie ne modifie pas l'application existante. Elle contient le catalogue actuel de 190 verbes, les fiches, exemples, mnémotechniques, conjugaisons, révisions, découverte et statistiques. Le catalogue est **une réserve**, pas le paquet personnel : seuls les verbes introduits, travaillés ou ajoutés personnellement entrent en révision. Par défaut, trois nouvelles découvertes par jour.

## Deux dépôts séparés

- **Code public** : ce projet (Python/Tkinter et PWA dans `docs/`), catalogue commun. Aucun résultat personnel ni jeton.
- **Progression privée** : un dépôt GitHub indépendant pour chacun, jamais un fork public. Le fichier `progress.json` contient événements, découvertes, révision, réglages et verbes personnalisés. Les clients vérifient que le dépôt est privé avant chaque synchronisation.

## Installation

Clone le **dépôt de code**. Un fork est facultatif pour héberger une PWA personnelle. Dans le clone :

```sh
bash setup.sh
```

La commande installe un lanceur distinct, crée si nécessaire ton dépôt privé de progression et vérifie sa visibilité. Elle nécessite Python/Tkinter et GitHub CLI. Elle ne crée ni ne publie de dépôt public. Tu peux préciser un autre dépôt privé en argument. Lancer : `~/.local/bin/nihongo-verbes-open`. Dossier local distinct : `~/.local/share/nihongo-verbes-open` (ou XDG_DATA_HOME).

Pour la PWA : lance `bash setup.sh --pages` dans ton fork public (le script refuse tout dépôt de code privé), ou dans le fork public, Settings → Pages → Deploy from a branch → main → /docs. Une fois publiée, ouvrir l'URL indiquée par GitHub. Sur iPhone, Safari → Partager → Sur l'écran d'accueil. Sur Ubuntu/Mac, utiliser le navigateur ou le lanceur natif. Tout reste disponible localement après la première ouverture en ligne et l'installation du cache.

## Relier les appareils

Créer sur GitHub un fine-grained personal access token limité exclusivement au dépôt privé de progression, permission Contents lecture/écriture et Metadata lecture. Choisir une durée adaptée et renouveler à expiration. Ne jamais l'inscrire dans Git, le partager dans un chat ni l'utiliser dans un site dont tu ne maîtrises pas le code. Un jeton distinct par appareil permet de révoquer séparément les accès.

Le natif installé via setup.sh utilise automatiquement la session GitHub CLI déjà ouverte, avec un profil isolé par dépôt. Les jetons manuels restent une alternative si on préfère limiter les droits au dépôt. Pour le Web, ouvrir Progression → Relier mes appareils. L’assistant guide la création du dépôt privé, ouvre le formulaire de jeton prérempli et demande uniquement de coller le jeton. Sur un appareil déjà associé, choisir Gérer la connexion pour renouveler le jeton. Le jeton est enregistré localement (fichier 0600 en Python ; stockage local du navigateur pour la PWA). Il n'est pas envoyé au site statique, seulement à l'API GitHub. Le stockage navigateur n'est pas un coffre-fort : tout script exécuté dans la même origine peut le lire. La sécurité dépend donc du code et de l'intégrité du site. Révoquer le jeton dans GitHub si nécessaire. Ne pas rendre le dépôt de progression public, même ultérieurement.

## Synchronisation

Les événements ont un identifiant unique et une révision. Un conflit de SHA lors d'une écriture GitHub déclenche une relecture et une fusion ; un événement déjà présent n'est pas recompilé en double. Une correction gagne sur l'ancienne révision. Les découvertes conservent la première date ; les autres réglages et calendriers de révision fusionnent selon dernière modification (horloges raisonnablement synchronisées). Les définitions personnalisées concurrentes du même identifiant sont départagées de manière déterministe, pas fusionnées manuellement. Deux appareils hors ligne peuvent dépasser la limite quotidienne avant leur reconnexion : aucun apprentissage n'est perdu.

Les réponses sont enregistrées localement et synchronisées au retour de la connexion si le jeton est encore valide. La PWA doit être ouverte pour synchroniser. Le fichier Git contient toutes les réponses : pour un usage long, prévoir une évolution du stockage (taille de fichier, quotas API, historique Git). Il n'y a aucune promesse de disponibilité illimitée du service GitHub.

## Développement / tests

```sh
python3 nihongo.py --check
python3 -m unittest discover -v
python3 -m http.server 8000 --directory docs
```

Ouvrir http://localhost:8000/ pour tester la PWA. Node.js est requis pour le test de parité Python/JS. Les tests utilisent une API GitHub simulée ; ils ne valident pas les autorisations, l'installation iOS réelle, ni la migration des comptes existants.

Avant migration : effectuer une sauvegarde et vérifier une migration sur un seul appareil de référence. Ne pas importer la même progression plusieurs fois depuis des appareils différents. Ne pas utiliser cette bêta pour remplacer ton environnement actuel avant vérification réelle.

## Licence

GPL-3.0-only : les utilisateurs peuvent consulter, utiliser, modifier et redistribuer le logiciel conformément à cette licence. En cas de redistribution d'une version modifiée du logiciel couvert, le code source correspondant doit rester disponible sous GPL. Voir [LICENSE](LICENSE).

La base personnelle de chaque utilisateur reste privée et ne fait pas partie du code distribué. Les données pédagogiques fournies sont un catalogue de travail, à enrichir et à vérifier ; une source tierce ajoutée doit être accompagnée de sa provenance et de sa licence.

## Profils séparés

Pour tester sans toucher à la base déjà associée, lancer :

```sh
NIHONGO_OPEN_PROFILE=production ~/.local/bin/nihongo-verbes-open
```

Ce profil est vide et indépendant du profil par défaut. Ne pas l'utiliser pour importer l'ancienne progression avant validation de la procédure de migration. Le bouton « Synchroniser la progression » est distinct de l'actualisation du catalogue. Les réponses en attente sont retentées toutes les 15 secondes quand l'application est ouverte.

## Migration depuis l'ancienne application

1. Synchronise l'ancienne application Ubuntu, puis ferme-la. Utilise cette seule machine comme source de référence.
2. Garde une copie de `~/.local/share/nihongo-verbes/progression.json` et de son dossier.
3. Dans le nouveau clone, lance `bash setup.sh --migrate`.
4. Le programme lit la sauvegarde sans la modifier, vérifie que les réponses, les statistiques et l'historique concordent, puis demande confirmation avant le transfert vers un dépôt privé vide. Le profil de destination est distinct du profil de test.
5. Après transfert, il relit le dépôt et compare les statistiques, l'historique, les données d’apprentissage, les préférences et les verbes personnalisés avant de sélectionner le nouveau profil.

Ne configure pas les autres appareils avant d'avoir vérifié cette migration. Si elle échoue, ne répète pas sur d'autres sauvegardes : conserve l'ancienne application et le dépôt privé. Sur les autres ordinateurs, utilise ensuite `bash setup.sh` sans `--migrate`.

La session GitHub CLI peut avoir des autorisations plus larges qu'un jeton limité. L'application utilise `gh api` sans copier ni afficher le jeton ; garde le code de ton clone sous contrôle et utilise uniquement une version de confiance. La PWA ne peut pas réutiliser cette session CLI.
