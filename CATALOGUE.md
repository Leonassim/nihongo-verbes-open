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
