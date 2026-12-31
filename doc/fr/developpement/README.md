# Guide du développement

Ce guide s'adresse aux développeurs de MachinCast. L'usage de l'interface est décrit dans le [guide de l'antenne](../utilisateur/README.md), l'installation et l'exploitation du poste dans le [guide d'administration](../administration/README.md).

- [Poste de développement](poste.md) : installer les outils, lancer les tests, refaire les captures d'écran du guide de l'antenne et des plugins.
- [Agent de code](agent.md) : ce que le dépôt donne à Claude Code et aux autres agents, ce qui reste sur chaque poste, et comment l'entretenir ([#991](https://github.com/dascritch/machincast/issues/991)).
- [Métriques de code](metriques.md) : le commentaire de chaque PR, ce que chaque chiffre mesure et comment lancer le harnais ([#738](https://github.com/dascritch/machincast/issues/738)).
- [Perplexité du code](perplexity.md) : la prévisibilité du code pour un modèle de langage local, par fichier et par fonction, et comment lancer la mesure ([#1274](https://github.com/dascritch/machincast/issues/1274)).
- [Publier une version](release.md) : préparer, vérifier et publier une release, ses nouveautés et son archive.
- [Écrire un plugin](plugins.md) : son répertoire, son manifest, sa vérification, son activation et ses points d'extension ([#348](https://github.com/dascritch/machincast/issues/348)).
- [Contrat des échanges avec Machin player](contrat-player.md) : les messages décrits en protobuf, leur code généré, et comment les faire évoluer ([#1088](https://github.com/dascritch/machincast/issues/1088)).
- [Document d'architecture](../architecture.md) : la vue d'ensemble au gabarit arc42, avec ses schémas C4 : contexte, briques, exécution, déploiement, décisions et risques ([#446](https://github.com/dascritch/machincast/issues/446)).
- [Spécification fonctionnelle](../spec.md) : le comportement visé, et sa mise en œuvre, ticket par ticket.
- Architecture : les décisions prises sont des règles, dans les [règles d'architecture](../regles/architecture.md). Ces pages en donnent le pourquoi, les exemples et les pistes à venir :
  - [Architecture événementielle, découplage et stratégie de tests](refactoring-evenements-et-tests.md) ;
  - [Découplage global, ports et adaptateurs](memo-decouplage-ports-adaptateurs.md) ;
  - [Motif : port, adaptateurs et suite de contrat](motif-port-adaptateur.md), appliqué à l'ordonnanceur ([#773](https://github.com/dascritch/machincast/issues/773)) ;
  - [ADR 774 : un sonore à l'antenne qui ne donne plus de son](adr-774-sonore-sans-son.md), la première transition de Machin player pilotée par un événement ([#774](https://github.com/dascritch/machincast/issues/774)) ;
  - [Comparatif des bibliothèques de gestion des résultats](comparatif-bibliotheques-result.md) ;
  - [Plugins et ports : couplage et testabilité](plugins-et-ports.md), le registre global, la connexion dans les points d'extension et les tests des plugins ([#738](https://github.com/dascritch/machincast/issues/738)) ;
  - [Module Push et bibliothèques Pub/Sub](analyse-push-et-pubsub.md), l'architecture de `machincast_push`, ses modes d'envoi et sa comparaison avec un courtier Pub/Sub ([#1124](https://github.com/dascritch/machincast/issues/1124), [#1138](https://github.com/dascritch/machincast/issues/1138)).
- [Plan de travail de la refactorisation](plan-de-travail-refactorisation.md) : les tranches, leur ordre et les points à trancher ([#738](https://github.com/dascritch/machincast/issues/738)).
- **Règles du projet**, à lire avant de modifier le code concerné :
  - [Développement](../regles/developpement.md), avant toute modification : tickets, branches, commits, definition of done ;
  - [Code](../regles/code.md) : langue et style du code, dépendances ;
  - [Messages et traductions](../regles/messages.md) ;
  - [Fichiers](../regles/fichiers.md) : les fichiers sonores, que MachinCast ne touche jamais, et ceux qu'il écrit ;
  - [Documentation](../regles/documentation.md) : quel guide pour quel public, langues, spécification ;
  - [Tests](../regles/tests.md) ;
  - [Architecture](../regles/architecture.md) : base de données derrière des ports, dépendances injectées, couches ;
  - [Base de données](../regles/base-de-donnees.md) ;
  - [Machin player](../regles/binaire-lecture.md) ;
  - [Machin indexer](../regles/indexation.md) ;
  - [Machin interface](../regles/interface.md) ;
  - [Wrapper Machin, configuration, install.sh](../regles/wrapper.md).
- [AGENTS.md](../../../AGENTS.md) : les commandes du quotidien, la règle à lire selon le code modifié, et les impératifs, en une page que les agents de code chargent à chaque session.
- Les tickets : [GitHub Issues](https://github.com/dascritch/machincast/issues).

## Où va la documentation

Chaque public a son guide ([#128](https://github.com/dascritch/machincast/issues/128)) :

| Public | Guide | Ce qu'il contient |
| --- | --- | --- |
| Équipe de l'antenne | [doc/fr/utilisateur](../utilisateur/README.md) | Le métier de l'antenne et l'interface graphique, avec ses captures d'écran, sans commande à taper. Le menu **Aide → Documentation** l'ouvre. |
| Administrateur du poste | [INSTALL.md](../../../INSTALL.fr.md) et [doc/fr/administration](../administration/README.md) | L'installation, les commandes, la configuration, l'indexation et la diffusion en ligne de commande, les messages et les droits. |
| Développeur | ce guide | Le poste de développement, la spécification et les règles. |

`doc/fr/utilisation.md` est un index vers ces trois guides.
