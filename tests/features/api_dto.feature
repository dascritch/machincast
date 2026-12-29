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

	Scénario: L'API construite sur les doublures répond au schéma pour les sonores
		Étant donné l'API de l'intranet sur les doublures, avec une fiche de sonore
		Quand je demande à l'API sans base « GET /api/v1/sounds/1 », avec le jeton « jeton-de-regie »
		Alors la réponse sans base respecte le schéma de « GET /api/v1/sounds/1 »
		Quand je demande à l'API sans base « GET /api/v1/sounds », avec le jeton « jeton-de-regie »
		Alors la réponse sans base respecte le schéma de « GET /api/v1/sounds »
