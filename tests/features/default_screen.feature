# language: fr
Fonctionnalité: Écran par défaut de l'interface
	En tant que technicien d'antenne,
	je veux que l'onglet Antenne montre en un coup d'œil ce qui passe et ce qui va passer,
	afin que je surveille l'antenne sans effort.

	https://github.com/dascritch/machincast/issues/23, spec § 8.1. L'écran s'affiche hors de l'écran du poste (Qt
	offscreen). La socket d'état est celle du binaire lecture (machincast.player.state, spec § 5.4), ouverte dans un
	répertoire temporaire : le scénario y publie les états, comme le ferait la diffusion. L'airplay se lit dans la base
	de test, avec le rôle de l'interface.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-16 20:00:30 »

	# ─── Heure et état du binaire lecture ─────────────────────

	Scénario: L'écran affiche l'heure actuelle, sans la date, et la suit
		Seule l'heure compte sur cet écran (demandé avec https://github.com/dascritch/machincast/issues/191) : la date du
		jour n'est plus qu'en infobulle.

		Quand l'écran par défaut s'ouvre
		Alors l'écran affiche l'heure « 20:00:30 »
		Et l'heure a pour infobulle « vendredi 16 octobre 2026 »
		Quand l'horloge de l'interface avance de 5 secondes
		Alors l'écran affiche bientôt l'heure « 20:00:35 »

	Scénario: Sans socket d'état, le binaire lecture est à l'arrêt
		Quand l'écran par défaut s'ouvre
		Alors l'état du binaire lecture est « À l'arrêt »
		Et le sonore en cours est « — »
		Et le prochain sonore est « — »

	Plan du scénario: Le sonore en cours et le prochain sonore se partagent la largeur, de part et d'autre de la colonne de l'antenne
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « <titre> » de « Les Gaufres » dans « <evenement> », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est « <prochain> » dans « <evenement> », estimé de 20:03:30 à 20:03:38, de 8 secondes, sain : oui
		Quand l'écran par défaut s'ouvre, large de <largeur> pixels
		Et le sonore en cours est bientôt « Les Gaufres – <titre> »
		Alors le sonore en cours et le prochain sonore ont la même largeur, de part et d'autre de la colonne de l'antenne

		Exemples:
			| largeur | titre         | prochain | evenement   |
			| 1100    | Café à minuit | Jingle   | Fil de jour |
			| 1600    | Café à minuit | Jingle   | Fil de jour |
			| 900     | Un titre très long, bien plus long que la moitié de la largeur de l'écran, qui doit passer à la ligne | Jingle | Fil de jour |
			| 900     | Café à minuit | Un titre très long, bien plus long que la moitié de la largeur de l'écran, qui doit passer à la ligne | Fil de jour |
			| 900     | Café à minuit | Jingle | Une émission au nom très long, bien plus long que la moitié de la largeur de l'écran, sur plusieurs lignes |

	Scénario: En diffusion, l'écran montre le sonore en cours et sa progression
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Quand l'écran par défaut s'ouvre
		Alors l'état du binaire lecture est bientôt « En diffusion »
		Et le sonore en cours est « Les Gaufres – Café à minuit »
		Et le sonore en cours a pour événement « Fil de jour » et pour horaire « 20:00:00 → 20:03:34 (3:34) »
		Et le sonore en cours n'a pas de ligne « Emplacement »
		Et l'avancement du sonore en cours est à « reste 3:05 », à 14 %
		Et le sonore en cours n'a pas d'intitulé « Progression »

	Scénario: Un sonore qui dépasse sa durée annoncée n'a plus de temps qui reste
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 220 secondes
		Quand l'écran par défaut s'ouvre
		Alors l'avancement du sonore en cours est bientôt à « reste 0:00 », à 100 %

	Scénario: La progression suit les états publiés
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Quand l'écran par défaut s'ouvre
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 107,25 secondes
		Alors l'avancement du sonore en cours est bientôt à « reste 1:48 »

	Scénario: Un sonore de durée nulle est au bout de son avancement
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Bip » de « Radio » dans « Fil de jour », commencé à 20:00:00, de 0 secondes, joué depuis 0 secondes
		Quand l'écran par défaut s'ouvre
		Alors l'avancement du sonore en cours est bientôt à « reste 0:00 », à 100 %

	Scénario: Un sonore qu'un événement coupera montre la coupure, et le temps qui lui reste jusqu'à elle
		https://github.com/dascritch/machincast/issues/169 : le binaire lecture annonce la coupure et le sonore que jouera l'événement.

		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le sonore en cours sera coupé à 20:02:00 par l'événement « Journal »
		Et le prochain sonore est « Flash info » dans « Journal », estimé de 20:02:00 à 20:02:30, de 30 secondes, sain : oui
		Quand l'écran par défaut s'ouvre
		Alors le prochain sonore est bientôt « Flash info »
		Et le sonore en cours a pour événement « Fil de jour » et pour horaire « 20:00:00 → 20:02:00 (coupé par « Journal », sur 3:34) »
		Et l'avancement du sonore en cours est à « reste 1:30 avant « Journal » », à 25 %
		Et le prochain sonore a pour événement « Journal » et pour horaire « 20:02:00 → 20:02:30 (0:30) »

	Scénario: Un stream qu'un événement coupera a une fin, et un temps qui reste
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse le stream « Direct studio » dans « Direct », commencé à 20:00:00, joué depuis 30 secondes
		Et le sonore en cours sera coupé à 20:05:00 par l'événement « Flash »
		Quand l'écran par défaut s'ouvre
		Alors le sonore en cours est bientôt « Direct studio »
		Et le sonore en cours a pour événement « Direct » et pour horaire « 20:00:00 → 20:05:00 (coupé par « Flash », durée inconnue) »
		Et l'avancement du sonore en cours est à « reste 4:30 avant « Flash » », à 10 %

	# ─── Frises (https://github.com/dascritch/machincast/issues/230) ───

	Scénario: Un fichier en cours a une frise, et le temps qui reste au milieu, sans cartouche à part
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est « Jingle » dans « Fil de jour », estimé de 20:03:30 à 20:03:38, de 8 secondes, sain : oui
		Quand l'écran par défaut s'ouvre
		Alors le sonore en cours a une frise, sans cartouche à part
		Et le prochain sonore a une frise, sans tête de lecture
		Et l'avancement du sonore en cours est bientôt à « reste 3:05 », à 14 %

	Scénario: Les deux frises sont en tête de leur sonore, au-dessus du titre, au même niveau
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est « Jingle » dans « Fil de jour », estimé de 20:03:30 à 20:03:38, de 8 secondes, sain : oui
		Quand l'écran par défaut s'ouvre, large de 1100 pixels
		Et le sonore en cours est bientôt « Les Gaufres – Café à minuit »
		Alors les frises du sonore en cours et du prochain sonore sont au-dessus de leur titre, à la même hauteur
		Et le temps qui reste au sonore en cours est écrit au milieu de sa frise, sans autre ligne sous elle

	Scénario: Le VU-mètre de l'antenne prend toute la hauteur que lui laissent les frises
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est « Jingle » dans « Fil de jour », estimé de 20:03:30 à 20:03:38, de 8 secondes, sain : oui
		Quand l'écran par défaut s'ouvre, large de 1100 pixels
		Et le sonore en cours est bientôt « Les Gaufres – Café à minuit »
		Et la colonne de l'antenne est plus haute qu'il ne lui faut
		Alors le VU-mètre de l'antenne occupe sa colonne : ses voyants gardent leur hauteur, il prend le reste

	Scénario: Un stream a son temps qui reste dans un cartouche, et n'a pas de frise
		https://github.com/dascritch/machincast/issues/793 : plus de barre de progression ; le cartouche a l'aspect de
		celui de la frise d'un fichier, ses chiffres dans la police des décomptes.
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse le stream « Direct studio » dans « Direct », commencé à 20:00:00, joué depuis 30 secondes
		Et le prochain sonore est le stream « Relais » dans « Direct », de début inconnu
		Quand l'écran par défaut s'ouvre
		Alors le sonore en cours est bientôt « Direct studio »
		Et le sonore en cours a un cartouche, sans frise
		Et le prochain sonore n'a pas de frise

	Scénario: Le temps qui reste à un stream s'écrit, comme celui d'un fichier, dans la police des décomptes
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse le stream « Direct studio » dans « Direct », commencé à 20:00:00, joué depuis 30 secondes, jusqu'à la fin de son événement à 21:00:00
		Quand l'écran par défaut s'ouvre
		Alors l'avancement du sonore en cours est bientôt à « reste 59:30 »
		Et les chiffres du cartouche du sonore en cours sont dans la police « DSEG7 Classic », en italique et en gras

	# ─── Décomptes au dixième de seconde (https://github.com/dascritch/machincast/issues/801) ───

	Scénario: L'horloge et les décomptes se rafraîchissent tous les dixièmes de seconde, sur un minuteur précis
		Quand l'écran par défaut s'ouvre
		Alors l'horloge et les décomptes de l'onglet Antenne se rafraîchissent toutes les 100 millisecondes, sur un minuteur précis

	Scénario: Le temps qui reste au sonore en cours se compte à l'horloge, entre deux états de Machin player
		Machin player publie son état à peu près chaque seconde, souvent un peu plus : le temps qui reste se compte à
		l'horloge de l'interface, de la fin estimée du sonore, pour ne sauter aucune seconde.
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Quand l'écran par défaut s'ouvre
		Alors l'avancement du sonore en cours est bientôt à « reste 3:05 »
		Quand l'horloge de l'interface avance de 0,6 seconde
		Alors l'avancement du sonore en cours est bientôt à « reste 3:04 »
		Et l'heure de l'onglet Antenne est bientôt « 20:00:30 »
		Quand l'horloge de l'interface avance de 1,0 seconde
		Alors l'avancement du sonore en cours est bientôt à « reste 3:03 »
		Et l'heure de l'onglet Antenne est bientôt « 20:00:31 »

	# ─── Témoins et décompte (https://github.com/dascritch/machincast/issues/793) ───

	Scénario: Les zones de l'onglet Antenne disent ce qui est en lecture : 🟥 en lecture, ⛶ sinon
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est « Jingle » dans « Fil de jour », estimé de 20:03:30 à 20:03:38, de 8 secondes, sain : oui
		Quand l'écran par défaut s'ouvre
		Alors les zones de l'onglet Antenne s'intitulent bientôt « 🟥 Sonore en cours », « ⛶ Antenne » et « ⛶ Prochain sonore »
		Quand le binaire lecture s'arrête
		Alors les zones de l'onglet Antenne s'intitulent bientôt « ⛶ Sonore en cours », « ⛶ Antenne » et « ⛶ Prochain sonore »

	Scénario: Le prochain sonore, déjà commencé en fondu sous le sonore en cours, est en lecture
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est « Jingle » dans « Fil de jour », estimé de 20:00:28 à 20:00:36, de 8 secondes, sain : oui
		Quand l'écran par défaut s'ouvre
		Alors les zones de l'onglet Antenne s'intitulent bientôt « 🟥 Sonore en cours », « ⛶ Antenne » et « 🟥 Prochain sonore »

	Plan du scénario: La colonne « Antenne » porte le témoin du titre de la fenêtre
		https://github.com/dascritch/machincast/issues/322 : ⛶ sans diffusion, 🟩 en diffusion sans le service installé,
		🟥 en diffusion avec lui.
		Quand l'écran par défaut s'ouvre
		Et la fenêtre donne à l'onglet Antenne le témoin « <témoin> »
		Alors la colonne de l'antenne s'intitule « <témoin> Antenne »

		Exemples:
			| témoin |
			| ⛶      |
			| 🟩      |
			| 🟥      |

	Plan du scénario: Le décompte du prochain sonore se montre les dernières secondes avant son début, ou toujours
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est « Jingle » dans « Fil de jour », estimé de <début> à 20:03:38, de 8 secondes, sain : oui
		Et le décompte du prochain sonore réglé à <réglage>
		Quand l'écran par défaut s'ouvre
		Et le sonore en cours est bientôt « Les Gaufres – Café à minuit »
		Alors le décompte du prochain sonore est « <décompte> », au milieu de sa frise

		Exemples:
			| début    | réglage     | décompte         |
			| 20:00:38 | 10 secondes | début dans 0:08  |
			| 20:00:41 | 10 secondes |                  |
			| 20:03:30 | toujours    | début dans 3:00  |
			| 20:00:38 | 0 seconde   |                  |

	Scénario: Le décompte avance avec l'horloge, et s'efface au début du prochain sonore
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est « Jingle » dans « Fil de jour », estimé de 20:00:38 à 20:00:46, de 8 secondes, sain : oui
		Quand l'écran par défaut s'ouvre
		Alors le décompte du prochain sonore est bientôt « début dans 0:08 », au milieu de sa frise
		Quand l'horloge de l'interface avance de 5 secondes
		Alors le décompte du prochain sonore est bientôt « début dans 0:03 », au milieu de sa frise
		Quand l'horloge de l'interface avance de 5 secondes
		Alors le décompte du prochain sonore est bientôt « », au milieu de sa frise

	Scénario: Un stream à venir a son décompte dans un cartouche, ses chiffres dans la police des décomptes
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est le stream « Relais » dans « Direct », estimé à 20:00:36
		Quand l'écran par défaut s'ouvre
		Alors le décompte du prochain sonore est bientôt « début dans 0:06 », dans un cartouche à part
		Et les chiffres du cartouche du prochain sonore sont dans la police « DSEG7 Classic », en italique et en gras

	Scénario: La frise du sonore en cours montre ce que la diffusion en fait, règles de sa banque comprises
		Étant donné le sonore « Respiration » en base, pour une copie du fichier de test « silences.flac », de 2 secondes, aux silences de 0,5 s au début et 0,5 s à la fin, sans détection de silence, aux crossfades de 0,2 s au début et 0,3 s à la fin
		Et la banque « Nuit » en base, qui retire les silences et impose un crossfade de fin de 0,4 s, avec « Respiration »
		Et la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Respiration », de la banque « Nuit », commencé à 20:00:00, joué depuis 0,4 seconde
		Quand l'écran par défaut s'ouvre
		Alors la frise du sonore en cours montre bientôt les zones :
			| zone            | de   | à    | hachures | infobulle                                                                                               |
			| silence de début  | 0,00 | 0,50 | pleines  | Silence de début : 0,50 s, retiré à l'antenne                                                             |
			| fondu d'entrée  | 0,30 | 0,50 | aucune   | Crossfade de début : 0,20 s, se termine au début détecté, montée si le sonore précédent a un crossfade de fin |
			| fondu de sortie | 1,50 | 1,90 | aucune   | Crossfade de fin : 0,40 s (imposé par la banque), commence à la fin détectée                            |
			| silence de fin    | 1,50 | 2,00 | pleines  | Silence de fin : 0,50 s, retiré à l'antenne                                                               |
		Et la tête de lecture de la frise du sonore en cours est à 0,7 seconde, la position jouée comptée depuis le début de la lecture
		Et la forme d'onde de la frise du sonore en cours est bientôt complète

	Scénario: Pendant un crossfade, le sortant reste à gauche et l'entrant à droite, avec sa tête de lecture
		https://github.com/dascritch/machincast/issues/955 : le sonore entrant disparaissait de la droite avant son
		démarrage, puis passait à gauche en retirant le sortant encore audible.
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture fait sortir « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 212 secondes
		Et le binaire lecture diffuse « Jingle » de « Les Gaufres » dans « Fil de jour », commencé à 20:03:32, de 8 secondes, joué depuis 2 secondes
		Et le prochain sonore est « Final » dans « Fil de jour », estimé de 20:03:40 à 20:03:48, de 8 secondes, sain : oui
		Quand l'écran par défaut s'ouvre
		Alors le sonore en cours est bientôt « Les Gaufres – Café à minuit »
		Et le prochain sonore est bientôt « Les Gaufres – Jingle »
		Et la frise du prochain sonore a sa tête de lecture à 2 secondes
		Et la tête de lecture de la frise du prochain sonore est mise en évidence, pas celle du sonore en cours

	Scénario: La frise du prochain sonore, sans banque, montre ses propres réglages
		Étant donné le sonore « Respiration » en base, pour une copie du fichier de test « silences.flac », de 2 secondes, aux silences de 0,5 s au début et 0,5 s à la fin, sans détection de silence, aux crossfades de 0,2 s au début et 0,3 s à la fin
		Et la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est « Respiration » en base, sans banque
		Quand l'écran par défaut s'ouvre
		Alors la frise du prochain sonore montre bientôt les zones « silence de début », « fondu d'entrée », « fondu de sortie », « silence de fin », ses silences joués à l'antenne

	Scénario: Les frises montrent, sans les rendre éditables, les bornes jouées et les fondus, et le gain appliqué suit l'heure estimée
		Étant donné le sonore « Respiration » en base, pour une copie du fichier de test « silences.flac », de 2 secondes, aux silences de 0,5 s au début et 0,5 s à la fin, sans détection de silence, aux crossfades de 0,2 s au début et 0,3 s à la fin
		Et le sonore « Respiration » a un gain appliqué de 2,3 dB
		Et la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Respiration », sans banque, commencé à 20:00:00, joué depuis 0,4 seconde
		Et le prochain sonore est « Respiration » en base, sans banque
		Quand l'écran par défaut s'ouvre
		Alors la frise du sonore en cours montre bientôt les curseurs début 0,50, fin 1,50, fade-in 0,20 et fade-out 1,70
		Et la frise du prochain sonore montre bientôt les curseurs début 0,50, fin 1,50, fade-in 0,20 et fade-out 1,70
		Et les frises du sonore en cours et du prochain sonore ne sont pas éditables
		Et un curseur glissé sur la frise du sonore en cours ne bouge pas
		Et le gain du sonore en cours est « Gain +2,3 dB », aligné à droite sous les boutons, hors de l'horaire
		Et le gain du prochain sonore est « Gain +2,3 dB », aligné à droite sous les boutons, hors de l'horaire

	Scénario: Un sonore sans gain appliqué n'en montre pas à droite de son heure estimée
		Étant donné le sonore « Respiration » en base, pour une copie du fichier de test « silences.flac », de 2 secondes, aux silences de 0,5 s au début et 0,5 s à la fin, sans détection de silence, aux crossfades de 0,2 s au début et 0,3 s à la fin
		Et la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Respiration », sans banque, commencé à 20:00:00, joué depuis 0,4 seconde
		Quand l'écran par défaut s'ouvre
		Alors le sonore en cours ne montre pas de gain

	Scénario: La frise du prochain sonore compte les pics après le gain appliqué, et suit les positions propres des fondus
		Étant donné le sonore « Respiration » en base, pour une copie du fichier de test « silences.flac », de 2 secondes, aux silences de 0,5 s au début et 0,5 s à la fin, sans détection de silence, aux crossfades de 0,2 s au début et 0,3 s à la fin
		Et le sonore « Respiration » a des crêtes de fin à -12 dB, un gain appliqué de 5 dB et des positions de fondus « starts » et « ends »
		Et la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est « Respiration » en base, sans banque
		Quand l'écran par défaut s'ouvre
		Alors la frise du prochain sonore montre bientôt les curseurs début 0,50, fin 1,50, fade-in 0,20 et fade-out 1,80

	Scénario: La forme d'onde du prochain sonore sert encore quand il passe à l'antenne, sans être recalculée
		Étant donné le sonore « Respiration » en base, pour une copie du fichier de test « silences.flac », de 2 secondes, aux silences de 0,5 s au début et 0,5 s à la fin, sans détection de silence, aux crossfades de 0,2 s au début et 0,3 s à la fin
		Et la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est « Respiration » en base, sans banque
		Quand l'écran par défaut s'ouvre
		Et la forme d'onde de la frise du prochain sonore est bientôt complète
		Et le binaire lecture diffuse « Respiration », sans banque, commencé à 20:03:34, joué depuis 0,2 seconde
		Alors la frise du sonore en cours dessine bientôt la forme d'onde qu'avait le prochain sonore

	Scénario: Les formes d'onde se calculent l'une après l'autre, celle du sonore en cours d'abord
		https://github.com/dascritch/machincast/issues/943 : décoder les deux fichiers à l'ouverture, en même temps,
		gelait l'interface.
		Étant donné le sonore « Respiration » en base, pour une copie du fichier de test « silences.flac », de 2 secondes, aux silences de 0,5 s au début et 0,5 s à la fin, sans détection de silence, aux crossfades de 0,2 s au début et 0,3 s à la fin
		Et le sonore « Marée » en base, pour une copie du fichier de test « sain.flac », de 2 secondes, aux silences de 0,5 s au début et 0,5 s à la fin, sans détection de silence, aux crossfades de 0,2 s au début et 0,3 s à la fin
		Et la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Respiration », sans banque, commencé à 20:00:00, joué depuis 0,4 seconde
		Et le prochain sonore est « Marée » en base, sans banque
		Quand l'écran par défaut s'ouvre
		Alors la forme d'onde du prochain sonore ne commence qu'une fois celle du sonore en cours finie
	Scénario: La forme d'onde d'une frise de l'Antenne, décodée jusqu'au bout, est gardée dans le cache disque
		https://github.com/dascritch/machincast/issues/945
		Étant donné le sonore « Respiration » en base, pour une copie du fichier de test « silences.flac », de 2 secondes, aux silences de 0,5 s au début et 0,5 s à la fin, sans détection de silence, aux crossfades de 0,2 s au début et 0,3 s à la fin
		Et la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Respiration », sans banque, commencé à 20:00:00, joué depuis 0,4 seconde
		Quand l'écran par défaut s'ouvre
		Et la forme d'onde de la frise du sonore en cours est bientôt complète
		Alors le cache disque des formes d'onde contient une entrée

	Scénario: Le plan d'un sonore se lit une fois en base, pas à chaque état publié
		Étant donné le sonore « Respiration » en base, pour une copie du fichier de test « silences.flac », de 2 secondes, aux silences de 0,5 s au début et 0,5 s à la fin, sans détection de silence, aux crossfades de 0,2 s au début et 0,3 s à la fin
		Et la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Respiration », sans banque, commencé à 20:00:00, joué depuis 0,2 seconde
		Quand l'écran par défaut s'ouvre
		Et le binaire lecture diffuse « Respiration », sans banque, commencé à 20:00:00, joué depuis 0,6 seconde
		Alors la tête de lecture de la frise du sonore en cours est à 0,6 seconde, la position jouée comptée depuis le début de la lecture
		Et le plan du sonore « Respiration » n'a été lu qu'une fois en base

	Scénario: Sur l'onglet Antenne, la frise ne déplace aucune lecture
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Quand l'écran par défaut s'ouvre
		Et je clique au milieu de la frise du sonore en cours
		Alors la frise du sonore en cours n'a demandé aucune position

	Plan du scénario: Le prochain sonore montre ses heures estimées, sa durée et l'indicateur « sain »
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est « Jingle » dans « Fil de jour », estimé de 20:03:30 à 20:03:38, de 8 secondes, sain : <sain>
		Quand l'écran par défaut s'ouvre
		Alors le prochain sonore est bientôt « Jingle »
		Et le prochain sonore a pour événement « Fil de jour » et pour horaire « 20:03:30 → 20:03:38 (0:08) »
		Et le prochain sonore n'a pas de ligne « Emplacement »
		Et le prochain sonore est sain : « <affiche> »

		Exemples:
			| sain | affiche |
			| oui  | oui     |
			| non  | non     |

	Scénario: Un stream qui finit avec son événement a sa fin, et le temps qui lui reste
		https://github.com/dascritch/machincast/issues/242

		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse le stream « Direct studio » dans « Direct », commencé à 19:00:00, joué depuis 1800 secondes, jusqu'à la fin de son événement à 20:00:00
		Quand l'écran par défaut s'ouvre
		Alors le sonore en cours est bientôt « Direct studio »
		Et le sonore en cours a pour événement « Direct » et pour horaire « 19:00:00 → 20:00:00 (fin de l'événement) »
		Et l'avancement du sonore en cours est à « reste 30:00 », à 50 %

	Scénario: Pour un stream sans fin d'événement, la durée et la fin sont inconnues
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse le stream « Direct studio » dans « Direct », commencé à 20:00:00, joué depuis 30 secondes
		Et le prochain sonore est le stream « Relais » dans « Direct », de début inconnu
		Quand l'écran par défaut s'ouvre
		Alors le sonore en cours est bientôt « Direct studio »
		Et le sonore en cours a pour événement « Direct » et pour horaire « 20:00:00, durée inconnue »
		Et l'avancement du sonore en cours est à « durée inconnue »
		Et le sonore en cours a pour emplacement « https://flux.exemple/Direct_studio »
		Et le prochain sonore a pour événement « Direct » et pour horaire « inconnu, durée inconnue »
		Et le prochain sonore a pour emplacement « https://flux.exemple/Relais »
		Et le prochain sonore est sain : « non testé »

	Scénario: Pendant un blanc, l'écran le dit, sans sonore en cours
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture laisse un blanc
		Quand l'écran par défaut s'ouvre
		Alors l'état du binaire lecture est bientôt « Blanc à l'antenne »
		Et le sonore en cours est « — »
		Et le sonore en cours n'a pas de ligne « Emplacement »
		Et le prochain sonore n'a pas de ligne « Emplacement »
		Et le sonore en cours ne montre aucun temps qui reste

	Scénario: Le dernier état du binaire lecture qui s'arrête met l'écran à l'arrêt
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Quand l'écran par défaut s'ouvre
		Et le binaire lecture s'arrête
		Alors l'état du binaire lecture est bientôt « À l'arrêt »
		Et le sonore en cours est « — »

	Scénario: Le binaire lecture qui s'arrête efface tout ce que l'écran disait du sonore en cours
		https://github.com/dascritch/machincast/issues/144

		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le sonore en cours a pour contexte :
			| champ           | valeur              |
			| event_id        | 3                   |
			| event_start     | 2026-10-16 20:00:00 |
			| event_end       | 2026-10-16 22:00:00 |
			| sequence        | Pub                 |
			| bank            | Spots               |
			| public_text     | Radio Machin        |
		Quand l'écran par défaut s'ouvre
		Et le sonore en cours est bientôt « Les Gaufres – Café à minuit »
		Et le binaire lecture s'arrête
		Alors l'état du binaire lecture est bientôt « À l'arrêt »
		Et le sonore en cours a pour événement « — » et pour horaire « — »
		Et le sonore en cours a pour séquence « — » et pour banque « — »
		Et le sonore en cours ne montre aucun temps qui reste, à 0 %
		Et le bandeau montre le texte public « — »
		Et l'événement à l'antenne est « — »
		Et les boutons de fiche de l'onglet Antenne sont inactifs

	Scénario: Un binaire lecture arrêté brutalement, sans dernier état, met aussi l'écran à l'arrêt
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Quand l'écran par défaut s'ouvre
		Et l'état du binaire lecture est bientôt « En diffusion »
		Et la socket d'état se ferme sans dernier état
		Alors l'état du binaire lecture est bientôt « À l'arrêt »

	Scénario: L'écran retrouve le binaire lecture quand il démarre après lui
		Quand l'écran par défaut s'ouvre
		Et la socket d'état du binaire lecture s'ouvre ensuite
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Alors l'état du binaire lecture est bientôt « En diffusion »
		Et le sonore en cours est « Les Gaufres – Café à minuit »

	Scénario: Un message illisible sur la socket est ignoré, et le suivant est lu
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Quand l'écran par défaut s'ouvre
		Et l'état du binaire lecture est bientôt « En diffusion »
		Et un message illisible arrive sur la socket d'état, suivi dans le même envoi d'un état de blanc
		Alors l'état du binaire lecture est bientôt « Blanc à l'antenne »

	Scénario: Un état coupé en deux envois sur la socket est lu en entier
		Étant donné la socket d'état du binaire lecture ouverte
		Quand l'écran par défaut s'ouvre
		Et un état de blanc arrive sur la socket d'état en deux envois
		Alors l'état du binaire lecture est bientôt « Blanc à l'antenne »

	Scénario: Un sonore sans artiste ni titre est affiché comme tel
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse un sonore sans artiste ni titre dans « Fil de jour », commencé à 20:00:00, de 60 secondes
		Quand l'écran par défaut s'ouvre
		Alors le sonore en cours est bientôt « (sans titre) »
		Et le sonore en cours n'a pas de ligne « Emplacement »
		Et le clic droit sur le sonore en cours finit par « Recommencer », « Sauter », « Insérer après ce sonore », « Couper »

	# ─── Contexte du sonore (https://github.com/dascritch/machincast/issues/144) ─────

	Scénario: Le bandeau montre le texte public entre guillemets, et l'événement à l'antenne avec ses heures
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le sonore en cours a pour contexte :
			| champ           | valeur              |
			| event_id        | 3                   |
			| event_start     | 2026-10-16 20:00:00 |
			| event_end       | 2026-10-16 22:00:00 |
			| sequence        | Pub                 |
			| sequence_id     | 4                   |
			| bank            | Spots               |
			| bank_id         | 5                   |
			| public_text     | Radio Machin        |
		Quand l'écran par défaut s'ouvre
		Alors le bandeau montre bientôt le texte public « « Radio Machin » »
		Et l'événement à l'antenne est « Fil de jour, de 20:00 à 22:00 »
		Et le sonore en cours a pour séquence « Pub » et pour banque « Spots »

	Scénario: Le bandeau ne montre que des valeurs : l'état et l'événement à l'antenne se disent en infobulle
		Demandé avec https://github.com/dascritch/machincast/issues/191 : « Binaire lecture : » est implicite, et « Événement à
		l'antenne : » double l'événement du sonore en cours.

		Quand l'écran par défaut s'ouvre
		Alors l'écran n'a aucun intitulé « Binaire lecture : » ni « Événement à l'antenne : »
		Et l'état du binaire lecture a pour infobulle « État de Machin player »
		Et l'événement à l'antenne a pour infobulle « Événement à l'antenne »

	Scénario: Un sonore joué au nom d'une émission le dit, dans le bandeau et pour le sonore en cours
		https://github.com/dascritch/machincast/issues/399

		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le sonore en cours a pour contexte :
			| champ       | valeur   |
			| lender      | Matinale |
			| lender_id   | 9        |
		Quand l'écran par défaut s'ouvre
		Alors l'événement à l'antenne est bientôt « Fil de jour, au nom de « Matinale », permanent »
		Et le sonore en cours a pour événement « Fil de jour, au nom de « Matinale » » et pour horaire « 20:00:00 → 20:03:34 (3:34) »

	Plan du scénario: L'événement à l'antenne dit s'il est permanent, ou sans fin prévue
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le sonore en cours a pour contexte :
			| champ           | valeur  |
			| event_start     | <debut> |
			| event_end       | <fin>   |
		Quand l'écran par défaut s'ouvre
		Alors l'événement à l'antenne est bientôt « <texte> »

		Exemples:
			| debut               | fin | texte                      |
			|                     |     | Fil de jour, permanent     |
			| 2026-10-16 19:00:00 |     | Fil de jour, depuis 19:00  |

	Scénario: Hors d'une séquence ou d'une banque, le sonore le montre
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est « Jingle » dans « Fil de jour », estimé de 20:03:30 à 20:03:38, de 8 secondes, sain : oui
		Et le prochain sonore a pour contexte :
			| champ     | valeur  |
			| bank      | Jingles |
			| bank_id   | 6       |
		Quand l'écran par défaut s'ouvre
		Alors le prochain sonore est bientôt « Jingle »
		Et le sonore en cours a pour séquence « — » et pour banque « — »
		Et le prochain sonore a pour séquence « — » et pour banque « Jingles »
		Et le bandeau montre le texte public « — »

	Scénario: Les boutons de l'onglet Antenne ouvrent la fiche du sonore et celle de l'événement
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le sonore en cours a pour contexte :
			| champ        | valeur |
			| event_id     | 3      |
		Et le prochain sonore est « Jingle » dans « Fil de jour », estimé de 20:03:30 à 20:03:38, de 8 secondes, sain : oui
		Et le prochain sonore a pour contexte :
			| champ        | valeur |
			| event_id     | 8      |
		Quand l'écran par défaut s'ouvre
		Et le sonore en cours est bientôt « Les Gaufres – Café à minuit »
		Et je clique sur le bouton « open_ongoing_sound » de l'onglet Antenne
		Et je clique sur le bouton « open_ongoing_event » de l'onglet Antenne
		Et je clique sur le bouton « open_next_sound » de l'onglet Antenne
		Et je clique sur le bouton « open_next_event » de l'onglet Antenne
		Alors l'onglet Antenne a demandé les fiches :
			| genre     | identifiant | nom                         |
			| sonore    | 12          | Les Gaufres – Café à minuit |
			| événement | 3           | Fil de jour                 |
			| sonore    | 31          | Jingle                      |
			| événement | 8           | Fil de jour                 |

	Scénario: Les boutons de l'onglet Antenne ouvrent la fiche de la séquence et celle de la banque
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le sonore en cours a pour contexte :
			| champ       | valeur  |
			| sequence    | Pub     |
			| sequence_id | 5       |
			| bank        | Jingles |
			| bank_id     | 7       |
		Et le prochain sonore est « Jingle » dans « Fil de jour », estimé de 20:03:30 à 20:03:38, de 8 secondes, sain : oui
		Et le prochain sonore a pour contexte :
			| champ       | valeur   |
			| sequence    | Météo    |
			| sequence_id | 6        |
			| bank        | Rotation |
			| bank_id     | 9        |
		Quand l'écran par défaut s'ouvre
		Et le sonore en cours est bientôt « Les Gaufres – Café à minuit »
		Et je clique sur le bouton « open_ongoing_sequence » de l'onglet Antenne
		Et je clique sur le bouton « open_ongoing_bank » de l'onglet Antenne
		Et je clique sur le bouton « open_next_sequence » de l'onglet Antenne
		Et je clique sur le bouton « open_next_bank » de l'onglet Antenne
		Alors l'onglet Antenne a demandé les fiches :
			| genre    | identifiant | nom      |
			| séquence | 5           | Pub      |
			| banque   | 7           | Jingles  |
			| séquence | 6           | Météo    |
			| banque   | 9           | Rotation |

	Scénario: Sans séquence ni banque, l'onglet Antenne ne propose pas leur fiche
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le sonore en cours a pour contexte :
			| champ       | valeur  |
			| sequence    | Pub     |
			| bank        | Jingles |
			| bank_id     | 7       |
		Et le prochain sonore est « Jingle » dans « Fil de jour », estimé de 20:03:30 à 20:03:38, de 8 secondes, sain : oui
		Quand l'écran par défaut s'ouvre
		Alors le prochain sonore est bientôt « Jingle »
		Et les boutons de séquence et de banque de l'onglet Antenne sont, pour le sonore en cours puis le prochain : inactif, actif, inactif, inactif

	Scénario: Sans événement connu, l'onglet Antenne ne propose pas sa fiche
		https://github.com/dascritch/machincast/issues/144 : un binaire lecture d'avant ce ticket ne dit pas
		l'identifiant de l'événement ; un état peut ne pas dire l'événement du tout.

		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le sonore en cours a pour contexte :
			| champ     | valeur |
			| event     |        |
		Et le prochain sonore est « Jingle » dans « Fil de jour », estimé de 20:03:30 à 20:03:38, de 8 secondes, sain : oui
		Quand l'écran par défaut s'ouvre
		Alors le prochain sonore est bientôt « Jingle »
		Et le sonore en cours a pour événement « — » et pour horaire « 20:00:00 → 20:03:34 (3:34) »
		Et l'événement à l'antenne est « — »
		Et le prochain sonore a pour événement « Fil de jour » et pour horaire « 20:03:30 → 20:03:38 (0:08) »
		Et les boutons de fiche de l'onglet Antenne sont, dans l'ordre sonore en cours, son événement, prochain sonore, son événement : actif, inactif, actif, inactif

	Scénario: Sans sonore, les boutons de fiche de l'onglet Antenne sont inactifs
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture laisse un blanc
		Quand l'écran par défaut s'ouvre
		Alors l'état du binaire lecture est bientôt « Blanc à l'antenne »
		Et les boutons de fiche de l'onglet Antenne sont inactifs

	# ─── Écouter le prochain sonore (https://github.com/dascritch/machincast/issues/223) ─────

	Scénario: Pour un fichier, la ligne « Sain » du prochain sonore propose sa pré-écoute
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est « Jingle » dans « Fil de jour », estimé de 20:03:30 à 20:03:38, de 8 secondes, sain : oui
		Quand l'écran par défaut s'ouvre
		Et le prochain sonore est bientôt « Jingle »
		Alors l'onglet Antenne propose pour le prochain sonore : pré-écoute active, test du flux caché
		Quand je clique sur le bouton « preview_next » de l'onglet Antenne
		Alors la pré-écoute du sonore 31 a été demandée

	Scénario: Un double-clic sur la frise du prochain sonore ouvre aussi sa pré-écoute ; un simple clic, rien
		https://github.com/dascritch/machincast/issues/732 : un clic de trop sur l'onglet Antenne n'ouvre pas la
		pré-écoute.
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est « Jingle » dans « Fil de jour », estimé de 20:03:30 à 20:03:38, de 8 secondes, sain : oui
		Quand l'écran par défaut s'ouvre
		Et le prochain sonore est bientôt « Jingle »
		Et je clique sur la frise du prochain sonore
		Alors aucune pré-écoute n'a été demandée
		Quand je double-clique sur la frise du prochain sonore
		Alors la pré-écoute du sonore 31 a été demandée

	Scénario: L'heure de l'onglet Antenne s'écrit dans la police des horloges, en gras, comme les chiffres du temps restant
		https://github.com/dascritch/machincast/issues/732 : DSEG7 Classic, en italique, livrée avec MachinCast.
		Quand l'écran par défaut s'ouvre
		Alors l'heure de l'onglet Antenne est dans la police « DSEG7 Classic », en italique et en gras

	Scénario: Sans prochain sonore, l'onglet Antenne ne propose ni pré-écoute ni test du flux
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Quand l'écran par défaut s'ouvre
		Et le sonore en cours est bientôt « Les Gaufres – Café à minuit »
		Alors l'onglet Antenne propose pour le prochain sonore : pré-écoute inactive, test du flux caché

	Scénario: Pour un stream, l'onglet Antenne propose de tester la connexion de son flux, qui dit son type et son débit
		Étant donné un serveur de flux local, avec le flux « studio » en ligne
		Et la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est le stream du flux « studio » dans « Direct »
		Quand l'écran par défaut s'ouvre
		Et le prochain sonore est bientôt « Direct studio »
		Alors l'onglet Antenne propose pour le prochain sonore : pré-écoute active, test du flux actif
		Quand je clique sur le bouton « test_next_stream » de l'onglet Antenne
		Alors le test du flux du prochain sonore dit bientôt « Le flux répond : du son arrive, en MPEG-1 Layer 3 (MP3) à 224 kbit/s. »

	# ─── Le tableau des sonores (https://github.com/dascritch/machincast/issues/228, https://github.com/dascritch/machincast/issues/617) ───

	Scénario: Un seul tableau, dans l'ordre du temps : les sonores à venir, le plus lointain en haut, ceux à l'antenne, puis les derniers passés
		Étant donné les passages dans l'airplay :
			| starts_at           | ends_at             | artist      | title         | event       | sequence | bank   | without_incident |
			| 2026-10-16 19:50:00 | 2026-10-16 19:51:00 |             | Spot d'hier   | Fil de jour | Pub      | Spots  | non              |
			| 2026-10-16 19:56:00 | 2026-10-16 20:00:00 | Radio       | Le titre      | Fil de jour |          |        | oui              |
			| 2026-10-16 20:00:00 |                     | Les Gaufres | Café à minuit | Fil de jour |          | Titres |                  |
		Et la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est « Jingle » dans « Fil de jour », estimé de 20:03:30 à 20:03:38, de 8 secondes, sain : oui
		Et les sonores à venir après le prochain sont :
			| start    | end      | duration | artist      | title      | event       | sequence | bank   | healthy |
			| 20:03:38 | 20:06:38 | 180   | Les Gaufres | Le matin   | Fil de jour |          | Titres | oui  |
			| 20:06:38 | 20:07:08 | 30    |             | Spot       | Fil de jour | Pub      | Spots  | non  |
			| 20:07:08 | 20:30:00 | 1800  |             | Le journal | Journal     |          |        | oui  |
		Quand l'écran par défaut s'ouvre
		Et le sonore en cours est bientôt « Les Gaufres – Café à minuit »
		Alors l'encart des sonores de l'onglet Antenne s'intitule « Sonores : les 5 prochains, à l'antenne, et les 10 derniers »
		Et le tableau des sonores de l'onglet Antenne montre :
			| ligne | debut | fin | duree | artiste | titre | evenement | sequence | banque | public | incident |
			| à venir | 20:07:08 | 20:30:00 | 30:00 |  | Le journal | Journal |  |  | Le journal |  |
			| à venir | 20:06:38 | 20:07:08 | 0:30 |  | Spot | Fil de jour | Pub | Spots | Spot | pas sain |
			| à venir | 20:03:38 | 20:06:38 | 3:00 | Les Gaufres | Le matin | Fil de jour |  | Titres | Les Gaufres – Le matin |  |
			| à venir | 20:03:30 | 20:03:38 | 0:08 |  | Jingle | Fil de jour |  |  | Jingle |  |
			| à l'antenne | 20:00:00 | en cours |  | Les Gaufres | Café à minuit | Fil de jour |  | Titres | Les Gaufres – Café à minuit |  |
			| passé | 19:56:00 | 20:00:00 | 4:00 | Radio | Le titre | Fil de jour |  |  | Radio – Le titre |  |
			| passé | 19:50:00 | 19:51:00 | 1:00 |  | Spot d'hier | Fil de jour | Pub | Spots | Spot d'hier | oui |
		Et le tableau des sonores de l'onglet Antenne ne se trie pas
		Et seule la ligne « Café à minuit » du tableau des sonores est en lecture : Début, Fin, Durée et Incident en blanc sur rouge, Artiste à Banque inversées

	Scénario: Le tableau ne montre que les 5 prochains sonores, le prochain annoncé compris
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est « Jingle » dans « Fil de jour », estimé de 20:03:30 à 20:03:38, de 8 secondes, sain : oui
		Et les sonores à venir après le prochain sont :
			| start    | end      | duration | artist | title    | event       | sequence | bank | healthy |
			| 20:03:38 | 20:04:38 | 60       |        | Un       | Fil de jour |          |      | oui     |
			| 20:04:38 | 20:05:38 | 60       |        | Deux     | Fil de jour |          |      | oui     |
			| 20:05:38 | 20:06:38 | 60       |        | Trois    | Fil de jour |          |      | oui     |
			| 20:06:38 | 20:07:38 | 60       |        | Quatre   | Fil de jour |          |      | oui     |
			| 20:07:38 | 20:08:38 | 60       |        | Cinq     | Fil de jour |          |      | oui     |
		Quand l'écran par défaut s'ouvre
		Alors la table des sonores à venir montre :
			| debut | fin | duree | artiste | titre | evenement | sequence | banque | public | incident |
			| 20:06:38 | 20:07:38 | 1:00 |  | Quatre | Fil de jour |  |  | Quatre |  |
			| 20:05:38 | 20:06:38 | 1:00 |  | Trois | Fil de jour |  |  | Trois |  |
			| 20:04:38 | 20:05:38 | 1:00 |  | Deux | Fil de jour |  |  | Deux |  |
			| 20:03:38 | 20:04:38 | 1:00 |  | Un | Fil de jour |  |  | Un |  |
			| 20:03:30 | 20:03:38 | 0:08 |  | Jingle | Fil de jour |  |  | Jingle |  |

	Scénario: Deux sonores à l'antenne, pendant un fondu, ont tous deux l'allure d'un sonore en lecture
		https://github.com/dascritch/machincast/issues/793 remplace le liseré rouge de
		https://github.com/dascritch/machincast/issues/617 : « Fin », « Durée » et « Incident » en blanc sur rouge, « Artiste »
		à « Banque » en couleurs inversées, « Début » inchangé.
		Étant donné les passages dans l'airplay :
			| starts_at           | ends_at             | artist | title    | event       | sequence | bank | without_incident |
			| 2026-10-16 19:56:00 | 2026-10-16 19:59:00 | Radio  | Avant    | Fil de jour |          |      | oui              |
			| 2026-10-16 19:59:00 |                     | Radio  | Sortant  | Fil de jour |          |      |                  |
			| 2026-10-16 20:00:00 |                     | Radio  | Entrant  | Fil de jour |          |      |                  |
		Quand l'écran par défaut s'ouvre
		Alors les lignes « Entrant » et « Sortant » du tableau des sonores sont en lecture : Début, Fin, Durée et Incident en blanc sur rouge, Artiste à Banque inversées

	Scénario: Les sonores à l'antenne ne portent pas d'étiquette « LIVE », seulement leurs couleurs
		https://github.com/dascritch/machincast/issues/674 avait ajouté un onglet « LIVE » sur le liseré de gauche ;
		https://github.com/dascritch/machincast/pull/678 le retire : les couleurs du sonore en lecture suffisent.

		Étant donné les passages dans l'airplay :
			| starts_at           | ends_at             | artist | title    | event       | sequence | bank | without_incident |
			| 2026-10-16 19:56:00 | 2026-10-16 19:59:00 | Radio  | Avant    | Fil de jour |          |      | oui              |
			| 2026-10-16 19:59:00 |                     | Radio  | Sortant  | Fil de jour |          |      |                  |
			| 2026-10-16 20:00:00 |                     | Radio  | Entrant  | Fil de jour |          |      |                  |
		Quand l'écran par défaut s'ouvre
		Alors les lignes « Entrant » et « Sortant » du tableau des sonores sont en lecture : Début, Fin, Durée et Incident en blanc sur rouge, Artiste à Banque inversées
		Et aucune ligne du tableau des sonores ne porte d'étiquette « LIVE »

	Scénario: Le tableau ne remonte pas avant le dernier lancement de Machin player
		https://github.com/dascritch/machincast/issues/674 : le service arrêté ou tout juste lancé, ce qui est passé avant
		son lancement n'est plus à l'antenne.

		Étant donné les passages dans l'airplay :
			| starts_at           | ends_at             | artist | title    | event       | sequence | bank | without_incident |
			| 2026-10-16 19:50:00 | 2026-10-16 19:53:00 | Radio  | Hier     | Fil de jour |          |      | oui              |
			| 2026-10-16 19:56:00 | 2026-10-16 19:59:00 | Radio  | Depuis   | Fil de jour |          |      | oui              |
		Et Machin player lancé à 19:55:00
		Quand l'écran par défaut s'ouvre
		Alors les titres du tableau des sonores sont « Depuis »

	Scénario: Le tableau se relit à l'arrêt du service : le sonore qui jouait n'est plus à l'antenne
		https://github.com/dascritch/machincast/issues/674 : le tableau se relit au début et à la fin de la lecture d'un
		sonore, à l'arrêt et au démarrage du service.

		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et les passages dans l'airplay :
			| starts_at           | ends_at | artist      | title         | event       | sequence | bank | without_incident |
			| 2026-10-16 20:00:00 |         | Les Gaufres | Café à minuit | Fil de jour |          |      |                  |
		Quand l'écran par défaut s'ouvre
		Et le sonore en cours est bientôt « Les Gaufres – Café à minuit »
		Alors seule la ligne « Café à minuit » du tableau des sonores est en lecture : Début, Fin, Durée et Incident en blanc sur rouge, Artiste à Banque inversées
		Quand le passage « Café à minuit » finit à 20:00:40
		Et le binaire lecture s'arrête
		Alors la ligne « Café à minuit » du tableau des sonores n'est bientôt plus en lecture

	Scénario: Un passage qui finit après l'annonce du sonore suivant n'est bientôt plus en lecture
		https://github.com/dascritch/machincast/issues/793 : Machin player écrit la fin d'un passage après avoir annoncé le
		sonore suivant, ou à la fin d'un fondu ; tant qu'un passage à l'antenne n'est plus le sonore en cours, le tableau
		se relit, quelques fois au plus.
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et les passages dans l'airplay :
			| starts_at           | ends_at | artist      | title         | event       | sequence | bank | without_incident |
			| 2026-10-16 19:56:00 |         | Radio       | Le titre      | Fil de jour |          |      |                  |
			| 2026-10-16 20:00:00 |         | Les Gaufres | Café à minuit | Fil de jour |          |      |                  |
		Et l'airplay de l'onglet Antenne relu toutes les 0,1 seconde
		Quand l'écran par défaut s'ouvre
		Et le sonore en cours est bientôt « Les Gaufres – Café à minuit »
		Alors les lignes « Café à minuit » et « Le titre » du tableau des sonores sont en lecture : Début, Fin, Durée et Incident en blanc sur rouge, Artiste à Banque inversées
		Quand le passage « Le titre » finit à 20:00:05
		Alors la ligne « Le titre » du tableau des sonores n'est bientôt plus en lecture
		Et seule la ligne « Café à minuit » du tableau des sonores est en lecture : Début, Fin, Durée et Incident en blanc sur rouge, Artiste à Banque inversées

	Scénario: Les sonores à venir suivent les états publiés, et disparaissent à l'arrêt
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et les sonores à venir après le prochain sont :
			| start    | end      | duration| artist  | title    | event       | sequence | bank   | healthy|
			| 20:03:38 | 20:06:38 | 180   |         | Le matin | Fil de jour |          |        | oui  |
		Quand l'écran par défaut s'ouvre
		Alors la table des sonores à venir a bientôt 1 ligne
		Quand le binaire lecture s'arrête
		Alors la table des sonores à venir a bientôt 0 ligne

	Scénario: Un double-clic sur un sonore à venir ouvre sa fiche, celle de son événement, de sa séquence ou de sa banque
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et les sonores à venir après le prochain sont :
			| start    | end      | duration| artist  | title | event       | sequence | bank   | healthy|
			| 20:06:38 | 20:07:08 | 30    | Radio   | Spot  | Fil de jour | Pub      | Spots  | oui  |
		Quand l'écran par défaut s'ouvre
		Et la table des sonores à venir a bientôt 1 ligne
		Et j'ouvre dans les sonores à venir la cellule « Radio »
		Et j'ouvre dans les sonores à venir la cellule « Fil de jour »
		Et j'ouvre dans les sonores à venir la cellule « Pub »
		Et j'ouvre dans les sonores à venir la cellule « Spots »
		Et j'ouvre dans les sonores à venir la cellule « 20:06:38 »
		Alors l'onglet Antenne a demandé les fiches :
			| genre     | identifiant | nom         |
			| sonore    | 41          | Spot        |
			| événement | 51          | Fil de jour |
			| séquence  | 61          | Pub         |
			| banque    | 71          | Spots       |

	Scénario: Une ligne des sonores à venir propose la pré-écoute de son sonore
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et les sonores à venir après le prochain sont :
			| start    | end      | duration| artist  | title | event       | sequence | bank   | healthy|
			| 20:06:38 | 20:07:08 | 30    | Radio   | Spot  | Fil de jour |          |        | oui  |
		Quand l'écran par défaut s'ouvre
		Et la table des sonores à venir a bientôt 1 ligne
		Et je choisis « Pré-écoute… » au clic droit sur la ligne « Spot » des sonores à venir
		Alors la pré-écoute du sonore 41 a été demandée

	# ─── Emplacement d'un sonore (https://github.com/dascritch/machincast/issues/344) ───
	# L'emplacement d'un fichier n'est plus montré : il se copie, et son dossier s'ouvre, au clic droit. Celui d'un
	# stream reste montré, et se copie aussi.

	Plan du scénario: Le clic droit sur le sonore en cours ou le prochain, d'un fichier, copie son emplacement et ouvre son dossier
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et le prochain sonore est « Jingle » dans « Fil de jour », estimé de 20:03:30 à 20:03:38, de 8 secondes, sain : oui
		Quand l'écran par défaut s'ouvre
		Alors le prochain sonore est bientôt « Jingle »
		Et le clic droit sur le <sonore> finit par « Copier l'emplacement », « Ouvrir le dossier »
		Quand je choisis « Copier l'emplacement » au clic droit sur le <sonore>
		Alors le presse-papiers contient « <emplacement> »
		Quand je choisis « Ouvrir le dossier » au clic droit sur le <sonore>
		Alors le dossier « /srv/musique » a été ouvert

		Exemples:
			| sonore          | emplacement                      |
			| sonore en cours | /srv/musique/Café_à_minuit.flac |
			| prochain sonore | /srv/musique/Jingle.flac         |

	Scénario: Le stream d'un feed en cours montre le remplissage de sa mémoire tampon, sous son adresse
		https://github.com/dascritch/machincast/issues/351
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse le stream « Direct studio » dans « Direct », commencé à 20:00:00, joué depuis 30 secondes
		Quand l'écran par défaut s'ouvre
		Alors le sonore en cours est bientôt « Direct studio »
		Et le sonore en cours n'a pas de mémoire tampon
		Quand la mémoire tampon du stream en cours contient 1,2 seconde sur 2
		Alors la mémoire tampon du sonore en cours montre bientôt « 1,2 s sur 2 s », remplie à 60 %

	Scénario: Le clic droit sur le sonore en cours propose d'abord les sous-menus du menu « Diffusion »
		https://github.com/dascritch/machincast/issues/366, https://github.com/dascritch/machincast/issues/530 : comme dans
		le menu « Diffusion », recommencer, sauter, insérer après ce sonore, couper ; puis, après un trait, son
		emplacement.

		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Quand l'écran par défaut s'ouvre
		Alors le sonore en cours est bientôt « Les Gaufres – Café à minuit »
		Et le clic droit sur le sonore en cours propose :
			| entrée                  | état   | infobulle |
			| Recommencer             | active |           |
			| Sauter                  | active |           |
			| Insérer après ce sonore | active |           |
			| Couper                  | active |           |
			| —                       |        |           |
			| Copier l'emplacement    | active |           |
			| Ouvrir le dossier       | active |           |
		Et le sous-menu « Recommencer » du clic droit sur le sonore en cours propose :
			| entrée         | état     | infobulle                       |
			| ce sonore      | active   | « Café à minuit »               |
			| cette séquence | inactive | Aucune séquence à l'antenne     |
			| cet événement  | active   | « Fil de jour »                 |
		Quand je choisis « Recommencer › cet événement » au clic droit sur le sonore en cours
		Alors l'écran par défaut a demandé l'interruption « restart_event »

	Scénario: Sur un stream, le clic droit sur le sonore en cours ne propose pas de revenir à son début
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse le stream « Direct studio » dans « Direct », commencé à 20:00:00, joué depuis 30 secondes
		Quand l'écran par défaut s'ouvre
		Alors le sonore en cours est bientôt « Direct studio »
		Et le sous-menu « Recommencer » du clic droit sur le sonore en cours propose :
			| entrée         | état     | infobulle                   |
			| ce sonore      | inactive | Un stream n'a pas de début  |
			| cette séquence | inactive | Aucune séquence à l'antenne |
			| cet événement  | active   | « Direct »                  |
		Et le clic droit sur le sonore en cours finit par « Copier l'URL du feed »

	Scénario: Le clic droit sur un stream copie son adresse, sans dossier à ouvrir
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse le stream « Direct studio » dans « Direct », commencé à 20:00:00, joué depuis 30 secondes
		Et le prochain sonore est le stream « Relais » dans « Direct », de début inconnu
		Quand l'écran par défaut s'ouvre
		Alors le sonore en cours est bientôt « Direct studio »
		Et le clic droit sur le sonore en cours finit par « Copier l'URL du feed »
		Et le clic droit sur le prochain sonore finit par « Copier l'URL du feed »
		Quand je choisis « Copier l'URL du feed » au clic droit sur le prochain sonore
		Alors le presse-papiers contient « https://flux.exemple/Relais »

	Scénario: Une ligne des sonores à venir copie l'emplacement de son sonore et ouvre son dossier
		Étant donné la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Et les sonores à venir après le prochain sont :
			| start    | end      | duration| artist  | title | event       | sequence | bank   | healthy|
			| 20:06:38 | 20:07:08 | 30    | Radio   | Spot  | Fil de jour |          |        | oui  |
		Quand l'écran par défaut s'ouvre
		Et la table des sonores à venir a bientôt 1 ligne
		Alors le clic droit sur la ligne « Spot » des sonores à venir propose « Pré-écoute… », « — », « Copier l'emplacement », « Ouvrir le dossier »
		Quand je choisis « Copier l'emplacement » au clic droit sur la ligne « Spot » des sonores à venir
		Alors le presse-papiers contient « /srv/musique/Spot.flac »
		Quand je choisis « Ouvrir le dossier » au clic droit sur la ligne « Spot » des sonores à venir
		Alors le dossier « /srv/musique » a été ouvert

	Plan du scénario: Une ligne de l'airplay copie l'emplacement de son passage, même d'un sonore supprimé depuis
		Étant donné les passages dans l'airplay :
			| starts_at           | ends_at             | artist      | title         | event       | sequence | bank | without_incident |
			| 2026-10-16 19:50:00 | 2026-10-16 19:53:00 | Les Gaufres | Café à minuit | Fil de jour |          |      | oui              |
		Et le passage « Café à minuit » de l'airplay a pour emplacement « <emplacement> »<supprimé>
		Quand l'écran par défaut s'ouvre
		Alors le clic droit sur la ligne « Café à minuit » de l'airplay propose <entrées>
		Quand je choisis « <copier> » au clic droit sur la ligne « Café à minuit » de l'airplay
		Alors le presse-papiers contient « <emplacement> »

		Exemples:
			| emplacement                     | supprimé                   | entrées                                                         | copier                |
			| /srv/musique/Café_à_minuit.flac |                            | « Pré-écoute… », « — », « Copier l'emplacement », « Ouvrir le dossier » | Copier l'emplacement  |
			| /srv/musique/Café_à_minuit.flac | , son sonore supprimé depuis | « Copier l'emplacement », « Ouvrir le dossier »                 | Copier l'emplacement  |
			| https://flux.exemple/Direct     |                            | « Pré-écoute… », « — », « Copier l'URL du feed »                | Copier l'URL du feed  |

	# ─── Airplay des derniers sonores (https://github.com/dascritch/machincast/issues/244) ───

	Scénario: Le tableau de l'onglet Antenne montre les derniers passages, du plus récent au plus ancien, même anciens
		Étant donné les passages dans l'airplay :
			| starts_at           | ends_at             | artist      | title         | event       | sequence | bank   | without_incident |
			| 2026-10-14 08:00:00 | 2026-10-14 08:03:00 | Ancien      | Avant-hier    | Fil de nuit |          |        | oui              |
			| 2026-10-16 08:01:00 | 2026-10-16 08:04:00 | Les Gaufres | Le matin      | Fil de jour |          | Titres | oui              |
			| 2026-10-16 18:00:00 | 2026-10-16 19:02:05 |             | Le journal    | Journal     |          |        | oui              |
			| 2026-10-16 19:50:00 | 2026-10-16 19:51:00 |             | Spot          | Fil de jour | Pub      | Spots  | non              |
			| 2026-10-16 20:00:00 |                     | Les Gaufres | Café à minuit | Fil de jour |          | Titres |                  |
		Quand l'écran par défaut s'ouvre
		Alors la table de l'airplay montre :
			| debut | fin | duree | artiste | titre | evenement | sequence | banque | public | incident |
			| 20:00:00 | en cours |  | Les Gaufres | Café à minuit | Fil de jour |  | Titres | Les Gaufres – Café à minuit |  |
			| 19:50:00 | 19:51:00 | 1:00 |  | Spot | Fil de jour | Pub | Spots | Spot | oui |
			| 18:00:00 | 19:02:05 | 1:02:05 |  | Le journal | Journal |  |  | Le journal |  |
			| 08:01:00 | 08:04:00 | 3:00 | Les Gaufres | Le matin | Fil de jour |  | Titres | Les Gaufres – Le matin |  |
			| 08:00:00 | 08:03:00 | 3:00 | Ancien | Avant-hier | Fil de nuit |  |  | Ancien – Avant-hier |  |

	Scénario: Le tableau de l'onglet Antenne montre le passage en cours, puis s'arrête aux 10 derniers sonores
		Étant donné 12 passages d'une minute dans l'airplay, « Passage 1 » à 19:48:00, le dernier en cours
		Quand l'écran par défaut s'ouvre
		Alors la table de l'airplay a 11 lignes, de « Passage 12 » à « Passage 2 »

	Scénario: Des lignes verticales séparent les trois zones de l'onglet Antenne
		https://github.com/dascritch/machincast/issues/728 : côte à côte, elles se distinguent mieux ainsi que par un
		trait à la suite de leur titre.

		Étant donné la socket d'état du binaire lecture ouverte
		Quand l'écran par défaut s'ouvre
		Alors une ligne verticale sépare le sonore en cours de l'antenne, et une autre l'antenne du prochain sonore
		Et les titres de ces trois zones n'ont pas de trait

	Scénario: Le tableau des sonores de l'onglet Antenne se replie, et son repli est retenu pour le compte
		Étant donné la socket d'état du binaire lecture ouverte
		Quand l'écran par défaut s'ouvre
		Alors l'encart « Sonores : les 5 prochains, à l'antenne, et les 10 derniers » de l'onglet Antenne est déplié
		Quand je clique sur le titre de l'encart « Sonores : les 5 prochains, à l'antenne, et les 10 derniers » de l'onglet Antenne
		Alors l'encart « Sonores : les 5 prochains, à l'antenne, et les 10 derniers » de l'onglet Antenne est replié
		Quand l'écran par défaut se ferme, puis s'ouvre de nouveau
		Alors l'encart « Sonores : les 5 prochains, à l'antenne, et les 10 derniers » de l'onglet Antenne est replié

	Scénario: L'interface est privée : l'airplay montre l'artiste et le titre, même masqués
		Étant donné les passages dans l'airplay :
			| starts_at           | ends_at             | artist      | title         | event       | sequence | bank | without_incident |
			| 2026-10-16 19:50:00 | 2026-10-16 19:53:00 | Les Gaufres | Café à minuit | Fil de jour |          |      | oui              |
		Et le masquage de tous les sonores et de tous les événements
		Quand l'écran par défaut s'ouvre
		Alors la table de l'airplay montre :
			| debut | fin | duree | artiste | titre | evenement | sequence | banque | public | incident |
			| 19:50:00 | 19:53:00 | 3:00 | Les Gaufres | Café à minuit | Fil de jour |  |  |  |  |

	Scénario: Le nom public diffusé est ce que les auditeurs lisent, masquage appliqué
		https://github.com/dascritch/machincast/issues/858 : l'artiste et le titre quand rien ne les masque, sinon le nom public
		de l'événement, sinon le texte public de la configuration.

		Étant donné les passages dans l'airplay :
			| starts_at           | ends_at             | artist      | title         | event       | sequence | bank | without_incident |
			| 2026-10-16 19:50:00 | 2026-10-16 19:53:00 | Les Gaufres | Café à minuit | Fil de jour |          |      | oui              |
		Et le masquage de tous les sonores et de tous les événements
		Et le texte public par défaut de la configuration est « Radio Machin »
		Quand l'écran par défaut s'ouvre
		Alors la table de l'airplay montre :
			| debut    | fin      | duree | artiste     | titre         | evenement   | sequence | banque | public       | incident |
			| 19:50:00 | 19:53:00 | 3:00  | Les Gaufres | Café à minuit | Fil de jour |          |        | Radio Machin |          |

	Scénario: L'airplay se relit à chaque nouveau sonore, jamais en boucle
		Étant donné les passages dans l'airplay :
			| starts_at           | ends_at | artist      | title         | event       | sequence | bank | without_incident |
			| 2026-10-16 20:00:00 |         | Les Gaufres | Café à minuit | Fil de jour |          |      |                  |
		Et la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 30 secondes
		Quand l'écran par défaut s'ouvre
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 31 secondes
		Et le binaire lecture diffuse « Café à minuit » de « Les Gaufres » dans « Fil de jour », commencé à 20:00:00, de 214,5 secondes, joué depuis 32 secondes
		Alors l'airplay a été lu 1 fois
		Quand le passage de « Jingle » commence dans l'airplay à 20:03:34
		Et le binaire lecture diffuse « Jingle » de « Radio » dans « Fil de jour », commencé à 20:03:34, de 8 secondes, joué depuis 0 secondes
		Alors l'airplay a bientôt été lu 2 fois
		Et la première ligne de la table de l'airplay est « Jingle »
		Quand le binaire lecture diffuse « Jingle » de « Radio » dans « Fil de jour », commencé à 20:03:34, de 8 secondes, joué depuis 1 secondes
		Alors l'airplay a été lu 2 fois

	# ─── Lancement ─────────────────────────────────────────────

	Scénario: Sans base de données joignable, une fenêtre explique pourquoi l'interface n'est pas utilisable
		Étant donné un affichage graphique disponible
		Quand Machin interface démarre avec une socket PostgreSQL inexistante
		Alors il s'arrête avec le code 1, après une fenêtre d'erreur « MachinCast : base de données injoignable »
		Et la fenêtre d'erreur explique que l'interface n'est pas utilisable sans sa base de données
		Et la fenêtre d'erreur invite à lire la section « En cas de problème » de INSTALL.fr.md, dans le répertoire de MachinCast
		Et la fenêtre d'erreur détaille l'erreur de PostgreSQL
		Et le message « base de données injoignable » est aussi sur la sortie d'erreur

	Scénario: Un compte sans droit sur la base reçoit la même fenêtre
		Étant donné un affichage graphique disponible
		Et un compte qui ne peut pas endosser le rôle de l'interface
		Quand Machin interface démarre avec une socket PostgreSQL inexistante
		Alors il s'arrête avec le code 1, après une fenêtre d'erreur « MachinCast : base de données injoignable »
		Et la fenêtre d'erreur invite à lire la section « En cas de problème » de INSTALL.fr.md, dans le répertoire de MachinCast
		Et le message « erreur de base de données » est aussi sur la sortie d'erreur

	Scénario: La fenêtre d'erreur parle français, boutons de Qt compris
		Étant donné un affichage graphique disponible
		Et la traduction française de Qt chargée
		Quand Machin interface démarre avec une socket PostgreSQL inexistante
		Alors la fenêtre d'erreur a les boutons « Montrer les détails… », « Ouvrir INSTALL.fr.md » et « Fermer »

	Scénario: L'application Qt de l'interface est créée en français
		Quand l'application Qt de l'interface est créée dans un processus neuf
		Alors Qt y traduit « Show Details... » par « Montrer les détails… »

	Scénario: Le bouton de la fenêtre d'erreur ouvre le document d'installation, dans la langue de la session
		Étant donné un affichage graphique disponible
		Quand Machin interface démarre avec une socket PostgreSQL inexistante
		Et je clique sur « Ouvrir INSTALL.fr.md » dans la fenêtre d'erreur
		Alors le document INSTALL.fr.md du répertoire de MachinCast est ouvert

	Scénario: Sans affichage graphique, Machin interface s'arrête avec le code 1, sans fenêtre
		Quand je lance Machin_interface avec une socket PostgreSQL inexistante
		Alors Machin_interface s'arrête avec le code 1, en signalant « base de données injoignable »

	Plan du scénario: Une fenêtre ne s'ouvre que si un affichage graphique peut la montrer
		Quand l'environnement graphique est <environnement>
		Alors une fenêtre d'erreur <verdict> s'ouvrir

		Exemples:
			| environnement                         | verdict    |
			| DISPLAY=:0                            | peut       |
			| WAYLAND_DISPLAY=wayland-0             | peut       |
			| QT_QPA_PLATFORM=xcb                   | peut       |
			| DISPLAY=:0, QT_QPA_PLATFORM=offscreen | ne peut pas |
			| QT_QPA_PLATFORM=minimal               | ne peut pas |
			| vide                                  | ne peut pas |

	Scénario: Un double-clic sur un élément absent, ou effacé de la base depuis, ne demande aucune fiche
		Étant donné les passages dans l'airplay :
			| starts_at           | ends_at             | artist | title | event       | sequence | bank | without_incident |
			| 2026-10-16 19:50:00 | 2026-10-16 19:51:00 | Radio  | Spot  | Fil de jour |          |      | non              |
		Et le sonore « Spot » est effacé de la base
		Quand l'écran par défaut s'ouvre
		Et j'ouvre dans l'airplay la cellule « Spot »
		Et j'ouvre dans l'airplay la cellule de la colonne « Séquence »
		Et j'ouvre dans l'airplay la cellule de la colonne « Banque »
		Alors l'onglet Antenne n'a demandé aucune fiche

	Scénario: Un double-clic sur l'airplay ouvre la fiche du sonore, de l'événement, de la séquence ou de la banque
		Étant donné les passages dans l'airplay :
			| starts_at           | ends_at             | artist | title | event       | sequence | bank  | without_incident |
			| 2026-10-16 19:50:00 | 2026-10-16 19:51:00 | Radio  | Spot  | Fil de jour | Pub      | Spots | non              |
		Quand l'écran par défaut s'ouvre
		Et j'ouvre dans l'airplay la cellule « Radio »
		Et j'ouvre dans l'airplay la cellule « Spot »
		Et j'ouvre dans l'airplay la cellule « Fil de jour »
		Et j'ouvre dans l'airplay la cellule « Pub »
		Et j'ouvre dans l'airplay la cellule « Spots »
		Et j'ouvre dans l'airplay la cellule « 19:50:00 »
		Et j'ouvre dans l'airplay la cellule « oui »
		Alors l'onglet Antenne a demandé les fiches de l'airplay :
			| genre     | nom         |
			| sonore    | Spot        |
			| sonore    | Spot        |
			| événement | Fil de jour |
			| séquence  | Pub         |
			| banque    | Spots       |


	# ─── L'entrée audio du sonore en cours ou du prochain (https://github.com/dascritch/machincast/issues/625) ───

	Scénario: Le stream d'une entrée audio en cours montre le VU-mètre de l'entrée, à la place de la mémoire tampon
		Étant donné l'onglet Antenne écoute la sortie « dummy », le poste voyant les entrées « alsa_input.usb-studio »
		Et la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse l'entrée « Studio A » sur « alsa_input.usb-studio » dans « Direct », commencé à 20:00:00
		Quand l'écran par défaut s'ouvre
		Alors le sonore en cours est bientôt « Studio A »
		Et le sonore en cours n'a pas de mémoire tampon
		Et le VU-mètre de l'entrée du sonore en cours montre bientôt sa modulation, avec l'infobulle « Modulation de l'entrée audio alsa_input.usb-studio »
		Et le prochain sonore n'a pas de VU-mètre d'entrée

	Scénario: Le prochain sonore d'une entrée audio montre le VU-mètre de l'entrée, sans test du flux
		Étant donné l'onglet Antenne écoute la sortie « dummy », le poste voyant les entrées « alsa_input.usb-studio »
		Et la socket d'état du binaire lecture ouverte
		Et le binaire lecture diffuse le stream « Direct studio » dans « Direct », commencé à 20:00:00, joué depuis 30 secondes
		Et le prochain sonore est l'entrée « Studio A » sur « alsa_input.usb-studio » dans « Plateau »
		Quand l'écran par défaut s'ouvre
		Alors le prochain sonore est bientôt « Studio A »
		Et le VU-mètre de l'entrée du prochain sonore montre bientôt sa modulation
		Et le flux du prochain sonore ne se teste pas
		Et le sonore en cours n'a pas de VU-mètre d'entrée

	Scénario: Une entrée audio introuvable le dit à la place de son VU-mètre
		Étant donné l'onglet Antenne écoute la sortie « pulseaudio », le poste voyant les entrées « alsa_input.pci.analog »
		Et la socket d'état du binaire lecture ouverte
		Et le prochain sonore est l'entrée « Studio mobile » sur « alsa_input.usb-mobile » dans « Plateau »
		Quand l'écran par défaut s'ouvre
		Alors à la place du VU-mètre de l'entrée du prochain sonore, l'onglet dit « Introuvable : le poste ne voit pas cette entrée audio. »
