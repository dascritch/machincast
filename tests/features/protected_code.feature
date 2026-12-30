# language: fr
Fonctionnalité: Le code de MachinCast dit pourquoi il supprime, renomme ou remplace un fichier
	En tant que responsable des archives sonores de la radio,
	je veux qu'aucune suppression de fichier n'entre dans le code sans dire que ce fichier est créé par MachinCast,
	afin qu'une erreur de programmation ne fasse perdre aucun enregistrement.

	https://github.com/dascritch/machincast/issues/96. Chaque PR joue ces scénarios, qui ne font que lire le code
	(https://github.com/dascritch/machincast/issues/1270).

	Scénario: Le code ne supprime, ne renomme ni ne remplace aucun fichier sans dire qu'il est créé par MachinCast
		Alors chaque suppression, renommage ou remplacement de fichier de src, bin et install.sh porte la justification « fichier de MachinCast : »

	Plan du scénario: Le garde-fou repère une suppression de fichier sans justification
		Étant donné le code « <code> »
		Alors le garde-fou <verdict> ce code

		Exemples:
			| code                                                              | verdict  |
			| chemin.unlink()                                                   | refuse   |
			| os.remove(chemin)                                                 | refuse   |
			| shutil.rmtree(repertoire)                                         | refuse   |
			| os.replace(source, chemin)                                        | refuse   |
			| chemin.rename(cible)                                              | refuse   |
			| rm -rf "${REPERTOIRE}"                                            | refuse   |
			| mv "${A}" "${B}"                                                  | refuse   |
			| chemin.unlink()  # fichier de MachinCast : socket d'état          | accepte  |
			| texte.replace("a", "b")                                           | accepte  |
			| cle.replace(paire.cle)                                            | refuse   |
			| cle.replace(paire.cle)  # fichier de MachinCast : la clé générée  | accepte  |
			| instant.replace(tzinfo=UTC)                                       | accepte  |
