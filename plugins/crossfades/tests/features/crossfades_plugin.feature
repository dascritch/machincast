# language: fr
Fonctionnalité: Le plugin virtuel « crossfades » : essayer un enchaînement
	En tant que technicien radio,
	je veux n'offrir l'onglet Enchaînements qu'à la radio qui s'en sert,
	afin de garder une interface simple.

	https://github.com/dascritch/machincast/issues/1006. Le plugin n'a pas de code : la fonction reste dans le cœur. Ce que
	fait l'onglet est dans tests/features/transitions.feature.

	Contexte:
		Étant donné le poste à l'heure de Paris
		Et l'horloge de l'interface au « 2026-10-21 09:00:00 »

	Scénario: Sans le plugin, l'onglet Enchaînements n'est pas offert
		Quand la fenêtre de l'interface s'ouvre
		Alors le menu « Affichage » n'offre pas l'entrée « Ouvrir l'onglet Enchaînements »
		Et le manifest du plugin « crossfades » est virtuel

	Plan du scénario: Le plugin porte un nom qui dit ce qu'il règle, son onglet garde le sien
		https://github.com/dascritch/machincast/issues/1280
		Alors en « <langue> », le plugin s'appelle « <nom> », et sa description cite l'onglet « <onglet> »

		Exemples:
			| langue | nom                   | onglet        |
			| fr     | Ajustements du mixage | Enchaînements |
			| en     | Mix adjustments       | Transitions   |

	Plan du scénario: La fenêtre du plugin ouvre l'onglet, et se ferme
		https://github.com/dascritch/machincast/issues/1280
		Étant donné que le plugin « crossfades » est activé
		Quand la fenêtre de l'interface s'ouvre
		Et l'onglet Enchaînements est <avant>
		Et je clique sur « Ouvrir l'onglet Enchaînements » dans la fenêtre du plugin « crossfades »
		Alors la fenêtre du plugin est fermée
		Et l'onglet « Enchaînements », unique, est au premier plan

		Exemples:
			| avant                      |
			| fermé                      |
			| ouvert, derrière l'antenne |

	Scénario: La fenêtre d'un autre plugin n'ouvre pas cet onglet
		Étant donné que le plugin « crossfades » est activé
		Quand la fenêtre de l'interface s'ouvre
		Alors la fenêtre du plugin « simulation » n'a aucun bouton d'onglet

	Scénario: Sans le plugin, un onglet Enchaînements retenu n'est pas rouvert
		Étant donné les onglets retenus « transitions »
		Quand la fenêtre de l'interface s'ouvre
		Alors la fenêtre n'a pas d'onglet « Enchaînements »

	Scénario: Avec le plugin, un onglet Enchaînements retenu est rouvert
		Étant donné que le plugin « crossfades » est activé
		Et les onglets retenus « transitions »
		Quand la fenêtre de l'interface s'ouvre
		Alors la fenêtre a un onglet « Enchaînements »

	Scénario: L'écoute d'un enchaînement et la pré-écoute s'arrêtent l'une l'autre
		Étant donné que le plugin « crossfades » est activé
		Et le fichier « sain.flac » en base
		Quand la fenêtre de l'interface s'ouvre
		Et ce sonore se joue dans la fenêtre de pré-écoute
		Et l'onglet Enchaînements, ouvert par le menu « Affichage », joue son enchaînement
		Alors la fenêtre de pré-écoute est arrêtée
		Quand ce sonore se joue dans la fenêtre de pré-écoute
		Alors l'onglet Enchaînements est arrêté

	Plan du scénario: L'onglet s'écoute sur la sortie choisie dans la fenêtre de pré-écoute, ouvert avant ou après ce choix
		https://github.com/dascritch/machincast/issues/1279
		Étant donné que le plugin « crossfades » est activé
		Quand la fenêtre de l'interface s'ouvre
		Et <premier>
		Et <second>
		Et l'onglet Enchaînements, ouvert par le menu « Affichage », joue son enchaînement
		Alors l'enchaînement joue sur la sortie « casque-usb »

		Exemples:
			| premier                                                            | second                                                             |
			| l'onglet Enchaînements s'ouvre                                     | la sortie « casque-usb » est choisie dans la fenêtre de pré-écoute |
			| la sortie « casque-usb » est choisie dans la fenêtre de pré-écoute | l'onglet Enchaînements s'ouvre                                     |

	Scénario: Un sonore de la base s'essaie avec les réglages de sa banque
		Étant donné que le plugin « crossfades » est activé
		Et le fichier « sain.flac » en base
		Et la banque « Jingles », qui lui impose un crossfade de début de 2 secondes
		Quand la fenêtre de l'interface s'ouvre
		Et ce sonore est choisi pour l'entrant de l'onglet Enchaînements
		Alors l'entrant propose « Réglages du sonore », « Réglages de la banque « Jingles » », « Réglages par défaut »

	Scénario: La fiche d'un sonore s'ouvre depuis sa piste
		https://github.com/dascritch/machincast/issues/1283
		Étant donné que le plugin « crossfades » est activé
		Et le fichier « sain.flac » en base
		Quand la fenêtre de l'interface s'ouvre
		Et ce sonore est choisi pour l'entrant de l'onglet Enchaînements
		Et la fiche de l'entrant est demandée
		Alors l'onglet « Sonore : sain.flac », unique, est au premier plan

	Plan du scénario: Enregistré, un réglage se joue à l'antenne comme l'onglet l'a montré
		https://github.com/dascritch/machincast/issues/1283
		Étant donné que le plugin « crossfades » est activé
		Et le fichier « sain.flac » en base
		Et ce sonore dure 60 secondes, dont 0,347 seconde de silence détecté à la fin
		Quand la fenêtre de l'interface s'ouvre
		Et ce sonore est choisi pour le sortant de l'onglet Enchaînements
		Et ses réglages changent : lecture <lecture>, silences <silences>, position <position>, fondu <fondu>
		Et ils sont enregistrés pour ce sonore
		Alors Machin player coupe la lecture et place le fondu là où la piste les montrait

		Exemples:
			| lecture    | silences | position     | fondu     |
			| inchangée  | retirés  | inchangée    | inchangé  |
			| inchangée  | retirés  | se termine   | inchangé  |
			| inchangée  | joués    | est en cours | 2         |
			| à 57,25 s  | retirés  | inchangée    | inchangé  |
			| à 57,25 s  | retirés  | est en cours | 4         |
			| à 57,25 s  | joués    | commence     | 1,5       |

	Scénario: Un crossfade par défaut se change sans administrateur ni redémarrage, et la diffusion le prend en marche
		Étant donné que le plugin « crossfades » est activé
		Quand la fenêtre de l'interface s'ouvre
		Et un crossfade de début de 4 secondes, qui recule « toujours », est enregistré par défaut depuis l'onglet Enchaînements
		Alors le fichier de configuration donne ce crossfade de 4 secondes, qui recule « always », et garde le reste
		Et Machin player a reçu la demande de ce crossfade de 4 secondes, qui recule « always »
		Et aucun administrateur n'est demandé, et systemctl n'est pas appelé

	# ─── Depuis l'onglet Antenne (https://github.com/dascritch/machincast/issues/1288) ───

	Scénario: « ⌤ crossfade » essaie le sonore en cours et le prochain, avec ce qui les fait jouer
		Étant donné que le plugin « crossfades » est activé
		Et les fichiers « Ouverture », « Refrain » et « Final » en base, de 60 secondes
		Et la banque « Jingles », qui impose à « Refrain » un crossfade de début de 2 secondes
		Quand la fenêtre de l'interface s'ouvre
		Et l'antenne joue « Ouverture », puis « Refrain » par la banque « Jingles »
		Et le bouton « ⌤ crossfade » du bloc « Antenne » est cliqué
		Alors l'onglet « Enchaînements », unique, est au premier plan
		Et le sortant est « Ouverture » avec « Réglages du sonore »
		Et l'entrant est « Refrain » avec « Réglages de la banque « Jingles » »

	Scénario: L'onglet déjà ouvert prend ces deux sonores
		Étant donné que le plugin « crossfades » est activé
		Et les fichiers « Ouverture », « Refrain » et « Final » en base, de 60 secondes
		Quand la fenêtre de l'interface s'ouvre
		Et l'onglet Enchaînements s'ouvre
		Et l'antenne joue « Final », puis « Ouverture »
		Et le bouton « ⌤ crossfade » du bloc « Antenne » est cliqué
		Alors l'onglet « Enchaînements », unique, est au premier plan
		Et le sortant est « Final » avec « Réglages du sonore »
		Et l'entrant est « Ouverture » avec « Réglages du sonore »

	Plan du scénario: Chaque ligne du tableau des sonores essaie son sonore après celui de la ligne d'en dessous
		Le tableau va du plus lointain à venir, en haut, au plus ancien, en bas.

		Étant donné que le plugin « crossfades » est activé
		Et les fichiers « Ouverture », « Refrain » et « Final » en base, de 60 secondes
		Et la banque « Jingles », qui impose à « Refrain » un crossfade de début de 2 secondes
		Quand la fenêtre de l'interface s'ouvre
		Et l'antenne, après « Ouverture » déjà passé, prévoit « Refrain » par la banque « Jingles », puis « Final »
		Et « ⌤ crossfade » est choisi au clic droit sur la ligne de « <ligne> »
		Alors le sortant est « <sortant> » avec « <réglages du sortant> »
		Et l'entrant est « <ligne> » avec « <réglages de l'entrant> »

		Exemples:
			| ligne   | sortant   | réglages du sortant               | réglages de l'entrant             |
			| Final   | Refrain   | Réglages de la banque « Jingles » | Réglages du sonore                |
			| Refrain | Ouverture | Réglages du sonore                | Réglages de la banque « Jingles » |

	Scénario: Ce qui ne s'essaie pas est grisé, et dit pourquoi
		Étant donné que le plugin « crossfades » est activé
		Et les fichiers « Ouverture », « Refrain » et « Final » en base, de 60 secondes
		Quand la fenêtre de l'interface s'ouvre
		Alors le bouton « ⌤ crossfade » du bloc « Antenne » est grisé : « Il faut deux sonores de la base »
		Quand l'antenne joue « Ouverture », puis un stream
		Alors le bouton « ⌤ crossfade » du bloc « Antenne » est grisé : « Un stream ne s'essaie pas »
		Quand l'antenne, après « Ouverture » déjà passé, prévoit « Refrain » puis « Final »
		Alors « ⌤ crossfade » est grisé au clic droit sur la ligne de « Ouverture » : « Il faut deux sonores de la base »

	Scénario: Un VU-mètre indisponible laisse « ⌤ crossfade » actif
		Étant donné que le plugin « crossfades » est activé
		Et les fichiers « Ouverture », « Refrain » et « Final » en base, de 60 secondes
		Quand la fenêtre de l'interface s'ouvre
		Et l'antenne joue « Ouverture », puis « Refrain »
		Et le VU-mètre de l'antenne est indisponible
		Alors le VU-mètre est grisé, et le bouton « ⌤ crossfade » du bloc « Antenne » reste actif

	Scénario: Sans le plugin, l'onglet Antenne n'offre pas « ⌤ crossfade »
		Étant donné les fichiers « Ouverture », « Refrain » et « Final » en base, de 60 secondes
		Quand la fenêtre de l'interface s'ouvre
		Et l'antenne, après « Ouverture » déjà passé, prévoit « Refrain » puis « Final »
		Alors ni le bloc « Antenne », ni le clic droit sur la ligne de « Final » n'offrent « ⌤ crossfade »

	# ─── Depuis la fiche d'un sonore (https://github.com/dascritch/machincast/issues/1304) ───

	Scénario: « ⌤ crossfade » de la fiche essaie son sonore, qui sort et qui entre
		Étant donné que le plugin « crossfades » est activé
		Et les fichiers « Ouverture », « Refrain » et « Final » en base, de 60 secondes
		Et la banque « Jingles », qui impose à « Refrain » un crossfade de début de 2 secondes
		Quand la fenêtre de l'interface s'ouvre
		Et la fiche du sonore « Refrain » s'ouvre
		Et le bouton « ⌤ crossfade » de la fiche est cliqué
		Alors l'onglet « Enchaînements », unique, est au premier plan
		Et le sortant est « Refrain » avec « Réglages du sonore »
		Et l'entrant est « Refrain » avec « Réglages du sonore »

	Scénario: Une fiche modifiée s'enregistre ou s'annule d'abord : l'onglet lit la base
		Étant donné que le plugin « crossfades » est activé
		Et les fichiers « Ouverture », « Refrain » et « Final » en base, de 60 secondes
		Quand la fenêtre de l'interface s'ouvre
		Et la fiche du sonore « Refrain » s'ouvre
		Et le titre de la fiche devient « Refrain, bis »
		Alors le bouton « ⌤ crossfade » de la fiche est grisé : « Enregistrer ou annuler d'abord les modifications de la fiche. »
		Quand les modifications de la fiche sont annulées
		Alors le bouton « ⌤ crossfade » de la fiche est actif

	Scénario: Un stream ne s'essaie pas depuis sa fiche
		Étant donné que le plugin « crossfades » est activé
		Et un stream en base
		Quand la fenêtre de l'interface s'ouvre
		Et la fiche du stream s'ouvre
		Alors le bouton « ⌤ crossfade » de la fiche est grisé : « Un stream ne s'essaie pas »

	Scénario: Un nouveau stream ne s'essaie pas non plus
		Étant donné que le plugin « crossfades » est activé
		Quand la fenêtre de l'interface s'ouvre
		Et la fiche d'un nouveau stream s'ouvre
		Alors le bouton « ⌤ crossfade » de la fiche est grisé : « Un stream ne s'essaie pas »

	Scénario: Sans le plugin, la fiche n'offre pas « ⌤ crossfade »
		Étant donné les fichiers « Ouverture », « Refrain » et « Final » en base, de 60 secondes
		Quand la fenêtre de l'interface s'ouvre
		Et la fiche du sonore « Refrain » s'ouvre
		Alors la fiche n'offre pas « ⌤ crossfade »
