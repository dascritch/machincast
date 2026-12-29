# language: fr
Fonctionnalité: Actions sur une sélection, sans base de données
	En tant que programmateur de l'antenne,
	je veux que la barre d'état dise ce qui a réellement changé,
	afin de ne pas croire actif un sonore que l'indexeur a écarté.

	https://github.com/dascritch/machincast/issues/1159. Les actions sur une sélection (machincast.interface.groups) et
	l'ajout de fichiers (machincast.interface.adding) lisent et écrivent la base par leurs ports : ces scénarios leur en
	donnent les doublures. Dans la fenêtre et sur la base de test, ils sont dans selection_multiple.feature et
	adding_files.feature.

	Contexte:
		Étant donné en mémoire, les sonores « Neige » désactivé, « Pluie » actif, « Vent » défectueux, et « Soleil » désactivé jusqu'à demain
		Et en mémoire, les banques « Titres », de « Neige », et « Jingles », vide

	Scénario: Activer compte les sonores qui le deviennent, et ceux laissés de côté
		Quand j'active en mémoire « Neige », « Pluie », « Vent »
		Alors l'action annonce « 1 sonore activé. 1 sonore défectueux laissé de côté : seule une vérification complète réussie de son fichier le rend actif. »
		Et l'action demande de revérifier « Neige »

	Scénario: Un sonore laissé en attente ne compte pas parmi les activés, mais se revérifie aussi
		Quand j'active en mémoire « Neige », « Soleil », en laissant attendre « Soleil »
		Alors l'action annonce « 1 sonore activé. »
		Et l'action demande de revérifier « Neige », « Soleil »
		Et « Soleil » est « scheduled » pour l'action

	Scénario: Désactiver ne compte que ceux qui changent
		Quand je fais en mémoire l'action « desactiver » sur « Neige », « Pluie »
		Alors l'action annonce « 1 sonore désactivé. »

	Scénario: Un sonore déjà dans une banque n'y est pas ajouté, ni compté
		Quand je fais en mémoire l'action « ajouter » sur « Neige », vers « Titres », « Jingles »
		Alors l'action annonce « 1 sonore ajouté à 1 banque. »

	Scénario: Retirer dit combien de banques ont changé
		Quand je fais en mémoire l'action « retirer » sur « Neige », « Pluie », vers « Titres », « Jingles »
		Alors l'action annonce « 1 sonore retiré de 1 banque. »

	Scénario: Des fichiers ajoutés deviennent des sonores, une fois chacun
		Étant donné en mémoire, le fichier « neige.flac » déjà en base
		Quand j'ajoute en mémoire les fichiers « vague.flac », « neige.flac », « vague.flac », « pochette.txt »
		Alors l'ajout annonce « 1 fichier ajouté, en cours de vérification. Déjà en base : neige.flac. Ignorés, ce ne sont pas des fichiers sonores : pochette.txt. »
		Et l'ajout a créé en mémoire « vague.flac »
