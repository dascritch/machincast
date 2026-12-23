# language: fr
Fonctionnalité: Le style des pages de l'intranet
	En tant que membre de l'équipe connecté à l'intranet,
	je veux des pages au même style, proche de celui de l'interface, en thème clair comme en thème sombre,
	afin de m'y retrouver d'un poste à l'autre.

	https://github.com/dascritch/machincast/issues/727. Les boutons et les champs ont les classes de Pure
	(https://github.com/pure-css/pure), que l'intranet sert lui-même ; intranet.css leur donne les couleurs de Breeze, le
	style de KDE. La grille horaire a sa feuille, grille.css, que reprennent les documents autonomes des plugins
	« calendar » et « push ».

	Contexte:
		Étant donné les comptes de l'intranet :
			| nom   | mot de passe    | rôle        | état  |
			| regie | tisane-au-micro | actions API | actif |
		Et une session valide de « regie », de jeton « jeton-de-regie »
		Et une session à valider de « regie », de jeton « jeton-en-attente »
		Et l'API de l'intranet sur la base de test, à « 2026-11-20 10:00:00 »

	Plan du scénario: Chaque page de l'intranet a sa feuille de style, la connexion comprise
		Quand je demande à l'API « GET <page> », <jeton>
		Alors l'API répond 200
		Et la page charge la feuille de style de l'intranet

		Exemples:
			| page           | jeton                              |
			| /login         | sans jeton                         |
			| /validation    | avec le jeton « jeton-en-attente » |
			| /              | avec le jeton « jeton-de-regie »   |
			| /calendar      | avec le jeton « jeton-de-regie »   |
			| /documentation | avec le jeton « jeton-de-regie »   |

	Scénario: Pure est livré tel que publié, avec sa licence
		Alors « pure-min.css » est celui de Pure 3.1.0, sans aucune modification
		Et « PURE-LICENSE.txt » est la licence de Pure, sans aucune modification

	Scénario: Les règles de MachinCast l'emportent toujours sur celles de Pure
		Alors la feuille de style de l'intranet charge « pure-min.css » dans une couche à part, avant ses propres règles

	Plan du scénario: Un texte se lit sur chaque fond où il s'écrit, au contraste de 4,5 du WCAG
		Alors en thème <thème>, l'intranet écrit lisiblement :
			| texte   | sur                                                |
			| texte   | fond, vue, vue-alternee, onglet, bouton, selection |
			| discret | fond, vue, vue-alternee                            |
			| lien    | fond, vue, vue-alternee                            |
			| alerte  | fond, vue                                          |

		Exemples:
			| thème  |
			| clair  |
			| sombre |

	Scénario: Chaque bouton et chaque formulaire de l'intranet a la classe de Pure
		Alors dans les gabarits de l'intranet, chaque bouton a la classe « pure-button »
		Et dans les gabarits de l'intranet, chaque formulaire à remplir a la classe « pure-form »

	Scénario: Un document autonome n'emporte que la grille horaire et ses propres règles
		Alors la feuille de style d'un document autonome contient « .calendrier { »
		Et la feuille de style d'un document autonome ne contient pas « .bandeau »
		Et la feuille de style d'un document autonome ne charge aucun fichier
