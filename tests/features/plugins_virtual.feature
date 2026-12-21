# language: fr
Fonctionnalité: Les plugins virtuels
	https://github.com/dascritch/machincast/issues/374 : un plugin virtuel est une fonction du cœur que le technicien
	active ou masque. Son manifest dit « virtual » : vrai ; il n'a ni src/ ni register. Le cœur lit son état avant
	d'offrir la fonction, et la masque dans l'interface s'il n'est pas activé.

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
