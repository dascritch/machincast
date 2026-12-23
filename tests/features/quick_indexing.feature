# language: fr
Fonctionnalité: Indexation rapide
	En tant qu'administrateur,
	je veux un mode d'indexation rapide,
	afin de ne pas lancer d'opérations trop longues.

	Un nouveau fichier est enregistré à l'état « aperçu », sans être décodé. L'indexation rapide, par défaut,
	ne décode que les sonores en aperçu ; l'audit complet décode tous les sonores.

	Plan du scénario: L'indexation rapide décode les sonores en aperçu et les fait sortir de l'aperçu
		Étant donné un fichier <fichier>
		Et un sonore à l'état « preview » pour ce fichier
		Quand l'indexeur fait une indexation rapide
		Alors le sonore est à l'état « <apres> »

		Exemples:
			| fichier       | apres    |
			| mp3 sain      | active    |
			| mp3 endommagé | corrupt   |
			| introuvable   | missing |

	Scénario: Un sonore en aperçu reçoit sa durée et ses tags à l'indexation rapide
		Étant donné un fichier flac tagué
		Et un sonore à l'état « preview » pour ce fichier
		Quand l'indexeur fait une indexation rapide
		Alors le sonore est à l'état « active »
		Et sa durée en base est de 1 seconde à 0,05 seconde près
		Et en base, l'artiste est « Les Gaufres Électriques » et le titre « Café à minuit »

	Plan du scénario: L'indexation rapide ne décode pas les sonores qui ne sont pas en aperçu
		Étant donné un fichier <fichier>
		Et un sonore à l'état « <avant> » pour ce fichier
		Quand l'indexeur fait une indexation rapide
		Alors le sonore est à l'état « <avant> »
		Et le sonore n'a pas de durée en base
		Et rien n'est signalé sur la sortie d'erreur

		Exemples:
			| fichier       | avant     |
			| mp3 sain      | active     |
			| mp3 endommagé | active     |
			| mp3 sain      | corrupt    |
			| mp3 endommagé | disabled |

	Plan du scénario: L'indexation rapide repère quand même les fichiers disparus
		Étant donné un fichier introuvable
		Et un sonore à l'état « <avant> » pour ce fichier
		Quand l'indexeur fait une indexation rapide
		Alors le sonore est à l'état « <apres> »
		Et la sortie d'erreur signale ce fichier comme « introuvable », avec « <consequence> »

		Exemples:
			| avant     | apres     | consequence             |
			| active     | missing  | sonore passé introuvable |
			| corrupt    | missing  | sonore passé introuvable |
			| scheduled  | missing  | sonore passé introuvable |
			| disabled | disabled | état désactivé conservé |
			| expired    | expired    | état expiré conservé    |

	Scénario: Un sonore introuvable dont le fichier revient, inchangé, redevient actif à l'indexation rapide
		https://github.com/dascritch/machincast/issues/563 : comme un sonore erroné, l'indexeur rétablit ce qu'il a
		lui-même déclaré. Le fichier revenu a gardé sa date et sa taille : il est quand même décodé.
		Étant donné un fichier mp3 sain
		Et un sonore à l'état « active » pour ce fichier
		Et l'indexeur a fait une indexation rapide
		Et ce fichier mis de côté
		Et l'indexeur a fait une indexation rapide
		Et ce fichier remis en place
		Quand l'indexeur fait une indexation rapide
		Alors le sonore est à l'état « active »
		Et le bilan indique « indexation rapide : 0 nouveau sonore, 0 rattachement, 0 retrait ; 1 sonore vérifié ; 0 erroné, 0 non supporté, 0 supprimé, 1 rétabli, 0 sorti d'aperçu »

	Scénario: Un sonore programmé dont le fichier disparaît, puis revient avant sa date, redevient programmé
		https://github.com/dascritch/machincast/issues/962 : il compte parmi les rétablis, comme un sonore redevenu actif.

		Étant donné l'horloge de l'indexeur au « 2026-10-21 09:00 »
		Et un fichier mp3 sain
		Et un sonore à l'état « scheduled » pour ce fichier, diffusable à partir du « 2026-11-02 08:00 »
		Et ce fichier mis de côté
		Quand l'indexeur fait une indexation rapide
		Alors le sonore est à l'état « missing »
		Étant donné ce fichier remis en place
		Quand l'indexeur fait une indexation rapide
		Alors le sonore est à l'état « scheduled »
		Et le bilan indique « indexation rapide : 0 nouveau sonore, 0 rattachement, 0 retrait ; 1 sonore vérifié ; 0 erroné, 0 non supporté, 0 supprimé, 1 rétabli, 0 sorti d'aperçu »

	Scénario: L'audit complet fait aussi sortir les sonores de l'aperçu
		Étant donné un fichier mp3 sain
		Et un sonore à l'état « preview » pour ce fichier
		Quand l'indexeur fait un audit complet
		Alors le sonore est à l'état « active »
		Et le bilan indique « audit complet : 0 nouveau sonore, 0 rattachement, 0 retrait ; 1 sonore vérifié ; 0 erroné, 0 non supporté, 0 supprimé, 0 rétabli, 1 sorti d'aperçu »

	Scénario: Le bilan de l'indexation rapide compte les sonores sortis de l'aperçu et les fichiers disparus
		Étant donné un fichier mp3 sain
		Et un sonore à l'état « preview » pour ce fichier
		Et un deuxième fichier wav sain, dont le sonore est à l'état « active »
		Et un troisième sonore, actif, dont le fichier a disparu
		Quand l'indexeur fait une indexation rapide
		Alors le bilan indique « indexation rapide : 0 nouveau sonore, 0 rattachement, 0 retrait ; 1 sonore vérifié ; 0 erroné, 0 non supporté, 1 supprimé, 0 rétabli, 1 sorti d'aperçu »

	Scénario: Machin_indexer propose l'audit complet en option
		Quand je lance "Machin_indexer" avec l'option "--help"
		Alors la sortie mentionne "--full-audit"

	# ─── Fichiers modifiés (https://github.com/dascritch/machincast/issues/10) ─────

	Scénario: L'indexation rapide revérifie un fichier remplacé sous le même nom
		Étant donné un fichier flac sain
		Et un sonore à l'état « preview » pour ce fichier
		Et l'indexeur a fait une indexation rapide
		Et ce fichier remplacé, sous le même nom, par un fichier flac tagué
		Quand l'indexeur fait une indexation rapide
		Alors le sonore est à l'état « active »
		Et en base, l'artiste est « Les Gaufres Électriques » et le titre « Café à minuit »
		Et la date de modification et la taille du fichier sont enregistrées
		Et le bilan indique « indexation rapide : 0 nouveau sonore, 0 rattachement, 0 retrait ; 1 sonore vérifié ; 0 erroné, 0 non supporté, 0 supprimé, 0 rétabli, 0 sorti d'aperçu »

	Scénario: Un fichier dont seule la date de modification a changé est aussi revérifié
		Étant donné un fichier flac sain
		Et un sonore à l'état « preview » pour ce fichier
		Et l'indexeur a fait une indexation rapide
		Et ce fichier touché, sans changer son contenu
		Quand l'indexeur fait une indexation rapide
		Alors la date de modification et la taille du fichier sont enregistrées
		Et le bilan indique « indexation rapide : 0 nouveau sonore, 0 rattachement, 0 retrait ; 1 sonore vérifié ; 0 erroné, 0 non supporté, 0 supprimé, 0 rétabli, 0 sorti d'aperçu »

	Scénario: Un fichier remplacé en gardant sa date de modification est revérifié, sa taille ayant changé
		Étant donné un fichier flac sain
		Et un sonore à l'état « preview » pour ce fichier
		Et l'indexeur a fait une indexation rapide
		Et ce fichier remplacé, sous le même nom, par un fichier flac tagué, en gardant sa date de modification
		Quand l'indexeur fait une indexation rapide
		Alors en base, l'artiste est « Les Gaufres Électriques » et le titre « Café à minuit »

	Scénario: Un fichier déjà vérifié qui disparaît passe supprimé, sans compter comme vérifié
		Étant donné un fichier flac sain
		Et un sonore à l'état « preview » pour ce fichier
		Et l'indexeur a fait une indexation rapide
		Et ce fichier supprimé
		Quand l'indexeur fait une indexation rapide
		Alors le sonore est à l'état « missing »
		Et le bilan indique « indexation rapide : 0 nouveau sonore, 0 rattachement, 0 retrait ; 0 sonore vérifié ; 0 erroné, 0 non supporté, 1 supprimé, 0 rétabli, 0 sorti d'aperçu »
		Et la disparition du fichier du sonore est datée

	Scénario: Un sonore supprimé depuis l'interface n'est plus vérifié
		https://github.com/dascritch/machincast/issues/267

		Étant donné un fichier flac sain
		Et un sonore à l'état « preview » pour ce fichier
		Et le sonore est supprimé depuis l'interface
		Quand l'indexeur fait une indexation rapide
		Alors le sonore est à l'état « preview »
		Et le bilan indique « indexation rapide : 0 nouveau sonore, 0 rattachement, 0 retrait ; 0 sonore vérifié ; 0 erroné, 0 non supporté, 0 supprimé, 0 rétabli, 0 sorti d'aperçu »

	Scénario: Un fichier inchangé depuis sa dernière vérification n'est pas redécodé
		Étant donné un fichier flac sain
		Et un sonore à l'état « preview » pour ce fichier
		Et l'indexeur a fait une indexation rapide
		Quand l'indexeur fait une indexation rapide
		Alors le bilan indique « indexation rapide : 0 nouveau sonore, 0 rattachement, 0 retrait ; 0 sonore vérifié ; 0 erroné, 0 non supporté, 0 supprimé, 0 rétabli, 0 sorti d'aperçu »

	Scénario: Un fichier remplacé par un fichier endommagé est signalé, et son sonore passe erroné
		Étant donné un fichier mp3 sain
		Et un sonore à l'état « preview » pour ce fichier
		Et l'indexeur a fait une indexation rapide
		Et ce fichier remplacé, sous le même nom, par un fichier mp3 endommagé
		Quand l'indexeur fait une indexation rapide
		Alors le sonore est à l'état « corrupt »
		Et la sortie d'erreur signale ce fichier comme « endommagé », avec « sonore passé erroné »

	Plan du scénario: Un fichier remplacé garde les champs saisis à la main, et l'état que l'indexeur ne change pas
		Étant donné un fichier flac sain
		Et un sonore à l'état « preview » pour ce fichier, dont le titre a été saisi à la main « Rediffusion du matin »
		Et l'indexeur a fait une indexation rapide
		Et le sonore est passé à l'état « <etat> »
		Et ce fichier remplacé, sous le même nom, par un fichier flac tagué
		Quand l'indexeur fait une indexation rapide
		Alors le sonore est à l'état « <etat> »
		Et en base, l'artiste est « Les Gaufres Électriques » et le titre « Rediffusion du matin »

		Exemples:
			| etat      |
			| active     |
			| disabled |
			| expired    |

	# ─── Date de vérification (https://github.com/dascritch/machincast/issues/125) ─────

	Scénario: Un sonore vérifié en entier reçoit la date de sa vérification
		Étant donné un fichier flac sain
		Et un sonore à l'état « preview » pour ce fichier
		Quand l'indexeur fait une indexation rapide
		Alors la date de vérification complète du sonore est celle de l'indexation

	Scénario: Un sonore dont seule la présence est contrôlée garde sa date de vérification
		Étant donné un fichier flac sain
		Et un sonore à l'état « active » pour ce fichier
		Quand l'indexeur fait une indexation rapide
		Alors le sonore n'a pas de date de vérification complète

	Scénario: Un fichier disparu garde la date de sa dernière vérification
		Étant donné un fichier flac sain
		Et un sonore à l'état « preview » pour ce fichier
		Et l'indexeur a fait une indexation rapide
		Et ce fichier supprimé
		Quand l'indexeur fait un audit complet
		Alors le sonore est à l'état « missing »
		Et la date de vérification complète du sonore est celle de l'indexation précédente

