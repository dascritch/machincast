# language: fr
Fonctionnalité: Fenêtres de dialogue des fiches
	En tant que programmateur de l'antenne,
	je veux que les fiches me posent leurs questions dans des fenêtres claires, en français,
	afin de ne jamais perdre une modification ni retirer un sonore sans le savoir.

	https://github.com/dascritch/machincast/issues/31, https://github.com/dascritch/machincast/issues/112,
	https://github.com/dascritch/machincast/issues/32. Les scénarios des fiches remplacent ces fenêtres par leurs
	réponses ; ceux-ci ouvrent les vraies fenêtres, hors de l'écran du poste, et y cliquent.

	Contexte:
		Étant donné le poste à l'heure de Paris

	Plan du scénario: La question de fermeture d'une fiche modifiée propose trois réponses
		Quand la question de fermeture de « Banque : Jingles » s'ouvre, et que j'y <geste>
		Alors la question a dit « « Banque : Jingles » a des modifications qui ne sont pas enregistrées. »
		Et la question a précisé « Les enregistrer avant de fermer la fiche ? »
		Et la question a proposé « Enregistrer », « Abandonner », « Continuer l'édition »
		Et la réponse est « <reponse> »

		Exemples:
			| geste                      | reponse     |
			| clique sur « Enregistrer » | Enregistrer |
			| clique sur « Abandonner »  | Abandonner  |
			| clique sur « Continuer l'édition » | Continuer l'édition |
			| tape Échap                 | Continuer l'édition |
			| tape Entrée                | Enregistrer |

	Scénario: Avant de rafraîchir une fiche modifiée, la même question le précise
		Quand la question de rafraîchissement de « Banque : Jingles » s'ouvre, et que j'y tape Échap
		Alors la question a dit « « Banque : Jingles » a des modifications qui ne sont pas enregistrées. »
		Et la question a précisé « Les enregistrer avant de rafraîchir la fiche ? »
		Et la réponse est « Continuer l'édition »

	Plan du scénario: Fermer le journal d'une indexation en cours demande s'il faut l'arrêter
		Quand la question d'arrêt de « Audit complet » s'ouvre, et que j'y <geste>
		Alors la question a dit « L'indexation est en cours : « Audit complet ». »
		Et la question a précisé « L'arrêter ? Le fichier en cours d'analyse est laissé tel quel ; le travail fait est gardé, la prochaine indexation reprendra le reste. »
		Et la question a proposé « Arrêter », « Continuer »
		Et la réponse est « <reponse> »

		Exemples:
			| geste                    | reponse |
			| clique sur « Arrêter »   | True    |
			| clique sur « Continuer » | False   |
			| tape Échap               | False   |
			| tape Entrée              | False   |

	Plan du scénario: L'avertissement de réintégration d'un sonore retiré propose trois réponses
		Quand l'avertissement de réintégration « Café à minuit reviendra » s'ouvre, et que j'y <geste>
		Alors la question a dit « Café à minuit reviendra »
		Et la question a proposé « ➖ Retirer quand même », « Ouvrir le dossier », « Annuler le retrait »
		Et la réponse est « <reponse> »

		Exemples:
			| geste                                | reponse               |
			| clique sur « ➖ Retirer quand même » | ➖ Retirer quand même |
			| clique sur « Ouvrir le dossier »     | Ouvrir le dossier     |
			| clique sur « Annuler le retrait »    | Annuler le retrait    |
			| tape Échap                           | Annuler le retrait    |
			| tape Entrée                          | Annuler le retrait    |

	Plan du scénario: La confirmation d'une suppression ne supprime que sur « ❌ Supprimer »
		# https://github.com/dascritch/machincast/issues/33
		Quand la question de suppression « Supprimer le sonore » s'ouvre, et que j'y <geste>
		Alors la question a dit « Supprimer le sonore « Spot » ? »
		Et la question a proposé « ❌ Supprimer », « Annuler la suppression »
		Et la réponse est « <reponse> »

		Exemples:
			| geste                                  | reponse |
			| clique sur « ❌ Supprimer »            | True    |
			| clique sur « Annuler la suppression » | False   |
			| tape Échap                             | False   |
			| tape Entrée                            | False   |

	Plan du scénario: La maintenance de la base demande confirmation, en donnant l'emplacement de la sauvegarde
		# https://github.com/dascritch/machincast/issues/127
		Quand la confirmation de la maintenance, sauvegardes dans « /srv/radio/sauvegardes », s'ouvre, et que j'y <geste>
		Alors la question a dit « Êtes-vous sûr de vouloir lancer cette opération ? »
		Et la question a précisé « Une sauvegarde de la base sera enregistrée à l'emplacement /srv/radio/sauvegardes. »
		Et la question a proposé « Lancer la maintenance », « Choisir l'emplacement… », « Annuler la maintenance »
		Et la réponse est « <reponse> »

		Exemples:
			| geste                                 | reponse                |
			| clique sur « Lancer la maintenance »  | /srv/radio/sauvegardes |
			| clique sur « Annuler la maintenance » | None                   |
			| tape Échap                            | None                   |
			| tape Entrée                           | None                   |

	Plan du scénario: L'emplacement de la sauvegarde se choisit depuis la confirmation de la maintenance
		Quand la confirmation de la maintenance, sauvegardes dans « /srv/radio/sauvegardes », s'ouvre, que j'y choisis l'emplacement, que le sélecteur de répertoires donne « <selecteur> », puis que j'y clique sur « <bouton> »
		Alors le sélecteur de répertoires s'est ouvert sur « /srv/radio/sauvegardes »
		Et la question a précisé « Une sauvegarde de la base sera enregistrée à l'emplacement <emplacement>. »
		Et la réponse est « <reponse> »

		Exemples:
			| selecteur              | bouton                 | emplacement            | reponse                |
			| /media/cle/sauvegardes | Lancer la maintenance  | /media/cle/sauvegardes | /media/cle/sauvegardes |
			|                        | Lancer la maintenance  | /srv/radio/sauvegardes | /srv/radio/sauvegardes |
			| /media/cle/sauvegardes | Annuler la maintenance | /media/cle/sauvegardes | None                   |

	Plan du scénario: La confirmation d'une action sur une sélection ne la fait que sur son bouton, ou Entrée
		# https://github.com/dascritch/machincast/issues/114
		Quand la confirmation de l'action « Désactiver » s'ouvre, et que j'y <geste>
		Alors la question a dit « Désactiver 2 sonores ? Un sonore en aperçu reste en aperçu. »
		Et la question a proposé « Désactiver », « Annuler : Désactiver »
		Et la réponse est « <reponse> »

		Exemples:
			| geste                     | reponse |
			| clique sur « Désactiver » | True    |
			| clique sur « Annuler : Désactiver » | False |
			| tape Échap                | False   |
			| tape Entrée               | True    |

	Plan du scénario: Activer des sonores dont certains ne commencent que plus tard : dès maintenant, ou à leur date
		# https://github.com/dascritch/machincast/issues/962 : Entrée n'avance aucune diffusion.
		Quand la question sur les dates de début des sonores 3 et 5 s'ouvre, et que j'y <geste>
		Alors la question a dit « Certains sonores ne commencent leur diffusion qu'à une date ultérieure. »
		Et la question a précisé « Les activer dès maintenant, ou les laisser en attente de la date de leur début de diffusion ? »
		Et la question a proposé « Activer dès maintenant », « Laisser en attente », « Annuler l'activation »
		Et la réponse est « <reponse> »

		Exemples:
			| geste                                 | reponse |
			| clique sur « Activer dès maintenant » | []      |
			| clique sur « Laisser en attente »     | [3, 5]  |
			| clique sur « Annuler l'activation »   | None    |
			| tape Échap                            | None    |
			| tape Entrée                           | [3, 5]  |

	Plan du scénario: Annuler l'activation d'un sonore activé avec d'autres : toute l'activation, ou la sienne
		# https://github.com/dascritch/machincast/issues/962
		Quand la question sur l'annulation de l'activation des sonores « 3, 5, 8 », à partir du sonore 5, « Jingle », s'ouvre, et que j'y <geste>
		Alors la question, intitulée « Annuler l'activation », a dit « « Jingle » a été activé avec d'autres, 3 sonores en tout, le 21/10/2026 à 09:00. »
		Et la question a précisé « Annuler toute l'activation, ou seulement celle de ce sonore ? Un sonore retrouve l'état et la date de début qu'il avait avant. »
		Et la question a proposé « Annuler toute l'activation », « Seulement ce sonore », « Garder l'activation »
		Et la réponse est « <reponse> »

		Exemples:
			| geste                                     | reponse   |
			| clique sur « Annuler toute l'activation » | [3, 5, 8] |
			| clique sur « Seulement ce sonore »        | [5]       |
			| clique sur « Garder l'activation »        | []        |
			| tape Échap                                | []        |
			| tape Entrée                               | [3, 5, 8] |

	Plan du scénario: Annuler l'activation d'un sonore activé seul
		# https://github.com/dascritch/machincast/issues/962
		Quand la question sur l'annulation de l'activation des sonores « 5 », à partir du sonore 5, « Jingle », s'ouvre, et que j'y <geste>
		Alors la question, intitulée « Annuler l'activation », a dit « Annuler l'activation de « Jingle », du 21/10/2026 à 09:00 ? »
		Et la question a précisé « Il retrouve l'état et la date de début qu'il avait avant. »
		Et la question a proposé « Annuler l'activation », « Garder l'activation »
		Et la réponse est « <reponse> »

		Exemples:
			| geste                               | reponse |
			| clique sur « Annuler l'activation » | [5]     |
			| clique sur « Garder l'activation »  | []      |
			| tape Échap                          | []      |
			| tape Entrée                         | [5]     |

	Scénario: Le bouton qui confirme une action peut porter son emoji, que son titre n'a pas
		# https://github.com/dascritch/machincast/issues/294
		Quand la confirmation de l'action « Ajouter à des banques », au bouton « ➕ Ajouter à des banques », s'ouvre, et que j'y clique sur « ➕ Ajouter à des banques »
		Alors la question a proposé « ➕ Ajouter à des banques », « Annuler : Ajouter à des banques »
		Et la réponse est « True »

	Plan du scénario: Après la vérification complète d'un sonore, rafraîchir sa fiche se propose
		# https://github.com/dascritch/machincast/issues/190
		Quand la question après la vérification s'ouvre, et que j'y <geste>
		Alors la question a dit « Vérification terminée : Neige, actif. Rafraîchir la fiche ? »
		Et la question a proposé « Rafraîchir », « Plus tard »
		Et la réponse est « <reponse> »

		Exemples:
			| geste                     | reponse |
			| clique sur « Rafraîchir » | True    |
			| clique sur « Plus tard »  | False   |
			| tape Échap                | False   |
			| tape Entrée               | True    |

	Plan du scénario: La création d'un événement depuis le calendrier ne se fait que sur « Créer »
		# https://github.com/dascritch/machincast/issues/36 : rien n'est enregistré avant la fiche, Entrée crée.
		Quand la question de création s'ouvre, et que j'y <geste>
		Alors la question a dit « Créer un événement le dimanche 25 octobre 2026 de 13:00 à 14:00 ? »
		Et la question a proposé « Créer », « Annuler la création »
		Et la réponse est « <reponse> »

		Exemples:
			| geste                              | reponse |
			| clique sur « Créer »               | True    |
			| clique sur « Annuler la création » | False   |
			| tape Échap                         | False   |
			| tape Entrée                        | True    |

	Plan du scénario: Le choix d'un moment propose le début de la session ; Entrée donne le moment choisi, Échap aucun
		# https://github.com/dascritch/machincast/issues/631 : pas avant le minimum, maintenant.
		Quand le choix d'un moment proposant le « 2026-10-22 07:00 », à partir du « 2026-10-20 16:40 », s'ouvre, et que j'y <geste>
		Alors le choix d'un moment a dit « Décaler la session de « Matinale » du jeudi 22 octobre à 07:00 au : »
		Et le bouton qui l'abandonne dit « Annuler : Décaler une session »
		Et la réponse est « <reponse> »

		Exemples:
			| geste                                              | reponse             |
			| tape Entrée                                        | 2026-10-22 07:00:00 |
			| choisis le « 2026-10-24 10:00 », puis tape Entrée  | 2026-10-24 10:00:00 |
			| choisis le « 2026-10-24 10:00 », puis clique sur OK | 2026-10-24 10:00:00 |
			| choisis le « 2026-10-19 10:00 », puis tape Entrée  | 2026-10-20 16:40:00 |
			| choisis le « 2026-10-24 10:00 », puis tape Échap   | None                |

	Plan du scénario: Le choix d'un répertoire donne le répertoire choisi, ou rien s'il est abandonné
		Quand le sélecteur de répertoires du poste donne « <selecteur> »
		Alors le répertoire choisi est <choisi>

		Exemples:
			| selecteur      | choisi               |
			| /srv/jingles   | « /srv/jingles »     |
			|                | aucun                |

	Plan du scénario: Le choix des sonores, des banques, des séquences ou des feeds donne ceux sélectionnés, ou aucun s'il est abandonné
		Étant donné les sonores :
			| artist      | title         | type | state  | duration | location                     |
			| Les Gaufres | Café à minuit | file | active | 214      | /srv/jingles/hiver/cafe.flac |
			|             | Spot          | file | active | 30       | /srv/pubs/spot.flac          |
		Et la banque « Publicité », aléatoire, sans nom public, avec « Spot »
		Et la banque « Habillage », séquentielle, sans nom public, avec « Café à minuit »
		Et la séquence « Passage pub », sans nom public, avec le sonore « Spot »
		Et les feeds « Relais », « https://flux.exemple/relais »
		Quand le choix des <genre> s'ouvre, avec la remarque « <remarque> », et que j'y sélectionne tout, puis clique sur « <bouton> »
		Alors le choix s'est intitulé « Ajouter des <genre> »
		Et le choix n'a proposé ni création ni ajout de fichiers
		Et le choix n'a proposé aucune action au clic droit
		Et le choix a expliqué « <explication> »
		Et les <genre> choisis sont <choisis>

		Exemples:
			| genre     | remarque                   | bouton          | explication                                                                                                  | choisis                      |
			| sonores   |                            | ➕ Ajouter       | Choisir parmi les sonores déjà en base (Ctrl ou Maj pour en prendre plusieurs).                              | « Café à minuit », « Spot »  |
			| sonores   |                            | Annuler l'ajout | Choisir parmi les sonores déjà en base (Ctrl ou Maj pour en prendre plusieurs).                              | aucun                        |
			| banques   | Une banque peut revenir.   | ➕ Ajouter       | Choisir parmi les banques déjà en base (Ctrl ou Maj pour en prendre plusieurs). Une banque peut revenir.     | « Habillage », « Publicité » |
			| banques   | Une banque peut revenir.   | Annuler l'ajout | Choisir parmi les banques déjà en base (Ctrl ou Maj pour en prendre plusieurs). Une banque peut revenir.     | aucun                        |
			| séquences | Une séquence peut revenir. | ➕ Ajouter       | Choisir parmi les séquences déjà en base (Ctrl ou Maj pour en prendre plusieurs). Une séquence peut revenir. | « Passage pub »              |
			| feeds     | Un élément peut revenir.   | ➕ Ajouter       | Choisir parmi les feeds déjà en base (Ctrl ou Maj pour en prendre plusieurs). Un élément peut revenir.       | « Relais »                   |

	Scénario: Le choix des banques peut ne proposer que certaines d'entre elles
		# https://github.com/dascritch/machincast/issues/114
		Étant donné les sonores :
			| artist | title | type | state  | duration | location            |
			|        | Spot  | file | active | 30       | /srv/pubs/spot.flac |
		Et la banque « Publicité », aléatoire, sans nom public, avec « Spot »
		Et la banque « Habillage », séquentielle, sans nom public, avec « Spot »
		Et la banque « Nuit », aléatoire, sans nom public, avec « Spot »
		Quand le choix des banques s'ouvre, parmi « Publicité », « Nuit », et que j'y sélectionne tout, puis clique sur « ➕ Ajouter »
		Alors les banques choisies sont « Nuit », « Publicité »

	Plan du scénario: Une saisie donne le texte tapé, ou rien si elle est abandonnée
		# https://github.com/dascritch/machincast/issues/983 : la saisie des plugins, dont le bouton dit ce qu'il annule.
		Quand la saisie « Nouvelle destination », abandonnée par « Annuler la création », propose « site », et que j'y <geste>
		Alors la saisie a dit « Nom de la destination : »
		Et la réponse est « <reponse> »

		Exemples:
			| geste                              | reponse |
			| tape Entrée                        | site    |
			| tape Échap                         | None    |
			| clique sur « Annuler la création » | None    |

	Scénario: Une saisie peut proposer une liste
		Quand la saisie d'un choix parmi « Document vide », « Antenne, en XML » propose « Antenne, en XML », et que j'y tape Entrée
		Alors la réponse est « Antenne, en XML »

	Scénario: Ouvrir un dossier le montre dans le navigateur de fichiers du poste
		Quand j'ouvre le dossier « /srv/jingles/hiver »
		Alors le poste a ouvert l'adresse « file:///srv/jingles/hiver »

	Plan du scénario: Le choix d'un jour part du premier jour possible ; Entrée donne le jour choisi, Échap aucun
		# https://github.com/dascritch/machincast/issues/273
		Quand le choix d'un jour à partir du « 2026-10-22 » s'ouvre, et que j'y <geste>
		Alors le choix d'un jour a dit « Sauter les sessions de « Matinale » à partir du jeudi 22 octobre, jusqu'au : »
		Et le bouton qui l'abandonne dit « Annuler : Sauter des sessions »
		Et la réponse est « <reponse> »

		Exemples:
			| geste                                     | reponse    |
			| tape Entrée                               | 2026-10-22 |
			| choisis le « 2026-10-28 », puis tape Entrée | 2026-10-28 |
			| choisis le « 2026-10-28 », puis clique sur OK | 2026-10-28 |
			| choisis le « 2026-10-20 », puis tape Entrée | 2026-10-22 |
			| choisis le « 2026-10-28 », puis tape Échap  | None       |
