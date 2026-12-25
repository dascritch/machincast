# language: fr
Fonctionnalité: Les listes de cartes son et d'entrées audio, aux noms aussi longs qu'ils viennent
	En tant que responsable technique,
	je veux que la page « Audio » tienne dans sa fenêtre quels que soient les noms de mes cartes son,
	afin de la régler sans défiler de côté.

	https://github.com/dascritch/machincast/issues/1033 : machincast.interface.device_choice.DeviceChoice est la liste
	déroulante de l'antenne, de la pré-écoute, dans les réglages comme dans sa fenêtre, et des entrées à ajouter. Le poste donne leurs noms aux périphériques : un
	contrôleur de carte mère passe 90 caractères. La liste prend la place qu'on lui laisse. Elle abrège un nom trop long
	en son milieu, car les sorties d'une même carte ne se distinguent que par leur fin.

	Contexte:
		Étant donné une liste de périphériques de 300 pixels, d'infobulle « La carte de l'antenne », avec :
			| nom                                                                                       |
			| 500 Series Chipset Family On-Package High Definition Audio HDMI / DisplayPort 1 Output |
			| 500 Series Chipset Family On-Package High Definition Audio HDMI / DisplayPort 2 Output |
			| Casque USB                                                                                |

	Scénario: Un nom trop long est abrégé en son milieu, et sa fin distingue les sorties d'une même carte
		Quand j'y choisis le nom 1
		Alors elle montre un nom abrégé, de « 500 » à « 1 Output », qui tient dans sa place
		Quand j'y choisis le nom 2
		Alors elle montre un nom abrégé, de « 500 » à « 2 Output », qui tient dans sa place

	Scénario: Un nom assez court se lit en entier
		Quand j'y choisis le nom 3
		Alors elle montre « Casque USB »

	Scénario: L'infobulle donne le nom entier, puis ce que la liste choisit
		Quand j'y choisis le nom 1
		Et je survole la liste
		Alors l'infobulle montrée est « 500 Series Chipset Family On-Package High Definition Audio HDMI / DisplayPort 1 Output », puis « La carte de l'antenne »

	Scénario: Dépliée, la liste montre chaque nom en entier
		Quand je déplie la liste
		Alors chaque nom y a la place de son texte

	Scénario: Un nom long n'élargit pas la page qui a la liste
		Alors la liste demande la même largeur qu'avec le seul nom « Casque USB »
