# language: fr
Fonctionnalité: L'onglet « Alertes » de Push : qui prévenir d'un incident de diffusion, et quand
	En tant que technicien radio,
	je veux cocher qui est prévenu, par quel canal, au début d'un incident, à sa fin ou dans un bilan quotidien,
	afin de ne pas écrire une publication pour chacun.

	https://github.com/dascritch/machincast/issues/395. Une ligne est une destination de Push, une colonne une publication :
	rien de plus en base, et tout se règle encore dans les deux autres onglets.

	Contexte:
		Étant donné les modes d'envoi « Courrier », à une personne, et « Crieur », en public
		Et la destination « technique », nommée « Canal technique », du mode « postier »
		Et la destination « astreinte », nommée « Astreinte », du mode « postier »
		Et la destination « place », nommée « Place du village », du mode « crieur »

	Scénario: Seuls les contacts se proposent, par leur nom, pas une destination publique
		Quand la fenêtre du plugin s'ouvre
		Alors les onglets de la fenêtre sont « Alertes », « Destinations », « Publications »
		Et les alertes sont :
			| Contact         | Par      | Début | Fin | Bilan quotidien |
			| Astreinte       | Courrier | non   | non | non             |
			| Canal technique | Courrier | non   | non | non             |

	Scénario: Une destination publique déjà prévenue se montre, pour le voir et la décocher
		Étant donné la publication « urgence », vers « place », à chaque incident
		Quand la fenêtre du plugin s'ouvre
		Alors les alertes sont :
			| Contact         | Par      | Début | Fin | Bilan quotidien |
			| Astreinte       | Courrier | non   | non | non             |
			| Canal technique | Courrier | non   | non | non             |
			| Place du village | Crieur  | oui   | non | non             |

	Plan du scénario: La première coche d'une colonne crée sa publication, avec l'objet et le texte
		Quand la fenêtre du plugin s'ouvre
		Et je coche « <colonne> » pour « Canal technique »
		Alors la publication « <publication> » envoie « subject.txt, <document> » à « technique », <quand>
		Et l'onglet des publications montre « <publication> »
		Quand je coche « <colonne> » pour « Astreinte »
		Alors la publication « <publication> » envoie « subject.txt, <document> » à « technique, astreinte », <quand>

		Exemples:
			| colonne         | publication | document      | quand                          |
			| Début           | alerte      | incidents.txt | à chaque incident              |
			| Fin             | fin         | incidents.txt | à la fin d'un incident         |
			| Bilan quotidien | bilan       | bilan.txt     | chaque jour                    |

	Scénario: Une publication déjà réglée sert, avec ses documents, et une désactivée ne se réveille pas
		Étant donné la publication « urgence », vers « technique », à chaque incident
		Et la publication désactivée « fin », vers « technique », à la fin d'un incident
		Quand la fenêtre du plugin s'ouvre
		Et je coche « Début » pour « Astreinte »
		Alors la publication « urgence » envoie « message.txt » à « technique, astreinte », à chaque incident
		Quand je coche « Fin » pour « Astreinte »
		Alors la publication « fin_2 » envoie « subject.txt, incidents.txt » à « astreinte », à la fin d'un incident

	Scénario: Décocher retire le contact de toutes ses publications, qui gardent leurs réglages
		Étant donné la publication « alerte », vers « technique » et « astreinte », à chaque incident
		Et la publication « urgence », vers « technique », à chaque incident
		Quand la fenêtre du plugin s'ouvre
		Et je décoche « Début » pour « Canal technique »
		Alors la publication « alerte » envoie « message.txt » à « astreinte », à chaque incident
		Et la publication « urgence » envoie « message.txt » à « », à chaque incident
		Et les alertes sont :
			| Contact         | Par      | Début | Fin | Bilan quotidien |
			| Astreinte       | Courrier | oui   | non | non             |
			| Canal technique | Courrier | non   | non | non             |

	Scénario: Une publication en cours de modification garde ce qu'on y a changé
		Étant donné la publication « alerte », vers « astreinte », à chaque incident
		Quand la fenêtre du plugin s'ouvre
		Et je règle l'intervalle sur 20 minutes
		Et je coche « Début » pour « Canal technique »
		Et j'enregistre la publication
		Alors la publication « alerte » envoie « message.txt » à « astreinte, technique », à chaque incident
		Et la publication « alerte » est enregistrée, à chaque incident, au plus toutes les 20 minutes

	Scénario: Ce qui change dans les deux autres onglets se voit au retour
		Quand la fenêtre du plugin s'ouvre
		Et l'onglet « Publications » s'ouvre
		Et la publication « urgence », vers « technique », à chaque incident, est enregistrée ailleurs
		Et l'onglet « Alertes » s'ouvre
		Alors les alertes sont :
			| Contact         | Par      | Début | Fin | Bilan quotidien |
			| Astreinte       | Courrier | non   | non | non             |
			| Canal technique | Courrier | oui   | non | non             |

	Scénario: Un nouveau contact se règle dans les destinations, puis on revient cocher
		Quand la fenêtre du plugin s'ouvre
		Alors « Nouveau contact » propose « Courrier »
		Quand je demande un nouveau contact « Courrier », nommé « Direction d'antenne »
		Alors l'onglet « Destinations » est ouvert
		Et le mode d'envoi choisi est « Courrier »
		Quand j'enregistre la destination
		Alors l'onglet « Alertes » est ouvert
		Et le contact choisi est « Direction d'antenne »

	Scénario: Un contact abandonné ne change rien
		Quand la fenêtre du plugin s'ouvre
		Et je demande un nouveau contact « Courrier », puis j'abandonne par « Annuler la création »
		Alors l'onglet « Alertes » est ouvert

	Scénario: Un contact se modifie et s'essaie depuis la liste
		Quand la fenêtre du plugin s'ouvre
		Et je choisis le contact « Canal technique »
		Et je clique sur « Tester le contact »
		Alors le résultat dit bientôt « “Canal technique”: Envoyé : distribué »
		Quand je clique sur « Modifier le contact… »
		Alors l'onglet « Destinations » est ouvert
		Et la destination choisie est « technique »

	Scénario: Sans plugin qui écrit à une personne, l'onglet dit lesquels activer
		Étant donné aucun mode d'envoi en plus
		Quand la fenêtre du plugin s'ouvre
		Alors l'onglet des alertes dit « Pour prévenir quelqu'un, activer un plugin qui envoie des messages, comme E-mail pour Push, Signal pour Push ou Slack pour Push : Fichier → Paramètres du service…, onglet « Plugins ». »
		Et le bouton « Nouveau contact » est indisponible

	# ─── Au premier lancement de l'interface ─────────────────
	# Machin prepare écrit [plugins.push] alerts = true quand l'installateur demande à être prévenu.

	Plan du scénario: La fenêtre s'ouvre au lancement de l'interface tant que personne n'est réglé, si Machin prepare l'a demandé
		Étant donné <les destinations>
		Quand l'interface se lance, les alertes <demandées> par Machin prepare
		Alors la fenêtre des alertes <est ouverte>

		Exemples:
			| les destinations     | demandées     | est ouverte         |
			| aucune destination   | demandées     | est ouverte         |
			| aucune destination   | non demandées | n'est pas ouverte   |
			| trois destinations   | demandées     | n'est pas ouverte   |

	Scénario: Une base injoignable n'empêche pas l'interface de se lancer
		Étant donné aucune destination
		Et la base est injoignable
		Quand l'interface se lance, les alertes demandées par Machin prepare
		Alors la fenêtre des alertes n'est pas ouverte
