# language: fr
Fonctionnalité: Robustesse du code, relevée au tour du code source
	En tant qu'équipe de l'antenne,
	je veux que MachinCast ne laisse ni ressource ouverte ni attente sans fin,
	afin que la diffusion et l'interface tiennent des jours sans être relancées.

	https://github.com/dascritch/machincast/issues/187. Chaque scénario couvre un risque relevé au tour du code : une
	socket ou un descripteur qui reste ouvert après une erreur, une mémoire qui grossit sans limite, une commande
	système qui peut ne jamais répondre, une réponse inattendue qui ferait planter un écran.

	# ─── Socket d'état de Machin player ──────────────────────

	Scénario: Une socket d'état qui ne peut pas être ouverte ne laisse aucun descripteur ouvert
		Étant donné une socket d'état dont le chemin est trop long pour le système
		Quand Machin player tente de l'ouvrir
		Alors l'ouverture échoue
		Et aucun descripteur de fichier n'est resté ouvert

	Scénario: Une diffusion arrêtée par une erreur ferme sa socket d'état
		Étant donné le poste à l'heure de Paris
		Et l'horloge du binaire au « 2026-10-14 19:59:50 »
		Et la socket d'état de la diffusion dans un répertoire temporaire
		Et le fil musical permanent « Continue », avec les sonores « f1 »
		Quand la diffusion démarre au plus vite
		Et une erreur interrompt la boucle de diffusion
		Alors l'erreur remonte jusqu'à Machin player
		Et la socket d'état est effacée, et plus rien n'y répond

	# ─── Client de la socket d'état, dans l'interface ─────────

	Scénario: Un message trop long ne fait pas grossir la mémoire de l'interface
		Étant donné un serveur de socket d'état de test
		Quand l'interface s'y connecte
		Et le serveur annonce un message plus long que permis
		Alors l'interface se déconnecte, en le signalant, puis se reconnecte
		Quand le serveur envoie un message complet
		Alors elle a reçu le message complet

	# ─── Commandes système de l'interface ─────────────────────

	Plan du scénario: La date de création d'un fichier est inconnue quand stat <cas>
		Quand la fiche d'un sonore demande la date de création de son fichier, et que stat <cas>
		Alors la date de création est inconnue

		Exemples:
			| cas                       |
			| ne répond pas             |
			| ne donne pas un nombre    |
			| n'existe pas sur le poste |

	Plan du scénario: La version de MachinCast se donne sans date quand git <cas>
		Quand Aide → Version demande la date du dernier commit, et que git <cas>
		Alors la date du dernier commit est inconnue

		Exemples:
			| cas                       |
			| ne répond pas             |
			| ne donne aucune date      |
			| n'existe pas sur le poste |

	# ─── Un Machin player figé ─────────────────────────────────

	Scénario: La diffusion donne signe de vie à systemd, toutes les 5 secondes au plus
		https://github.com/dascritch/machincast/issues/1131 : systemd relance un service qui s'arrête, pas un
		service qui tourne sans plus rien faire. Sans signe de vie pendant 30 secondes, il le tue et le relance.
		Étant donné un systemd qui attend les signes de vie du service
		Quand la diffusion fait 20 pas, d'une seconde chacun
		Alors systemd a reçu 4 signes de vie

	Scénario: Hors du service, la diffusion tourne sans signe de vie
		Quand la diffusion fait 20 pas, d'une seconde chacun
		Alors la diffusion a fini ses pas

	Scénario: Un systemd qui ne répond plus n'arrête pas la diffusion
		Étant donné un systemd dont la socket a disparu
		Quand la diffusion fait 20 pas, d'une seconde chacun
		Alors la diffusion a fini ses pas
