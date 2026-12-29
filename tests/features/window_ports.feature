# language: fr
Fonctionnalité: Ce que la fenêtre garantit, sans base de données
	En tant que technicien d'antenne,
	je veux un fil musical toujours là, et un feed par entrée audio,
	afin que l'antenne ait toujours quelque chose à jouer, et que chaque entrée puisse y passer.

	https://github.com/dascritch/machincast/issues/1159. Le fil musical garanti (machincast.interface.background_programming),
	les feeds des entrées audio (machincast.interface.input_feeds) et la reprogrammation
	(machincast.interface.next_broadcast) lisent et écrivent la base par leurs ports : ces scénarios leur en donnent les
	doublures. Dans la fenêtre et sur la base de test, ils sont dans background_programming.feature, dans
	audio_input_feeds.feature du plugin feed, et dans next_broadcast.feature.

	Plan du scénario: Sans fil musical, il s'en crée un, au premier nom libre
		Étant donné en mémoire, les événements <evenements>
		Quand je garantis en mémoire un fil musical
		Alors le fil musical « <cree> » est créé en mémoire

		Exemples:
			| evenements                          | cree          |
			| « Matinale »                        | Fil musical   |
			| « Fil musical », « Fil musical 3 »  | Fil musical 2 |
			| « Fil musical », « Fil musical 2 »  | Fil musical 3 |

	Scénario: Avec un fil musical, rien ne se crée
		Étant donné en mémoire, le fil musical « Nuit »
		Quand je garantis en mémoire un fil musical
		Alors aucun fil musical n'est créé en mémoire

	Scénario: Une entrée audio nouvelle a son feed, une entrée renommée renomme le sien
		Étant donné en mémoire, le feed « Studio A » de l'entrée « alsa.studio »
		Quand j'enregistre en mémoire les entrées « Plateau » sur « alsa.studio », « Ligne » sur « alsa.ligne »
		Alors les feeds en mémoire sont « Plateau », « Ligne »
		Et rien n'est dit des entrées

	Scénario: Un nom déjà pris laisse une entrée sans feed, ou son feed sous son ancien nom
		Étant donné en mémoire, le feed « Radio voisine » à une adresse
		Et en mémoire, le feed « Studio A » de l'entrée « alsa.studio »
		Quand j'enregistre en mémoire les entrées « Radio voisine » sur « alsa.studio », « Radio voisine » sur « alsa.ligne », « Micro » sur « alsa.micro »
		Alors les feeds en mémoire sont « Radio voisine », « Studio A », « Micro »
		Et il est dit deux fois « L'entrée audio « Radio voisine » n'a pas de feed : un autre feed porte déjà ce nom. »

	Plan du scénario: Une prochaine diffusion se décale, sauf sans session, permanente, ou déjà à l'antenne
		Quand on demande à décaler <diffusion>
		Alors la raison du refus est « <raison> »

		Exemples:
			| diffusion                              | raison                                                      |
			| une émission dans une heure            |                                                             |
			| une émission commencée                 | Déjà à l'antenne                                            |
			| un fil musical permanent               | Un fil musical permanent n'a pas de session à décaler       |
			| un événement sans prochaine diffusion  | Aucune diffusion dans les huit semaines                     |
