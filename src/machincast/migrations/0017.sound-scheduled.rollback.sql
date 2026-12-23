-- Annulation du statut « programmé » (https://github.com/dascritch/machincast/issues/962) : une valeur ne se retire pas
-- d'un type énuméré, qui est donc recréé ; ces sonores repassent à l'état actif, que leur date de début, toujours
-- vérifiée par la diffusion, empêche de jouer avant son heure.

ALTER TABLE sounds ALTER COLUMN state DROP DEFAULT;
ALTER TYPE sound_state RENAME TO sound_state_with_scheduled;
CREATE TYPE sound_state AS ENUM ('preview', 'active', 'disabled', 'expired', 'corrupt', 'unsupported', 'missing');
ALTER TABLE sounds ALTER COLUMN state TYPE sound_state USING (
	CASE WHEN state::text = 'scheduled' THEN 'active' ELSE state::text END
)::sound_state;
ALTER TABLE sounds ALTER COLUMN state SET DEFAULT 'active';
DROP TYPE sound_state_with_scheduled;
