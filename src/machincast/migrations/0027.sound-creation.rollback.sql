-- Annulation de la date de création d'un sonore (https://github.com/dascritch/machincast/issues/1031).

-- Une vue ne perd une colonne qu'en se recréant, avec ses droits.
DROP VIEW located_sounds;
CREATE VIEW located_sounds WITH (security_invoker = true) AS
	SELECT s.id, s.type, s.state, s.artist, s.title, s.duration, s.audit_requested, s.deleted_at, s.location,
		COALESCE(s.stream_url, f.url) AS stream, COALESCE(s.location, s.stream_url, f.url) AS address
	FROM sounds s LEFT JOIN feeds f ON f.id = s.feed_id;
COMMENT ON VIEW located_sounds IS 'Un sonore et son adresse : son fichier, son stream, ou le feed qu''il suit.';
GRANT SELECT ON located_sounds TO machincast_player, machincast_interface, machincast_webserver;

ALTER TABLE sounds DROP COLUMN created_at;
