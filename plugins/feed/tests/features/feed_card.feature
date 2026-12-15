# language: fr
Fonctionnalité: Feeds de streams
	En tant que programmateur de l'antenne,
	je veux enregistrer et modifier des adresses de streams réutilisables,
	afin qu'un même flux intermittent serve à plusieurs sonores.

	https://github.com/dascritch/machincast/issues/34, spec § 3.1 et § 8.13. Les feeds ont leur onglet, avec
	leur liste ; chacun a sa fiche, qui s'ouvre dans un onglet qui se ferme, comme celle d'une banque
	(bank_card.feature, qui vérifie aussi l'enregistrement, l'annulation et la fermeture, communs aux fiches). Un
	feed que suit un stream ne se supprime pas.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-19 20:00:00 »
		Et les feeds « Radio Machin » à « https://machin.exemple/live », « Radio Bidule » à « https://bidule.exemple/live »
		Et les sonores :
			| artist | title       | type   | state  | duration | location               |
			|        | Machin nuit | stream | active |          | https://flux.exemple/b |
			|        | Machin soir | stream | active |          | https://flux.exemple/a |
			|        | Machin aube | stream | active |          | https://flux.exemple/c |
		Et les streams « Machin soir », « Machin nuit » suivent le feed « Radio Machin »
		Et le stream « Machin aube » suit le feed « Radio Bidule »
		Et la grille a un événement borné

	# ─── Liste ─────────────────────────────────────────────────

	Scénario: Les feeds ont leur liste, avec le nombre de streams qui suivent chacun
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Alors la liste montre :
			| Nom          | Adresse                     | Streams |
			| Radio Bidule | https://bidule.exemple/live | 1       |
			| Radio Machin | https://machin.exemple/live | 2       |
		Et le compte de la liste est « 2 feeds »
		Quand je tape « machin » dans le filtre de la liste
		Alors le compte de la liste est « 1 feed sur 2 »

	# ─── Fiche ─────────────────────────────────────────────────

	Scénario: La fiche d'un feed s'ouvre depuis sa liste, et montre les streams qui le suivent
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Machin »
		Alors l'onglet ouvert est « Feed : Radio Machin »
		Et l'écran de détail de feed « Radio Machin » est demandé
		Et la fiche du feed montre le nom « Radio Machin » et l'adresse « https://machin.exemple/live »
		Et la fiche du feed montre les streams « Machin nuit », « Machin soir »
		Quand j'ouvre le stream « Machin soir » du feed
		Alors l'onglet ouvert est « Sonore : Machin soir »

	Scénario: Un nouveau feed se crée depuis sa liste
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et je clique sur « Nouveau feed »
		Alors l'onglet ouvert est « Nouveau feed »
		Et la fiche du feed montre le nom «  » et l'adresse «  »
		Et la fiche du feed montre les streams aucun
		Et le bouton « ❌ Supprimer… » de la fiche est inactif
		Quand je saisis le nom du feed «  Radio Truc  »
		Et je saisis l'adresse du feed «  https://truc.exemple/live  »
		Et j'enregistre la fiche
		Alors le feed « Radio Truc » est en base, à l'adresse « https://truc.exemple/live »
		Et l'onglet « Nouveau feed » est fermé
		Et l'onglet « Feed : Radio Truc » est fermé
		Quand j'ouvre l'onglet « Feeds »
		Alors la liste montre :
			| Nom          | Adresse                     | Streams |
			| Radio Bidule | https://bidule.exemple/live | 1       |
			| Radio Machin | https://machin.exemple/live | 2       |
			| Radio Truc   | https://truc.exemple/live   | 0       |

	Scénario: La mémoire tampon d'un feed se règle de 2 à 10 secondes, 2 par défaut
		https://github.com/dascritch/machincast/issues/351
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Machin »
		Alors la fiche du feed montre une mémoire tampon de « 2 s », réglable de 2 à 10 secondes
		Quand je règle la mémoire tampon du feed à 6 secondes
		Et j'enregistre la fiche
		Alors le feed « Radio Machin » a en base une mémoire tampon de 6 secondes
		Et l'onglet « Feed : Radio Machin » est fermé
		Quand j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Machin »
		Alors la fiche du feed montre une mémoire tampon de « 6 s », réglable de 2 à 10 secondes

	Scénario: Une nouvelle adresse vaut pour tous les streams qui suivent le feed
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Machin »
		Et je saisis l'adresse du feed « https://machin.exemple/nouveau »
		Et j'enregistre la fiche, puis je la rouvre
		Alors le feed « Radio Machin » est en base, à l'adresse « https://machin.exemple/nouveau »
		Et le stream « Machin soir » joue l'adresse « https://machin.exemple/nouveau »
		Et la fiche du feed montre les streams « Machin nuit », « Machin soir »

	Plan du scénario: Un feed invalide n'est pas enregistré, et dit pourquoi
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Machin »
		Et je saisis le nom du feed « <nom> »
		Et je saisis l'adresse du feed « <adresse> »
		Et j'enregistre la fiche
		Alors la fiche signale « <message> »
		Et le feed « Radio Machin » est en base, à l'adresse « https://machin.exemple/live »

		Exemples:
			| nom          | adresse                     | message                                            |
			|              | https://machin.exemple/live | Le nom est obligatoire.                            |
			| Radio Bidule | https://machin.exemple/live | Un autre feed s'appelle déjà « Radio Bidule ». |
			| Radio Machin |                             | L'adresse est obligatoire.                         |

	Plan du scénario: Toute modification rend « Enregistrer » et « Annuler » actifs
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Machin »
		Et je saisis <champ> du feed « Autre »
		Alors les boutons « Enregistrer » et « Annuler » de la fiche sont actifs

		Exemples:
			| champ      |
			| le nom     |
			| l'adresse  |

	# ─── Pré-écoute (https://github.com/dascritch/machincast/issues/803) ───

	Scénario: La fiche d'un feed pré-écoute le flux tel qu'il est saisi, même non enregistré, avec sa mémoire tampon
		Étant donné un serveur de flux local, avec le flux « direct » en ligne
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Bidule »
		Et je saisis l'adresse du flux « direct » du serveur local dans la fiche du feed
		Et je règle la mémoire tampon du feed à 6 secondes
		Et je clique sur « Pré-écoute… » dans la fiche du feed
		Alors la fenêtre de pré-écoute est ouverte, titrée « Pré-écoute : Radio Bidule »
		Et la pré-écoute montre l'adresse du flux « direct » du serveur local
		Et la mémoire tampon de la pré-écoute est « 0,0 s sur 6 s »
		Quand je lance la pré-écoute
		Alors la pré-écoute est bientôt « En lecture »
		Et la mémoire tampon de la pré-écoute se remplit bientôt, sur 6 s
		Et le feed « Radio Bidule » est en base, à l'adresse « https://bidule.exemple/live »

	Scénario: Sans adresse, la fiche d'un feed ne pré-écoute rien ; elle n'a plus de test du flux
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et je clique sur « Nouveau feed »
		Alors le bouton « Pré-écoute… » de la fiche du feed est inactif, avec l'infobulle « Saisissez l'adresse du feed pour le pré-écouter »
		Et la fiche du feed n'a pas de bouton « Tester le flux »
		Quand je saisis l'adresse du feed « https://machin.exemple/live »
		Alors le bouton « Pré-écoute… » de la fiche du feed est actif

	# ─── Authentification (https://github.com/dascritch/machincast/issues/804) ───

	Scénario: Un compte et son mot de passe s'enregistrent, le mot de passe chiffré, et le champ vide le garde ensuite
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Bidule »
		Alors l'authentification du feed est « Aucune », sans compte, ni en-tête, ni secret
		Quand je choisis l'authentification « Compte et mot de passe », compte « radio », secret « hackme »
		Et j'enregistre la fiche
		Alors le feed « Radio Bidule » s'authentifie en « basic », compte « radio », son secret chiffré en « hackme »
		Quand j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Bidule »
		Alors le secret de l'authentification du feed est vide, marqué « inchangé »
		Quand je saisis l'adresse du feed « https://bidule.exemple/autre »
		Et j'enregistre la fiche
		Alors le feed « Radio Bidule » s'authentifie en « basic », compte « radio », son secret chiffré en « hackme »

	Scénario: Un en-tête à jeton s'enregistre, Authorization par défaut
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Bidule »
		Et je choisis l'authentification « En-tête HTTP à jeton », secret « Bearer abc123 »
		Alors l'authentification du feed montre l'en-tête et le secret, libellé « Valeur », sans compte
		Quand j'enregistre la fiche
		Alors le feed « Radio Bidule » s'authentifie en « header », en-tête « Authorization », son secret chiffré en « Bearer abc123 »

	Plan du scénario: Une authentification incomplète est refusée
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Bidule »
		Et je choisis l'authentification « Compte et mot de passe », compte « <compte> », secret « <secret> »
		Et j'enregistre la fiche
		Alors la fiche signale « <message> »

		Exemples:
			| compte | secret | message                       |
			|        | hackme | Le compte est obligatoire.    |
			| radio  |        | Le secret est obligatoire.    |

	Scénario: Sans clé parameters.key, un secret ne s'enregistre pas
		Étant donné l'interface sans clé des secrets
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Bidule »
		Et je choisis l'authentification « Compte et mot de passe », compte « radio », secret « hackme »
		Et j'enregistre la fiche
		Alors la fiche signale « aucune clé pour chiffrer les secrets : la clé parameters.key manque dans machincast.toml, ./install.sh en écrit une »

	Scénario: Revenir à « Aucune » retire l'authentification
		Étant donné le feed « Radio Bidule » qui s'authentifie par le compte « radio » et le mot de passe « hackme »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Bidule »
		Et je choisis l'authentification « Aucune »
		Et j'enregistre la fiche
		Alors le feed « Radio Bidule » n'a pas d'authentification

	Scénario: Sans le service installé, l'œil révèle le secret en base sans rien demander
		Étant donné le feed « Radio Bidule » qui s'authentifie par le compte « radio » et le mot de passe « hackme »
		Et le service de diffusion n'est pas installé
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Bidule »
		Et je clique sur l'œil du secret du feed
		Alors le secret du feed montre « hackme »
		Et aucune question n'a été posée sur le secret
		Et la fiche n'est pas modifiée

	Plan du scénario: Le service installé, l'œil explique qu'il faut le mot de passe de la session, puis le demande à polkit
		Étant donné le feed « Radio Bidule » qui s'authentifie par le compte « radio » et le mot de passe « hackme »
		Et le service de diffusion est installé
		Et polkit, <polkit>, pour le secret du feed
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Bidule »
		Et je clique sur l'œil du secret du feed
		Alors la fiche a expliqué « Pour révéler le secret du feed, tapez le mot de passe de votre session, celui qui ouvre ce poste, dans la fenêtre qui s'ouvre ensuite : pas le mot de passe du flux. »
		Et le secret du feed <résultat>

		Exemples:
			| polkit               | résultat                                                                                        |
			| qui autorise l'action | montre bientôt « hackme »                                                                      |
			| qui refuse l'action   | reste masqué, et la fiche avertit « Secret non révélé : le mot de passe de la session n'a pas été donné. » |

	Plan du scénario: La pré-écoute d'un feed s'authentifie comme la fiche le règle
		Étant donné un serveur de flux local, avec le flux « prive » en ligne
		Et le flux « prive » du serveur local exige l'en-tête « <en-tête> » à « <valeur> »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Bidule »
		Et je saisis l'adresse du flux « prive » du serveur local dans la fiche du feed
		Et je choisis l'authentification « <sorte> », <réglage>
		Et je clique sur « Pré-écoute… » dans la fiche du feed
		Et je lance la pré-écoute
		Alors la pré-écoute est bientôt « En lecture »

		Exemples:
			| sorte                 | réglage                              | en-tête       | valeur                   |
			| Compte et mot de passe | compte « radio », secret « hackme » | Authorization | Basic cmFkaW86aGFja21l   |
			| En-tête HTTP à jeton   | secret « Bearer abc123 »            | Authorization | Bearer abc123            |

	Scénario: Sans l'authentification qu'il exige, le flux répond 401, que la pré-écoute dit
		Étant donné un serveur de flux local, avec le flux « prive » en ligne
		Et le flux « prive » du serveur local exige l'en-tête « Authorization » à « Bearer abc123 »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Bidule »
		Et je saisis l'adresse du flux « prive » du serveur local dans la fiche du feed
		Et je clique sur « Pré-écoute… » dans la fiche du feed
		Et je lance la pré-écoute
		Alors la pré-écoute signale bientôt « Lecture impossible : connexion à {flux prive} impossible : HTTP 401 Unauthorized »

	# ─── Adresses de secours (https://github.com/dascritch/machincast/issues/805) ───

	Scénario: Les adresses de secours s'enregistrent dans l'ordre réglé, sans les vides
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Bidule »
		Alors la fiche du feed montre les adresses de secours aucune
		Quand j'ajoute l'adresse de secours « https://relais.exemple/live »
		Et j'ajoute l'adresse de secours « https://autre.exemple/live »
		Et j'ajoute l'adresse de secours « »
		Et je fais essayer plus tôt l'adresse de secours « https://autre.exemple/live »
		Et j'enregistre la fiche
		Alors le feed « Radio Bidule » a en base les adresses de secours « https://autre.exemple/live », « https://relais.exemple/live »
		Quand j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Bidule »
		Alors la fiche du feed montre les adresses de secours « https://autre.exemple/live », « https://relais.exemple/live »

	Scénario: Une adresse de secours retirée ne l'est qu'à l'enregistrement, sans toucher à l'authentification
		Étant donné le feed « Radio Bidule » a pour adresses de secours « https://relais.exemple/live », « https://autre.exemple/live »
		Et le feed « Radio Bidule » qui s'authentifie par le compte « radio » et le mot de passe « hackme »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Bidule »
		Et je fais essayer plus tard l'adresse de secours « https://relais.exemple/live »
		Et je retire l'adresse de secours « https://relais.exemple/live »
		Alors le feed « Radio Bidule » a en base les adresses de secours « https://relais.exemple/live », « https://autre.exemple/live »
		Quand j'enregistre la fiche
		Alors le feed « Radio Bidule » a en base les adresses de secours « https://autre.exemple/live »
		Et le feed « Radio Bidule » s'authentifie en « basic », compte « radio », son secret chiffré en « hackme »

	Scénario: Une adresse d'entrée audio est refusée en adresse de secours
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Bidule »
		Et j'ajoute l'adresse de secours « input:alsa_input.usb-studio »
		Et j'enregistre la fiche
		Alors la fiche signale « Une adresse commençant par « input: » est réservée aux entrées audio des paramètres du service. »

	Scénario: La pré-écoute d'un feed passe à son adresse de secours quand son adresse ne donne aucun son
		Étant donné un serveur de flux local, avec le flux « relais » en ligne
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Bidule »
		Et je saisis l'adresse du flux « panne » du serveur local dans la fiche du feed
		Et j'ajoute l'adresse de secours du flux « relais » du serveur local
		Et je clique sur « Pré-écoute… » dans la fiche du feed
		Et je lance la pré-écoute
		Alors la pré-écoute est bientôt « En lecture »
		Et la pré-écoute signale bientôt « Adresse de secours jouée : {flux relais} ({flux panne} : HTTP 503 flux hors ligne) »

	# ─── Suppression ───────────────────────────────────────────

	Scénario: Un feed qu'aucun stream ne suit se supprime, après confirmation
		Étant donné le stream « Machin aube » suit le feed « Radio Machin »
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Bidule »
		Et je supprime l'élément de la fiche, en répondant « ❌ Supprimer »
		Alors la question de suppression, intitulée « Supprimer le feed », a dit :
			| texte                                                  |
			| Supprimer de la base le feed « Radio Bidule » ? |
			| Aucun stream ne le suit.                               |
		Et le feed « Radio Bidule » n'est plus en base
		Et la fenêtre a les onglets « Antenne », « Feeds », « Calendrier », « Événements », « Séquences », « Banques », « Incidents »

	Scénario: Un stream qui suit un feed se supprime, lui
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre la fiche du sonore « Machin soir »
		Et je supprime l'élément de la fiche, en répondant « ❌ Supprimer »
		Alors le sonore « Machin soir » est marqué « supprimé » en base
		Et le feed « Radio Machin » est toujours en base

	Scénario: Un feed que suit un stream ne se supprime pas, et la fiche dit pourquoi
		Quand la fenêtre de l'interface s'ouvre
		Et j'ouvre l'onglet « Feeds »
		Et j'ouvre la ligne « Radio Machin »
		Et je supprime l'élément de la fiche, en répondant « ❌ Supprimer »
		Alors aucune question n'a été posée
		Et la fiche signale « Les streams « Machin nuit », « Machin soir » suivent ce feed : choisir pour eux une autre adresse avant de le supprimer. »
		Et l'erreur est en haut de la fiche, sur un liseré rouge de 4 pixels
		Et le feed « Radio Machin » est toujours en base
		Et l'onglet ouvert est « Feed : Radio Machin »
