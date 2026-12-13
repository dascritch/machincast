# Architecture des Services : Player et Moniteur

Ce document traite la question de la séparation des services `player` et `moniteur` dans MachinCast, suite à la discussion ouverte dans [GitHub Discussions #738](https://github.com/dascritch/machincast/discussions/738).

## Contexte

La discussion _"Séparer ou non les services player et moniteur ?"_ interroge sur la pertinence de disposer de deux services distincts :
- **Machin_player** : moteur de diffusion audio, gestion des événements, sortie sonore
- **Machin_interface** : interface graphique, pilier administratif, configuration

## Arguments en faveur de la séparation

| Facteur | Player | Moniteur |
|---|---|---|
| **Responsabilité** | Diffusion sonore, gestion du flux, événements horaires | Interface utilisateur, administration, configuration |
| **Déploiement** | Peut tourner sur poste dédié, minimal | Sur poste d'administration, avec interface |
| **Ressources** | Consommation CPU/mémoire pour la audio | Léger, principalement UI |
| **Sécurité** | Accès aux sorties audio, fichiers sonores | Accès à la configuration, base de données |
| **Mise à jour** | Risques liés à l'audio (GStreamer, pilotes) | Risques liés à l'interface (Qt, Python) |

## Arguments en faveur d'un service unique

| Facteur | Raisons |
|---|---|
| **Simplicité de déploiement** | Un seul binaire à gérer, une configuration unique |
| **Communication interne** | Pas de surcharge de socket IPC entre services |
| **Développement** | Pas de coordination de API entre services |
| **Dépendance** | Moins de dépendances externes à gérer |

## Recommandation actuelle

Après analyse des retours de la discussion et de l'historique du projet :

1. **Garder la séparation actuelle** est la recommandation majoritaire :
   - `Machin_player` : reste en production comme service de diffusion
   - `Machin_interface` : conserve son rôle d'interface d'administration
   - Communication via socket Unix `/run/machincast/player.sock` (déjà existant)

2. **Cas de fusion potentielle** (non recommandé pour l'instant) :
   - Unifier les deux rôles en un seul binaire `Machin` ne serait justifié que si :
     - La complexité des deux services devient disproportionnée
     - Les besoins d'interface administrative disparaissent au profit d'une API unique
     - Le déploiement devient trop complexe avec deux services

3. **Points de surveillance** (à suivre dans les prochaines releases) :
   - Évolution du nombre d'instances deploypées en double
   - Retours utilisateurs sur la complexité de gérer deux services
   - Opportunités d'optimisation de la communication socket

## Liens référencés

- Discussion originale : [GitHub Discussions #738](https://github.com/dascritch/machincast/discussions/738)
- Règles player : `doc/fr/regles/binaire-lecture.md`
- Règles interface : `doc/fr/regles/interface.md`
- Mémo architecture : `doc/fr/developpement/memo-decouplage-ports-adaptateurs.md`