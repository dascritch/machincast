# language: fr
Fonctionnalité: Les vues enregistrées d'un tableau
	En tant que programmatrice,
	je veux garder sous un nom les filtres que je repose chaque semaine,
	afin que toute la station les retrouve d'un clic.

	https://github.com/dascritch/machincast/issues/827 : un tableau d'incidents sur la doublure du port des vues. Ce qu'en
	garde la base est dans tests/contrat/test_saved_views_repository.py ; les vues dans la fenêtre principale, dans
	airplay_tab.feature.

	Contexte:
		Étant donné un tableau de colonnes « Horaire », « Niveau », « Message », qui se trie, et la station sans aucune vue

	Scénario: Sans filtre ni texte, il n'y a rien à enregistrer
		Alors l'entonnoir offre « Enregistrer cette vue… » inactif, « Renommer ou supprimer une vue… » inactif, « Retirer tous les filtres » inactif

	Scénario: Une vue garde les filtres, le texte et le tri, et les rend d'un clic
		Quand je filtre le niveau « warning », tape « blanc », et trie par « Horaire », en descendant
		Et j'enregistre la vue « Blancs de la semaine »
		Alors la barre d'état dit « Vue « Blancs de la semaine » enregistrée. »
		Quand je retire tout, et trie par « Message », en montant
		Et je choisis la vue « Blancs de la semaine »
		Alors le tableau filtre le niveau « warning », a le texte « blanc », et se trie par « Horaire », en descendant

	Scénario: Une vue sans tri garde celui du tableau
		Quand je filtre le niveau « warning », sans trier
		Et j'enregistre la vue « Alertes »
		Et je retire tout, et trie par « Message », en montant
		Et je choisis la vue « Alertes »
		Alors le tableau filtre le niveau « warning », a le texte « », et se trie par « Message », en montant

	Scénario: Les vues se proposent par nom, celles d'un autre tableau non
		Étant donné les vues « zèbre », « Alertes & blancs », « écoute » de ce tableau, et « Ailleurs » d'un autre
		Alors l'entonnoir offre « Alertes & blancs », « écoute », « zèbre », « Enregistrer cette vue… » inactif, « Renommer ou supprimer une vue… », « Retirer tous les filtres » inactif

	Plan du scénario: Un nom déjà pris demande s'il faut remplacer la vue
		Étant donné les vues « Alertes » de ce tableau, et « Ailleurs » d'un autre
		Quand je filtre le niveau « warning », sans trier
		Et je réponds <réponse> au remplacement
		Et j'enregistre la vue « Alertes »
		Alors la question était « La vue « Alertes » existe déjà. La remplacer, pour toute la station ? », et se refusait par « Garder la vue enregistrée »
		Et la vue « Alertes » <contenu>

		Exemples:
			| réponse | contenu                       |
			| oui     | filtre le niveau « warning »  |
			| non     | ne filtre rien                |

	Plan du scénario: Sans nom, rien ne s'enregistre
		Quand je filtre le niveau « warning », sans trier
		Et <abandon>
		Alors la station n'a aucune vue

		Exemples:
			| abandon                        |
			| j'enregistre la vue «   »      |
			| j'annule l'enregistrement      |

	Scénario: Le nom de la vue choisie se propose, pour l'enregistrer de nouveau
		Étant donné les vues « Alertes » de ce tableau, et « Ailleurs » d'un autre
		Quand je choisis la vue « Alertes »
		Et je filtre le niveau « warning », sans trier
		Et j'annule l'enregistrement
		Alors la fenêtre du nom proposait « Alertes », entre « Enregistrer la vue » et « Annuler l'enregistrement »

	Scénario: Une base injoignable se dit, et n'enregistre rien
		Quand je filtre le niveau « warning », sans trier
		Et la base devient injoignable pendant que j'enregistre la vue « Alertes »
		Alors la barre d'état dit « Vue « Alertes » : connexion perdue »
		Et la station n'a aucune vue

	# ─── Renommer et supprimer ─────────────────────────────────

	Scénario: Une vue se renomme
		Étant donné les vues « Alertes », « Blancs » de ce tableau, et « Ailleurs » d'un autre
		Quand la fenêtre des vues s'ouvre
		Et j'y renomme « Blancs » en « Silences »
		Alors la fenêtre des vues montre « Alertes », « Silences »
		Et la barre d'état dit « Vue « Silences » enregistrée. »

	Scénario: Deux vues d'un tableau ne prennent pas le même nom
		Étant donné les vues « Alertes », « Blancs » de ce tableau, et « Ailleurs » d'un autre
		Quand la fenêtre des vues s'ouvre
		Et j'y renomme « Blancs » en « Alertes »
		Alors la fenêtre des vues montre « Alertes », « Blancs »
		Et une information dit « Une autre vue s'appelle déjà « Alertes ». »

	Plan du scénario: Une vue se supprime, après confirmation
		Étant donné les vues « Alertes », « Blancs » de ce tableau, et « Ailleurs » d'un autre
		Quand la fenêtre des vues s'ouvre
		Et j'y supprime « Alertes », et réponds <réponse>
		Alors la question était « Supprimer la vue « Alertes », pour toute la station ? »
		Et la fenêtre des vues montre <vues>

		Exemples:
			| réponse | vues                   |
			| oui     | « Blancs »             |
			| non     | « Alertes », « Blancs » |

	Scénario: La dernière vue supprimée, il n'y a plus rien à renommer
		Étant donné les vues « Alertes » de ce tableau, et « Ailleurs » d'un autre
		Quand la fenêtre des vues s'ouvre
		Et j'y supprime « Alertes », et réponds oui
		Alors la fenêtre des vues est vide, et ses boutons sont inactifs
