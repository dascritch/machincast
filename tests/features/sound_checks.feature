# language: fr
Fonctionnalité: Vérifications demandées depuis l'interface, sans base de données ni décodeur
	En tant que programmateur,
	je veux que mes fichiers soient vérifiés pendant que je continue, et savoir ce qu'il en est,
	afin de ne pas attendre devant une fenêtre bloquée.

	https://github.com/dascritch/machincast/issues/1159. Les deux vérifications passent par un port, machincast.interface.sound_checks_repository :
	ces scénarios leur en donnent la doublure. Leur suite, avec de vrais fichiers, dans la fenêtre de l'interface et sur
	la base de test, est dans adding_files.feature et sound_card_panels.feature.

	Contexte:
		Étant donné les sonores à vérifier :
			| id | artist | title | location        | found       |
			| 1  | Les Gaufres | Neige | /srv/neige.flac | active      |
			| 2  |        |       | /srv/note.flac  | unsupported |

	Scénario: Les vérifications demandées passent l'une après l'autre, chacune annoncée
		Quand je demande la vérification des sonores 1 et 2
		Et je demande la vérification du sonore 1
		Alors les vérifications annoncent « Vérification terminée : Les Gaufres – Neige, actif ; note.flac, non supporté. », « Vérification terminée : Les Gaufres – Neige, actif. »
		Et les sonores relus sont 1, 2, 1

	Scénario: Une vérification impossible donne sa raison, et la suivante passe quand même
		Étant donné la vérification impossible : « aucun décodeur pour ce format »
		Quand je demande la vérification du sonore 1
		Alors les vérifications annoncent « Vérification impossible : aucun décodeur pour ce format ; la prochaine indexation vérifiera ces fichiers. »
		Quand la vérification redevient possible
		Et je demande la vérification du sonore 1
		Alors les vérifications annoncent aussi « Vérification terminée : Les Gaufres – Neige, actif. »

	Scénario: Arrêtées, les vérifications ne relisent plus rien et n'annoncent rien
		Étant donné une vérification retenue
		Quand je demande la vérification du sonore 1
		Et je demande la vérification du sonore 2
		Et les vérifications sont arrêtées
		Alors aucun sonore n'est relu, et rien n'est annoncé

	Scénario: Un sonore déjà audité n'est pas relu, sauf si je le redemande
		Quand je demande l'audit du sonore 1
		Alors l'audit du sonore 1 annonce « Vérification terminée : Les Gaufres – Neige, actif. »
		Quand je demande l'audit du sonore 1
		Alors l'audit du sonore 1 annonce « Déjà audité au seuil de -40 dB, fichier inchangé : Les Gaufres – Neige, actif. »
		Quand je redemande l'audit du sonore 1
		Alors l'audit du sonore 1 annonce « Vérification terminée : Les Gaufres – Neige, actif. »
		Et les sonores relus sont 1, 1

	Scénario: L'audit d'un sonore supprimé entre-temps le dit
		Quand je demande l'audit du sonore 3
		Alors l'audit du sonore 3 annonce « Vérification impossible : le sonore n'est plus en base. »
