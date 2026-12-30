# language: fr
Fonctionnalité: Les DTO de l'API v1 traduisent les objets des ports
	En tant que auteur d'un outil extérieur,
	je veux que chaque réponse de /api/v1 ait une forme déclarée champ par champ,
	afin qu'une migration de la base ne change pas l'API à mon insu.

	https://github.com/dascritch/machincast/issues/1176. Le mapping se joue sans PostgreSQL, sur les objets
	typés des ports ; l'API construite sur les doublures compare ses réponses sérialisées au schéma OpenAPI.

	Scénario: La fiche d'un sonore laisse les champs techniques et garde « location »
		Étant donné une fiche de sonore du port catalogue
		Quand je traduis la fiche en DTO
		Alors les clés du DTO sont « id », « type », « location », « stream_url », « feed_id », « fallback_event_id », « artist », « title », « music_metadata », « crossfade_start », « crossfade_end », « max_plays », « state », « hide_metadata », « duration », « broadcast_start », « broadcast_end », « modified_at », « mime_type », « deleted_at », « missing_at »
		Et le DTO dit « location » « /srv/musique/cafe.flac »
		Et le DTO ne dit ni « properties » ni « indexed_at » ni « checked_at » ni « file_modified_at » ni « file_size » ni « detected_start » ni « detected_end » ni « silence_detection » ni « audit_requested » ni « audited_at » ni « audit_threshold »

	Scénario: Le résumé d'un sonore dans la liste garde les champs de la liste
		Étant donné un résumé de sonore du port catalogue
		Quand je traduis le résumé en DTO
		Alors les clés du DTO sont « id », « type », « artist », « title », « location », « stream_url », « state », « duration », « modified_at »
		Et le DTO dit « title » « Café à minuit »

	Scénario: La fiche d'une banque laisse « properties » et garde ses sonores et ses répertoires
		Étant donné une fiche de banque du port catalogue
		Quand je traduis la fiche de banque en DTO
		Alors les clés du DTO sont « id », « internal_name », « public_name », « mode », « hide_metadata », « no_repeat », « modified_at », « crossfade_start_rule », « crossfade_start », « crossfade_end_rule », « crossfade_end », « min_duration », « max_duration », « silence_detection », « deleted_at », « items », « directories »
		Et le DTO ne dit ni « properties »
		Et le premier élément du DTO dit « name » « Les Gaufres – Café à minuit »
		Et le premier répertoire du DTO dit « directory » « /srv/musique »

	Scénario: La fiche d'une séquence laisse « properties » et garde ses éléments
		Étant donné une fiche de séquence du port catalogue
		Quand je traduis la fiche de séquence en DTO
		Alors les clés du DTO sont « id », « internal_name », « public_name », « hide_metadata », « modified_at », « deleted_at », « items »
		Et le DTO ne dit ni « properties »
		Et le premier élément du DTO dit « name » « Café à minuit »

	Scénario: La fiche d'un événement laisse « properties » et garde ses secours
		Étant donné une fiche d'événement du port catalogue
		Quand je traduis la fiche d'événement en DTO
		Alors les clés du DTO sont « id », « internal_name », « public_name », « priority », « starts_at », « ends_at », « recurrence_days », « hide_metadata », « modified_at », « deleted_at », « end_of_list », « end_fallback_event_id », « stream_fallback_event_id », « items »
		Et le DTO ne dit ni « properties »
		Et le DTO dit « end_fallback_event_id » « 3 »
		Et le premier élément du DTO dit « name » « Rotation »

	Scénario: Les listes des banques, des séquences et des événements gardent leurs champs
		Étant donné les résumés du port catalogue
		Quand je traduis les résumés en DTO
		Alors les clés du DTO « banks » sont « id », « internal_name », « public_name », « mode », « no_repeat », « modified_at »
		Et les clés du DTO « sequences » sont « id », « internal_name », « public_name », « modified_at »
		Et les clés du DTO « events » sont « id », « internal_name », « public_name », « priority », « starts_at », « ends_at », « recurrence_days », « modified_at »

	Scénario: Un incident traduit tous ses champs publics
		Étant donné un incident du port de l'antenne passée
		Quand je traduis l'incident en DTO
		Alors les clés du DTO sont « id », « logged_at », « kind », « message », « sound_id », « bank_id », « event_id », « sound », « bank », « event »
		Et le DTO dit « kind » « dead air »

	Scénario: L'antenne en direct traduite garde « location » dans ses sonores et ses passages
		Étant donné l'antenne en direct calculée
		Quand je traduis l'antenne en direct en DTO
		Alors les clés du DTO sont « time », « state », « public_text », « current », « next », « previous », « events »
		Et le sonore en cours du DTO dit « location » « /srv/musique/cafe.flac »
		Et les clés du premier passage du DTO sont « sound_id », « artist », « title », « location », « start », « end », « duration », « event_id », « event », « sequence_id », « sequence », « bank_id », « bank »
		Et les clés de l'événement en cours du DTO sont « id », « name », « priority », « start », « end »

	Scénario: Une occurrence du calendrier garde ses moments à l'antenne
		Étant donné une occurrence du calendrier
		Quand je traduis l'occurrence du calendrier en DTO
		Alors les clés du DTO sont « id », « name », « priority », « colour », « start », « end », « on_air », « covered », « skipped », « deleted », « defined »
		Et les clés du premier moment à l'antenne du DTO sont « start », « end »

	Scénario: L'API construite sur les doublures répond au schéma pour l'antenne et le calendrier
		Étant donné l'API de l'intranet sur les doublures, avec l'antenne passée
		Quand je demande à l'API sans base « GET /api/v1/incidents », avec le jeton « jeton-de-regie »
		Alors la réponse sans base respecte le schéma de « GET /api/v1/incidents »
		Quand je demande à l'API sans base « GET /api/v1/live », avec le jeton « jeton-de-regie »
		Alors la réponse sans base respecte le schéma de « GET /api/v1/live »
		Quand je demande à l'API sans base « GET /api/v1/calendar », avec le jeton « jeton-de-regie »
		Alors la réponse sans base respecte le schéma de « GET /api/v1/calendar »

	Scénario: Le schéma OpenAPI est clos et reste compatible avec le contrat v1 figé
		Étant donné l'API de l'intranet sur les doublures, avec une fiche de sonore
		Quand je demande à l'API sans base « GET /api/v1/openapi.json », avec le jeton « jeton-de-regie »
		Alors aucun schéma de réponse n'est un objet ouvert
		Et le schéma reste compatible avec le contrat v1 figé

	Scénario: L'API construite sur les doublures répond au schéma pour les sonores
		Étant donné l'API de l'intranet sur les doublures, avec une fiche de sonore
		Quand je demande à l'API sans base « GET /api/v1/sounds/1 », avec le jeton « jeton-de-regie »
		Alors la réponse sans base respecte le schéma de « GET /api/v1/sounds/1 »
		Quand je demande à l'API sans base « GET /api/v1/sounds », avec le jeton « jeton-de-regie »
		Alors la réponse sans base respecte le schéma de « GET /api/v1/sounds »

	Scénario: L'API construite sur les doublures répond au schéma pour le reste du catalogue
		Étant donné l'API de l'intranet sur les doublures, avec le catalogue
		Quand je demande à l'API sans base « GET /api/v1/banks/2 », avec le jeton « jeton-de-regie »
		Alors la réponse sans base respecte le schéma de « GET /api/v1/banks/2 »
		Quand je demande à l'API sans base « GET /api/v1/sequences/3 », avec le jeton « jeton-de-regie »
		Alors la réponse sans base respecte le schéma de « GET /api/v1/sequences/3 »
		Quand je demande à l'API sans base « GET /api/v1/events/4 », avec le jeton « jeton-de-regie »
		Alors la réponse sans base respecte le schéma de « GET /api/v1/events/4 »
		Quand je demande à l'API sans base « GET /api/v1/events?after=0&limit=10 », avec le jeton « jeton-de-regie »
		Alors la réponse sans base respecte le schéma de « GET /api/v1/events »

	Scénario: Une route de plugin déclare le schéma de sa réponse et y répond
		Étant donné l'API de l'intranet sur les doublures, avec une route de plugin à DTO
		Quand je demande à l'API sans base « GET /api/v1/plugins/horloge/sonner », avec le jeton « jeton-de-regie »
		Alors la réponse sans base respecte le schéma de « GET /api/v1/plugins/horloge/sonner »
