-- L'arrivée d'un sonore dans MachinCast (https://github.com/dascritch/machincast/issues/1031) : indexed_at ne date que les
-- fichiers trouvés dans le répertoire d'une banque, ni ceux qu'ajoute l'interface, ni les streams.

ALTER TABLE sounds ADD COLUMN created_at timestamptz;

COMMENT ON COLUMN sounds.created_at IS 'Arrivée du sonore dans MachinCast ; NULL pour un sonore d''avant cette colonne, jamais indexé.';

-- Reprendre une date ne modifie pas le sonore.
ALTER TABLE sounds DISABLE TRIGGER sounds_modified_at;
UPDATE sounds SET created_at = indexed_at WHERE indexed_at IS NOT NULL;
ALTER TABLE sounds ENABLE TRIGGER sounds_modified_at;

ALTER TABLE sounds ALTER COLUMN created_at SET DEFAULT clock_timestamp();

-- Les listes montrent d'un sonore sa création et ses diffusions.
CREATE OR REPLACE VIEW located_sounds WITH (security_invoker = true) AS
	SELECT s.id, s.type, s.state, s.artist, s.title, s.duration, s.audit_requested, s.deleted_at, s.location,
		COALESCE(s.stream_url, f.url) AS stream, COALESCE(s.location, s.stream_url, f.url) AS address,
		s.created_at, s.plays
	FROM sounds s LEFT JOIN feeds f ON f.id = s.feed_id;
