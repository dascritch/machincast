# language: fr
Fonctionnalité: Recherche globale
	En tant que programmateur de l'antenne,
	je veux qu'un champ de recherche unique propose des résultats au fil de la frappe,
	afin de trouver n'importe quel élément sans savoir de quel type il est.

	https://github.com/dascritch/machincast/issues/27, https://github.com/dascritch/machincast/issues/105, spec § 8.2.
	L'onglet « Recherche », qui se ferme, s'ouvre par « Affichage → Rechercher… » ou Ctrl+F. Dès deux caractères, sans
	tenir compte des majuscules ni des accents, le texte est cherché dans le nom interne et le nom public des
	événements, des séquences et des banques, et dans l'artiste et le titre des sonores. La table des résultats suit la
	frappe, jusqu'à une limite, dans l'ordre : événements, séquences, banques, sonores, chacun par nom. Le champ ne
	propose pas de suggestions. Ouvrir une ligne de la table ouvre la fiche de l'élément.

	https://github.com/dascritch/machincast/issues/502. Plusieurs recherches s'ouvrent à la fois : Ctrl+F ouvre toujours
	un nouvel onglet, sauf sur une recherche encore vide, où le curseur va seulement. Chaque onglet est titré de son
	texte, « Recherche : jingle ». Une recherche fermée se rouvre avec son texte et ses résultats, par Ctrl+Maj+T ou le
	menu des onglets fermés, comme les recherches ouvertes au lancement suivant.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-21 09:00:00 »
		Et les sonores :
			| artist      | title         | type | state    | duration | location                 |
			| Les Gaufres | Café à minuit | file | active   | 214      | /srv/musique/minuit.flac |
			| Café Noir   | Nuit blanche  | file | disabled | 180      | /srv/musique/nuit.flac   |
			|             | Jingle        | file | active   | 5        | /srv/cafe/jingle.flac    |
		Et la banque « Cafés chantants », aléatoire, sans nom public, avec « Café à minuit »
		Et la banque « Habillage », séquentielle, de nom public « Le café des ondes », avec « Jingle »
		Et la séquence « Café-croissant », sans nom public, avec le sonore « Jingle »
		Et les événements :
			| name          | public_name   | priority               | starts_at           | ends_at             | days |
			| Fil de jour   |               | background_programming |                     |                     |      |
			| Café du matin |               | show                   | 2026-10-21 07:00:00 | 2026-10-21 09:00:00 |      |
			| Matinale      | Le petit CAFÉ | show                   | 2026-10-21 10:00:00 | 2026-10-21 11:00:00 |      |

	# ─── Ouverture ─────────────────────────────────────────────

	Scénario: L'onglet « Recherche » s'ouvre par le menu Affichage, et se ferme
		Quand la fenêtre de l'interface s'ouvre
		Et je choisis « Rechercher… » dans le menu « Affichage »
		Alors l'onglet ouvert est « Recherche »
		Et le champ de recherche a le focus
		Et seul l'onglet « Recherche » a un bouton de fermeture
		Quand je ferme l'onglet « Recherche »
		Alors la fenêtre a les onglets « Antenne », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »

	Scénario: Ctrl+F ouvre une nouvelle recherche, titrée de son texte ; sur une recherche vide, il y reste
		Quand la fenêtre de l'interface s'ouvre
		Et j'appuie sur « Ctrl+F »
		Alors l'onglet ouvert est « Recherche »
		Quand j'appuie sur « Ctrl+F »
		Alors la fenêtre a les onglets « Antenne », « Recherche », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »
		Quand je tape « jingle » dans le champ de recherche
		Alors l'onglet ouvert est « Recherche : jingle »
		Quand j'appuie sur « Ctrl+F »
		Alors l'onglet ouvert est « Recherche »
		Et le champ de recherche a le focus
		Et la fenêtre a les onglets « Antenne », « Recherche : jingle », « Recherche », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »

	Scénario: Plusieurs recherches à la fois, chacune avec son texte et ses résultats
		Quand la fenêtre de l'interface s'ouvre
		Et j'appuie sur « Ctrl+F »
		Et je tape « jingle » dans le champ de recherche
		Et j'appuie sur « Ctrl+F »
		Et je tape « croissant » dans le champ de recherche
		Alors les résultats nommés sont « Café-croissant »
		Quand j'ouvre l'onglet « Recherche : jingle »
		Alors le champ de recherche contient « jingle »
		Et les résultats nommés sont « Jingle »

	Scénario: Une recherche fermée se rouvre avec son texte et ses résultats
		Quand la fenêtre de l'interface s'ouvre
		Et j'appuie sur « Ctrl+F »
		Et je tape « croissant » dans le champ de recherche
		Et je ferme l'onglet « Recherche : croissant »
		Et j'appuie sur « Ctrl+Shift+T »
		Alors l'onglet ouvert est « Recherche : croissant »
		Et le champ de recherche contient « croissant »
		Et les résultats nommés sont « Café-croissant »

	Scénario: Une recherche qui se rouvre n'interroge la base qu'une fois
		https://github.com/dascritch/machincast/issues/780 : son texte reposé la lançait, puis l'arrivée de l'onglet au
		premier plan la relançait.
		Quand la fenêtre de l'interface s'ouvre
		Et j'appuie sur « Ctrl+F »
		Et je tape « croissant » dans le champ de recherche
		Et je ferme l'onglet « Recherche : croissant »
		Et je compte les recherches dans la base
		Et j'appuie sur « Ctrl+Shift+T »
		Alors les résultats nommés sont « Café-croissant »
		Et la base a été interrogée par 1 recherche

	Scénario: Les recherches ouvertes se rouvrent au lancement suivant, avec leur texte
		Quand la fenêtre de l'interface s'ouvre
		Et j'appuie sur « Ctrl+F »
		Et je tape « jingle » dans le champ de recherche
		Et j'appuie sur « Ctrl+F »
		Et je tape « croissant » dans le champ de recherche
		Et je ferme la fenêtre de l'interface
		Et la fenêtre de l'interface s'ouvre
		Alors la fenêtre a les onglets « Antenne », « Recherche : jingle », « Recherche : croissant », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »
		Et l'onglet ouvert est « Recherche : croissant »
		Et les résultats nommés sont « Café-croissant »

	Scénario: Une recherche retenue par une version d'avant se rouvre vide
		Étant donné les onglets retenus « on_air », « search », « calendar », « list:event », « list:sequence », « list:bank », « incidents »
		Quand la fenêtre de l'interface s'ouvre
		Alors la fenêtre a les onglets « Antenne », « Recherche », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »

	# ─── Résultats ─────────────────────────────────────────────

	Scénario: La table suit la frappe, dans l'ordre des types, sans tenir compte des accents, sans suggestions
		Quand la fenêtre de l'interface s'ouvre
		Et j'appuie sur « Ctrl+F »
		Et je tape « cafe » dans le champ de recherche
		Alors le champ de recherche ne propose pas de suggestions
		Et les résultats sont :
			| Type      | Nom interne                 | Nom public        | Statut    |
			| Événement | Café du matin               |                   |           |
			| Événement | Matinale                    | Le petit CAFÉ     |           |
			| Séquence  | Café-croissant              |                   |           |
			| Banque    | Cafés chantants             |                   |           |
			| Banque    | Habillage                   | Le café des ondes |           |
			| Sonore    | Café Noir – Nuit blanche    |                   | désactivé |
			| Sonore    | Les Gaufres – Café à minuit |                   | actif     |
		Et le compte des résultats est « 7 résultats »

	Scénario: Le texte tapé peut avoir des majuscules et des accents
		Quand la fenêtre de l'interface s'ouvre
		Et j'appuie sur « Ctrl+F »
		Et je tape « CAFÉ-croissant » dans le champ de recherche
		Alors les résultats nommés sont « Café-croissant »
		Et le compte des résultats est « 1 résultat »

	Scénario: L'emplacement d'un sonore n'est pas cherché, seulement son artiste et son titre
		Quand la fenêtre de l'interface s'ouvre
		Et j'appuie sur « Ctrl+F »
		Et je tape « srv » dans le champ de recherche
		Alors les résultats nommés sont aucun
		Et le compte des résultats est « aucun résultat »

	Scénario: En dessous de deux caractères, rien n'est cherché
		Quand la fenêtre de l'interface s'ouvre
		Et j'appuie sur « Ctrl+F »
		Et je tape « c » dans le champ de recherche
		Alors les résultats nommés sont aucun
		Et le compte des résultats est « Tapez au moins 2 caractères. »

	Scénario: Les caractères spéciaux de SQL sont cherchés tels quels
		Étant donné les sonores :
			| artist | title         | type | state  | duration | location              |
			|        | 100% Gaufres  | file | active | 60       | /srv/pubs/cent.flac   |
			|        | 1000 Gaufres  | file | active | 60       | /srv/pubs/mille.flac  |
			|        | Gaufre_royale | file | active | 60       | /srv/pubs/royale.flac |
			|        | Gaufre royale | file | active | 60       | /srv/pubs/autre.flac  |
		Quand la fenêtre de l'interface s'ouvre
		Et j'appuie sur « Ctrl+F »
		Et je tape « 0% » dans le champ de recherche
		Alors les résultats nommés sont « 100% Gaufres »
		Quand je tape « e_r » dans le champ de recherche
		Alors les résultats nommés sont « Gaufre_royale »

	Scénario: La table lit d'abord ses cinq cents premiers résultats, et la suite en descendant
		https://github.com/dascritch/machincast/issues/857 : une recherche de milliers de résultats n'en charge pas
		plus que la table n'en montre ; le compte dit combien sont lus.

		Étant donné 1250 sonores titrés « Spot 01 » à « Spot 1250 »
		Quand la fenêtre de l'interface s'ouvre
		Et j'appuie sur « Ctrl+F »
		Et je tape « spot » dans le champ de recherche
		Alors la table des résultats a 500 lignes
		Et le compte des résultats est « 500 premiers résultats sur 1250 »
		Quand je descends au bas de la table des résultats
		Alors la table des résultats a 1000 lignes
		Et le compte des résultats est « 1000 premiers résultats sur 1250 »
		Quand je descends au bas de la table des résultats
		Alors la table des résultats a 1250 lignes, sans doublon
		Et le compte des résultats est « 1250 résultats »

	Scénario: Une nouvelle frappe relit la première page
		Étant donné 1250 sonores titrés « Spot 01 » à « Spot 1250 »
		Quand la fenêtre de l'interface s'ouvre
		Et j'appuie sur « Ctrl+F »
		Et je tape « spot » dans le champ de recherche
		Et je descends au bas de la table des résultats
		Et je tape « spot  » dans le champ de recherche
		Alors la table des résultats a 500 lignes
		Et le compte des résultats est « 500 premiers résultats sur 1250 »

	# ─── Fiches ────────────────────────────────────────────────

	Plan du scénario: Ouvrir une ligne de la table ouvre la fiche de l'élément, et garde le texte cherché
		Quand la fenêtre de l'interface s'ouvre
		Et j'appuie sur « Ctrl+F »
		Et je tape « cafe » dans le champ de recherche
		Et j'ouvre le résultat « <ligne> »
		Alors l'onglet ouvert est « <onglet> »
		Et l'écran de détail de <genre> « <nom> » est demandé
		Quand j'ouvre l'onglet « Recherche : cafe »
		Alors le champ de recherche contient « cafe »

		Exemples:
			| ligne                       | onglet                    | genre     | nom            |
			| Matinale                    | Événement : Matinale      | événement | Matinale       |
			| Café-croissant              | Séquence : Café-croissant | séquence  | Café-croissant |
			| Habillage                   | Banque : Habillage        | banque    | Habillage      |
			| Les Gaufres – Café à minuit | Sonore : Café à minuit    | sonore    | Café à minuit  |

	# ─── Mise à jour ───────────────────────────────────────────

	Scénario: Rafraîchir les onglets relance la recherche
		Quand la fenêtre de l'interface s'ouvre
		Et j'appuie sur « Ctrl+F »
		Et je tape « cafe » dans le champ de recherche
		Et la banque « Café crème » est ajoutée en base
		Alors le compte des résultats est « 7 résultats »
		Quand j'appuie sur « F5 »
		Alors le compte des résultats est « 8 résultats »
