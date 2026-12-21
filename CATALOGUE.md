# Catalogue

300 verbes, dont 79 nouveaux dans la version 5.9.0. Chaque verbe a un niveau estimé, un contexte, un exemple traduit et une aide de mémorisation. Les nouvelles aides sont des rappels actifs situés dans des scènes concrètes, non des étymologies inventées.

| Niveau estimé | Verbes |
|---|---:|
| N5 | 84 |
| N4 | 108 |
| N3 | 81 |
| N2 | 22 |
| N1 | 5 |

Les identifiants et les données préexistantes sont conservés : une mise à jour n'ajoute pas de verbes déjà appris à la progression. Les niveaux sont des estimations pédagogiques et la colonne `frequence` une **priorité éditoriale**, pas une mesure de fréquence (0 = essentiel prioritaire ; 1 = quotidien ; 2 = courant ou contextuel ; 3 = plus spécialisé).

## Références

- [FAQ officielle JLPT](https://www.jlpt.jp/sp/e/faq/) : pas de liste exhaustive officielle pour les niveaux actuels.
- [JapanDict — verbes](https://www.japandict.com/lists/pos/verb?page=1) et [Practice JLPT — verbes](https://practicejlpt.com/vocabulary/verbs/) : repères lexicaux et niveaux indicatifs consultés pour orienter la sélection ; aucune liste, traduction ou phrase importée en masse.
- [JMdict](https://www.edrdg.org/jmdict/j_jmdict.html) et [licence EDRDG](https://www.edrdg.org/edrdg/licence.html) : dictionnaire multilingue à étudier pour les futures vérifications.
- [Corpus de conversations quotidiennes CEJC (NINJAL)](https://www2.ninjal.ac.jp/conversation/cejc/cejc-wc.html) : source à étudier pour mesurer les usages oraux. Aucune donnée de corpus redistribuée ; vérifier les conditions de réutilisation avant intégration.

Objectif suivant : aller vers 500 verbes avec contrôle lexical et fréquence documentée. Les traductions, exemples et rappels sont des contenus éditoriaux, à faire relire par des locuteurs natifs. Les tests contrôlent la cohérence structurelle des fichiers, pas leur exactitude linguistique exhaustive.

Pour tester la cohérence des versions ordinateur et Web : `python3 -m unittest test_catalogue -v`.


## Lexique intégral (5.10.0)

Un deuxième catalogue de référence, distinct du répertoire d’apprentissage et des données personnelles, est disponible via Mes verbes → Lexique intégral sur le Web et le bureau. Le fichier officiel JMdict du 21 décembre 2026 a été importé : 27 456 entrées contenant des sens verbaux (y compris les constructions en suru, auxiliaires, expressions verbales et certains verbes archaïques), dont 5 882 portant un marqueur de priorité JMdict. Ce sont des entrées du dictionnaire, non autant de verbes indépendants.

Les identifiants JMdict, les graphies, lectures et restrictions, groupes grammaticaux, transitivité lorsqu’indiquée, registres/domaines, marqueurs de priorité et sens anglais des sens verbaux sont conservés. Les lectures romanisées sont automatiques et indicatives. Les liens vers les fiches existantes comparent graphie et lecture, sans certifier tous les sens. Aucun niveau JLPT ni fréquence orale n’est inventé.

La licence EDRDG ne couvre pas automatiquement les glossaires français : seuls les sens anglais sont importés, et les 300 fiches françaises existantes restent intactes. **Aucune entrée brute n’est proposée automatiquement dans les exercices** ; la validation pédagogique et la traduction française sont nécessaires avant promotion dans le catalogue d’apprentissage. Le programme « Catalogue complet » désigne toujours les fiches d’apprentissage disponibles.

### Actualiser les données du dictionnaire (au moins mensuellement)

```bash
curl -fL https://www.edrdg.org/pub/Nihongo/JMdict.gz -o /tmp/JMdict.gz
python3 import_jmdict.py /tmp/JMdict.gz
python3 -m unittest test_lexicon test_catalogue
node --test tests/lexicon.test.mjs
```

Actualiser les nombres du README, la date de téléchargement dans NOTICE.txt et incrémenter le cache de docs/sw.js avant publication. Conserver les identifiants des fiches pédagogiques ; ne jamais régénérer les données personnelles à partir du dictionnaire. Les fichiers part-*.txt sont des blocs JSON gzip encodés en base64, reproductibles depuis la source. Leur licence est CC BY-SA 4.0 ; voir [NOTICE](docs/lexicon-data/NOTICE.txt).
