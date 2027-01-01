# language: fr
Fonctionnalité: Les étiquettes dans la fiche d'un sonore
	https://github.com/dascritch/machincast/issues/1096 : le plugin dans Machin interface et Machin indexer, sur la base de test. Les règles de
	l'encart et de sa saisie sont dans tag_rules.feature.

	Contexte:
		Étant donné un sonore en base

	Scénario: Sans le plugin, la fiche ne montre rien des étiquettes
		Quand j'ouvre sa fiche
		Alors elle n'a pas d'encart « Étiquettes »

	Plan du Scénario: Le plugin s'accroche à Machin interface et à Machin indexer
		Quand le plugin s'enregistre dans « <binaire> »
		Alors il s'abonne à <points>

		Exemples:
			| binaire          | points                                               |
			| Machin_interface | « interface.sound_card », « interface.context_menu », « interface.plugin_window », « interface.sound_criteria » |
			| Machin_indexer   | « indexer.sound_detailed »                           |
			| Machin_player    | rien                                                 |

	Scénario: Les étiquettes s'enregistrent avec la fiche, le type et l'étiquette nouveaux compris
		Étant donné le plugin des étiquettes, chargé dans Machin interface
		Quand j'ouvre sa fiche
		Alors l'encart « Étiquettes » est déplié, sous l'encart « Métadonnées »
		Quand j'ajoute la nouvelle étiquette « festif », de type « Ambiance »
		Et j'enregistre la fiche
		Alors le sonore porte en base « Ambiance : festif »

	Scénario: Machin indexer pose en étiquette le genre du fichier qu'il vient de lire
		Étant donné le plugin des étiquettes, chargé dans Machin indexer
		Et l'option du genre des fichiers, cochée en base
		Quand Machin indexer dit avoir lu ce fichier, de genre « Classique »
		Alors le sonore porte en base « Genre : Classique »

	Scénario: Une fiche abandonnée ne laisse ni étiquette, ni type
		Étant donné le plugin des étiquettes, chargé dans Machin interface
		Quand j'ouvre sa fiche
		Et j'ajoute la nouvelle étiquette « festif », de type « Ambiance »
		Et j'annule les modifications de la fiche
		Alors la base n'a ni étiquette, ni type
		Et l'encart « Étiquettes » n'en montre aucune

	Scénario: Un nom tapé mais pas ajouté se signale en haut de la fiche, et rien ne s'enregistre
		Étant donné le plugin des étiquettes, chargé dans Machin interface
		Quand j'ouvre sa fiche
		Et j'ajoute la nouvelle étiquette « festif », de type « Ambiance »
		Et je tape « planant » dans la saisie des étiquettes
		Alors la fiche ne s'enregistre pas, et dit « L'étiquette « planant » n'est pas ajoutée »
		Et la base n'a ni étiquette, ni type

	Scénario: Les étiquettes d'un sonore supprimé se lisent, et ne changent plus
		Étant donné le plugin des étiquettes, chargé dans Machin interface
		Et le sonore porte « Ambiance : festif », et il est supprimé
		Quand j'ouvre sa fiche
		Alors l'encart « Étiquettes » montre « Ambiance : festif »
		Et ni la saisie, ni le retrait d'une étiquette ne répondent
		Quand la fiche se relit, puis le sonore est restauré
		Alors la saisie et le retrait d'une étiquette répondent
