# language: fr
Fonctionnalité: Les plugins virtuels
	https://github.com/dascritch/machincast/issues/374 : un plugin virtuel est une fonction du cœur que le technicien
	active ou masque. Son manifest dit « virtual » : vrai ; il n'a ni src/ ni register. Le cœur lit son état avant
	d'offrir la fonction. S'il a des entrées en base, il ne peut pas être désactivé, et il est activé d'office à la
	migration du schéma.

	Scénario: Un plugin virtuel activé est chargé sans code
		Étant donné le plugin virtuel « feed », pour « Machin_interface »
		Et les plugins activés « feed »
		Quand « Machin_interface » charge ses plugins
		Alors les plugins virtuels chargés sont « feed »
		Et la fonction « feed » est offerte

	Scénario: Un plugin virtuel non activé masque la fonction
		Étant donné le plugin virtuel « feed », pour « Machin_interface »
		Quand « Machin_interface » charge ses plugins
		Alors aucun plugin n'est chargé
		Et la fonction « feed » n'est pas offerte

	Scénario: Un plugin virtuel avec des entrées en base ne peut pas être désactivé
		Étant donné le plugin virtuel « feed », pour « Machin_interface »
		Et 2 entrées en base pour « feed »
		Alors « feed » est verrouillé parce que « entrées qui l'utilisent : 2 ; il ne peut pas être désactivé »

	Scénario: Un plugin virtuel sans entrée peut être désactivé
		Étant donné le plugin virtuel « feed », pour « Machin_interface »
		Et 0 entrées en base pour « feed »
		Alors « feed » n'est pas verrouillé

	Scénario: La migration active le plugin virtuel dont des entrées existent, sans toucher au reste du fichier
		Étant donné le plugin virtuel « feed », pour « Machin_interface »
		Et le plugin virtuel « simulation », pour « Machin_interface »
		Et 3 entrées en base pour « feed »
		Et un fichier de configuration avec un commentaire
		Quand la migration active les plugins virtuels utilisés
		Alors « feed » est ajouté à [plugins] enabled
		Et « simulation » n'est pas activé
		Et le commentaire du fichier est resté
		Et le journal dit « plugins activés, des entrées les utilisent : feed »

	Scénario: La migration n'écrit rien quand aucun plugin virtuel n'est utilisé
		Étant donné le plugin virtuel « feed », pour « Machin_interface »
		Et un fichier de configuration avec un commentaire
		Quand la migration active les plugins virtuels utilisés
		Alors aucun plugin n'est ajouté à [plugins] enabled
