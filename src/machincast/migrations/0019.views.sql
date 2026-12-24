-- Les jointures qui reviennent dans trois requêtes ou plus, en vues (https://github.com/dascritch/machincast/issues/780,
-- doc/fr/regles/base-de-donnees.md). security_invoker : une vue lit ses tables avec les droits de qui l'interroge, jamais
-- avec ceux du propriétaire de la base. Chacune est ouverte aux rôles qui lisent toutes ses tables.

-- Ce qu'une action peut viser, supprimé compris : un feed ne se supprime pas en différé.
CREATE VIEW targets WITH (security_invoker = true) AS
	SELECT 'sequence' AS kind, id, internal_name AS name, deleted_at FROM sequences
	UNION ALL SELECT 'bank', id, internal_name, deleted_at FROM banks
	UNION ALL SELECT 'event', id, internal_name, deleted_at FROM events
	UNION ALL SELECT 'feed', id, name, NULL FROM feeds;

COMMENT ON VIEW targets IS 'Séquences, banques, événements et feeds, ce qu''une action peut viser : genre et identifiant.';

-- Un sonore avec son adresse : son fichier, son stream, ou le feed qu'il suit.
CREATE VIEW located_sounds WITH (security_invoker = true) AS
	SELECT s.id, s.type, s.state, s.artist, s.title, s.duration, s.audit_requested, s.deleted_at, s.location,
		COALESCE(s.stream_url, f.url) AS stream, COALESCE(s.location, s.stream_url, f.url) AS address
	FROM sounds s LEFT JOIN feeds f ON f.id = s.feed_id;

COMMENT ON VIEW located_sounds IS 'Un sonore et son adresse : son fichier, son stream, ou le feed qu''il suit.';

-- Les répertoires que l'indexation parcourt : ceux des banques qui ne sont pas supprimées.
CREATE VIEW indexed_directories WITH (security_invoker = true) AS
	SELECT d.directory, d.scanned_at, b.id AS bank_id, b.internal_name AS bank
	FROM bank_directories d JOIN banks b ON b.id = d.bank_id
	WHERE b.deleted_at IS NULL;

COMMENT ON VIEW indexed_directories IS 'Les répertoires des banques qui ne sont pas supprimées, avec leur banque.';

-- La liste d'un événement, ses séquences dépliées ; une séquence vide garde sa ligne, sans banque ni sonore.
CREATE VIEW unfolded_items WITH (security_invoker = true) AS
	SELECT i.event_id, i.position, i.sequence_id, q.position AS sequence_position,
		COALESCE(i.bank_id, q.bank_id) AS bank_id, COALESCE(i.sound_id, q.sound_id) AS sound_id
	FROM event_items i LEFT JOIN sequence_items q ON q.sequence_id = i.sequence_id;

COMMENT ON VIEW unfolded_items IS 'La liste d''un événement, ses séquences dépliées : chaque ligne est une banque ou un sonore.';

-- Un passage avec le nom de ce qui l'a fait jouer. L'événement nommé est celui qui prête son nom, s'il y en a un
-- (https://github.com/dascritch/machincast/issues/399) ; event_id reste celui qui joue.
CREATE VIEW named_plays WITH (security_invoker = true) AS
	SELECT d.id, d.started_at, d.ended_at, d.played_duration, d.without_incident, d.sound_id, d.artist, d.title, d.location,
		d.event_id, e.id AS named_event_id, e.internal_name AS event, e.priority AS event_priority,
		d.sequence_id, q.internal_name AS sequence, d.bank_id, b.internal_name AS bank,
		COALESCE(NULLIF(e.public_name, ''), NULLIF(q.public_name, ''), NULLIF(b.public_name, '')) AS public_name,
		e.hide_metadata AS event_hides, q.hide_metadata AS sequence_hides, b.hide_metadata AS bank_hides
	FROM airplay d
	LEFT JOIN events e ON e.id = COALESCE(d.lender_event_id, d.event_id)
	LEFT JOIN sequences q ON q.id = d.sequence_id
	LEFT JOIN banks b ON b.id = d.bank_id;

COMMENT ON VIEW named_plays IS 'Les passages, avec le nom de leur événement, de leur séquence et de leur banque.';

GRANT SELECT ON targets, located_sounds, unfolded_items, named_plays
	TO machincast_player, machincast_interface, machincast_webserver;
GRANT SELECT ON indexed_directories TO machincast_indexer, machincast_interface, machincast_webserver;
