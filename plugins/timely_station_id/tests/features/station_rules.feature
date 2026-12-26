# language: fr
Fonctionnalité: Les règles du station ID régulier, sans base
	En tant que responsable d'antenne,
	je veux régler l'écart entre deux station ID, et choisir les événements qui l'ont,
	afin de répondre à nos obligations légales.

	https://github.com/dascritch/machincast/issues/921 : la règle, la case de la fiche d'un événement et la fenêtre du
	plugin, sur des banques en mémoire et un fichier de configuration à part. timely_station_id.feature les montre dans
	MachinCast, sur la base de test, et à l'antenne.

	Contexte:
		Étant donné les banques en mémoire « Station ID », « Saison »

	# ─── La règle ──────────────────────────────────────────

	Plan du scénario: Avant le morceau qui ferait dépasser le maximum, au plus tôt après le minimum, ou après le maximum
		Étant donné les réglages : minimum 12, maximum 18, placement « <placement> »
		Alors depuis le dernier station ID <écart>, un morceau de <durée> <décision>

		Exemples:
			| placement | écart                   | durée      | décision                |
			| before    | inconnu                 | 5 minutes  | passe après un station ID |
			| before    | 10 minutes              | 13 minutes | passe tel quel          |
			| before    | 13 minutes              | 4 minutes  | passe tel quel          |
			| before    | 17 minutes              | 13 minutes | passe après un station ID |
			| before    | 18 minutes              | 1 minutes  | passe après un station ID |
			| before    | 13 minutes              | stream     | passe tel quel          |
			| after     | 17 minutes              | 13 minutes | passe tel quel          |
			| after     | 18 minutes              | 1 minutes  | passe après un station ID |

	Plan du scénario: Des réglages invalides sont refusés
		Alors les réglages <réglages> sont refusés : « <raison> »

		Exemples:
			| réglages                                   | raison                                                                   |
			| sans banque                                | la banque des station ID manque : bank = "…"                             |
			| minimum 20, maximum 15                     | minimum et maximum sont des minutes, le minimum pas au-dessus du maximum |
			| minimum 0, maximum 15                      | minimum et maximum sont des minutes, le minimum pas au-dessus du maximum |
			| placement « pendant »                      | placement vaut « before » ou « after »                                   |
			| watched « Saison » sans liste              | watched est une liste de noms de banques                                 |

	# ─── La case de la fiche ───────────────────────────────

	Scénario: Cocher la case donne le station ID régulier à l'événement ; la décocher le retire
		Étant donné les réglages : minimum 12, maximum 18, placement « before »
		Quand la case d'un événement s'ouvre
		Alors elle n'est pas cochée
		Et l'infobulle de la case est « Un station ID de la banque « Station ID », toutes les 12 à 18 minutes, quelle que soit la durée des morceaux »
		Quand je coche la case, et l'enregistre
		Et la case d'un événement s'ouvre
		Alors elle est cochée, sans modifier la fiche
		Quand je décoche la case, et l'enregistre
		Et la case d'un événement s'ouvre
		Alors elle n'est pas cochée

	Scénario: Cocher la case modifie la fiche
		Quand la case d'un événement s'ouvre
		Et je coche la case
		Alors la case dit que la fiche est modifiée

	Scénario: Sans réglages, l'infobulle de la case renvoie à la fenêtre du plugin
		Étant donné aucun réglage
		Quand la case d'un événement s'ouvre
		Alors l'infobulle de la case est « Un station ID à intervalles réguliers, une fois réglé dans sa fenêtre, menu « Plugins » »

	# ─── La fenêtre du plugin ──────────────────────────────

	Scénario: La fenêtre montre les banques, et les réglages en vigueur
		Étant donné les réglages : minimum 12, maximum 18, placement « after », autres identifiants de la station « Saison »
		Quand j'ouvre la fenêtre du plugin
		Alors la banque des station ID est « Station ID », parmi « — choisir une banque — », « Saison », « Station ID »
		Et les autres identifiants de la station cochés sont « Saison »
		Et ils s'intitulent « Autres identifiants de la station »
		Et l'écart va de 12 à 18 minutes, placement « Après le maximum, sans avancer aucun morceau »

	Scénario: Sans réglages, la fenêtre propose ceux par défaut, et demande la banque
		Étant donné aucun réglage
		Quand j'ouvre la fenêtre du plugin
		Alors la banque des station ID est « — choisir une banque — », parmi « — choisir une banque — », « Saison », « Station ID »
		Et l'écart va de 12 à 18 minutes, placement « Avant le morceau qui ferait dépasser le maximum, une fois le minimum passé »
		Quand je règle l'écart de 12 à 20 minutes
		Et j'enregistre les réglages du plugin
		Alors le message de la fenêtre dit « la banque des station ID manque : bank = "…" »
		Et le fichier de configuration est inchangé

	Scénario: « Enregistrer » est grisé tant qu'un réglage n'a pas changé, et le redevient une fois enregistré
		https://github.com/dascritch/machincast/issues/959
		Étant donné les réglages : minimum 12, maximum 18, placement « after », autres identifiants de la station « Saison »
		Quand j'ouvre la fenêtre du plugin
		Alors le bouton « Enregistrer » de la fenêtre est grisé
		Quand je règle l'écart de 10 à 20 minutes
		Alors le bouton « Enregistrer » de la fenêtre est disponible
		Quand j'enregistre les réglages du plugin
		Alors le bouton « Enregistrer » de la fenêtre est grisé

	Scénario: Un minimum au-dessus du maximum est refusé, et rien n'est écrit
		Étant donné les réglages : minimum 12, maximum 18, placement « before »
		Quand j'ouvre la fenêtre du plugin
		Et je règle l'écart de 25 à 20 minutes
		Et j'enregistre les réglages du plugin
		Alors le message de la fenêtre dit « minimum et maximum sont des minutes, le minimum pas au-dessus du maximum »
		Et le fichier de configuration est inchangé

	Scénario: Une banque réglée mais introuvable reste proposée, pour se voir et se changer
		Étant donné les réglages : minimum 12, maximum 18, placement « before », banque « Ancienne »
		Quand j'ouvre la fenêtre du plugin
		Alors la banque des station ID est « Ancienne », parmi « — choisir une banque — », « Saison », « Station ID », « Ancienne »

	Scénario: Sans base, la fenêtre le dit, et garde les banques réglées
		Étant donné les réglages : minimum 12, maximum 18, placement « before », autres identifiants de la station « Saison »
		Quand j'ouvre la fenêtre du plugin, sans base
		Alors le message de la fenêtre dit « Les banques ne peuvent être lues : connexion refusée »
		Et la banque des station ID est « Station ID », parmi « — choisir une banque — », « Station ID », « Saison »
		Et les autres identifiants de la station cochés sont « Saison »
