# language: fr
Fonctionnalité: Arrêter l'interface depuis un terminal (https://github.com/dascritch/machincast/issues/1117)
	En tant que testeur,
	je veux que Ctrl-C ferme l'interface comme sa croix,
	afin de ne perdre aucune fiche modifiée, et de ne laisser aucun rapport de plantage.

	Contexte:
		Étant donné l'horloge de l'interface au « 2026-12-26 10:00:00 »
		Et la fenêtre de l'interface est ouverte, à l'écoute des signaux

	Plan du scénario: Ctrl-C et l'arrêt demandé par un autre programme ferment la fenêtre
		Quand l'interface reçoit <signal>
		Alors la fenêtre de l'interface se ferme

		Exemples:
			| signal  |
			| SIGINT  |
			| SIGTERM |

	Scénario: Une fiche peut refuser la fermeture : l'interface reste, et un autre Ctrl-C redemande
		Étant donné une fiche modifiée, dont je continue l'édition
		Quand l'interface reçoit SIGINT
		Alors la question de fermeture a été posée 1 fois, et la fenêtre reste ouverte
		Quand l'interface reçoit SIGINT
		Alors la question de fermeture a été posée 2 fois, et la fenêtre reste ouverte

	Scénario: Une boîte de dialogue ouverte attend d'abord sa réponse, et le log le dit
		Étant donné une boîte de dialogue ouverte
		Quand l'interface reçoit SIGINT
		Alors la fenêtre reste ouverte
		Et le log dit « arrêt demandé : l'interface attend la réponse à la boîte de dialogue ouverte »

	Scénario: Une fois l'interface finie, les signaux reprennent leur effet d'avant
		Quand l'interface cesse d'écouter les signaux
		Alors SIGINT et SIGTERM ont leur effet d'avant
