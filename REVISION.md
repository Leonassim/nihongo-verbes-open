# Révision optimisée

La session utilise uniquement les verbes personnels (découverts, ajoutés ou déjà pratiqués) et les compétences autorisées dans le programme. La découverte du jour reste distincte, accessible depuis la révision ; elle ne dépasse pas automatiquement son quota.

## Choix des questions

- Rappels à échéance : ancienneté du retard, retard relatif à l’intervalle et difficulté. Les anciennes réponses non datées sont considérées comme dues une première fois.
- Verbes découverts depuis sept jours : réserver régulièrement des questions de rappel actif et compréhension, plus les formes de base autorisées. Les nouvelles formes sont introduites progressivement en mode sans programme explicite ; les compétences anciennes déjà travaillées restent éligibles.
- Retour après trois jours ou forte dette : plus de créneaux pour les échéances, sans supprimer complètement les nouveaux apprentissages.
- Une même compétence n’est proposée qu’une fois par série, sauf erreur : un rappel supplémentaire, mélangé à la série après 2 à 5 autres questions si possible. Les dernières erreurs sont quand même reposées en fin de série même si le délai doit être raccourci. Une seconde erreur reste à échéance pour la prochaine série.
- Les bonnes réponses dont l’échéance future est déjà fixée ne sont pas choisies en mode optimisé. Le mode manuel reste disponible.
- Le dictionnaire est demandé depuis MASU, et le vocabulaire FR→JP depuis le français : ce sont deux compétences distinctes.

Les intervalles persistants existants sont conservés : échec = échéance aujourd’hui ; réussite à échéance = 1, 2, 4, 8… jusqu’à 90 jours. Une réussite anticipée ne décale pas l’échéance. Aucun historique n’est réinitialisé.

## Vocabulaire

Dans Vocabulaire → Réviser, les durées Courte, Moyenne et Optimale appliquent la même politique aux traductions FR→JP, JP→FR ou aux deux sens. Les échéances sont séparées par sens ; la sélection Mes verbes inclut par défaut le jeu personnel (découvertes, ajouts, conjugaisons déjà pratiquées et autres compétences déclarées ou testées), jamais les verbes inconnus du catalogue. Le tirage mélange les priorités proches au lieu de suivre un ordre fixe. Si le travail à échéance est inférieur à la durée choisie, la série est complétée par des rappels anticipés de verbes déjà appris (12, 24 ou 40 au minimum si disponibles). Une réussite anticipée ne repousse pas l’échéance. La sélection « À échéance » reste stricte, et les longueurs numériques et Tous restent des séries manuelles.

## Durées conseillées

| Durée | Nombre indicatif | Rôle |
|---|---:|---|
| Courte | 12–24 | Entretenir les rappels et quelques nouveaux apprentissages |
| Moyenne (par défaut) | 24–48 | Couvrir davantage les échéances et les nouveautés |
| Optimale | 40–90 | Couvrir une large part des rappels et progresser sur les compétences disponibles |

Si moins de questions sont disponibles, les trois nombres peuvent être inférieurs ou égaux. Le calcul utilise le nombre de rappels dus, de compétences nouvelles et de compétences récentes ; il ne dépend pas du nombre total de mots du dictionnaire. Les nombres recommandés correspondent au premier passage. Chaque première erreur ajoute une question au compteur, sans supprimer de question prévue. Le plafond est donc deux fois le nombre initial ; reclasser une réponse comme correcte annule son rappel supplémentaire. Si une grosse dette subsiste, le bilan indique les rappels dus restants. Une session peut se terminer plus tôt s’il n’y a plus de question pertinente. Les séries manuelles de 5, 10, 20 ou libres sont inchangées.

Cette politique est un réglage heuristique, pas un modèle calibré de rétention individuelle. La répétition espacée et le rappel actif constituent les principes de base (Dunlosky et al., 2013, https://doi.org/10.1177/1529100612453266) ; les proportions, tailles et plafonds sont des choix pédagogiques à évaluer selon l’usage. Aucun nombre de questions ne garantit de ne jamais oublier.

Tests : `python3 -m unittest test_adaptive test_learning test_program` et `node --test tests/adaptive.test.mjs tests/program.test.mjs`.
