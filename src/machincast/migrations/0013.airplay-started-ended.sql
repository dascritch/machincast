-- Un passage, une ligne (https://github.com/dascritch/machincast/issues/674) : started_at et ended_at remplacent les
-- lignes de début et de fin que distinguait line_type. ended_at reste vide tant que le passage joue ; Machin player
-- la remplit à sa fin, et ferme à son démarrage les passages qu'un arrêt brutal a laissés ouverts : il a le droit de
-- modifier ces seules colonnes, jamais un passage déjà noté.

ALTER TABLE airplay DROP CONSTRAINT airplay_end_fields;
ALTER TABLE airplay DROP CONSTRAINT airplay_one_start_one_end;
ALTER TABLE airplay ADD COLUMN ended_at timestamptz;

-- La fin rejoint son début ; une fin sans début, son début purgé, devient le passage : commencé à sa fin moins sa
-- durée jouée. Puis les fins rejointes partent.
UPDATE airplay d SET ended_at = f.logged_at, played_duration = f.played_duration, without_incident = f.without_incident
	FROM airplay f WHERE f.play_id = d.play_id AND f.line_type = 'end' AND d.line_type = 'start';
UPDATE airplay f SET ended_at = f.logged_at, logged_at = f.logged_at - f.played_duration
	WHERE f.line_type = 'end'
	AND NOT EXISTS (SELECT 1 FROM airplay d WHERE d.play_id = f.play_id AND d.line_type = 'start');
DELETE FROM airplay WHERE line_type = 'end' AND ended_at IS NULL;

ALTER TABLE airplay DROP COLUMN line_type;
DROP TYPE airplay_line_type;
ALTER TABLE airplay RENAME COLUMN logged_at TO started_at;
ALTER INDEX airplay_logged_at RENAME TO airplay_started_at;
ALTER TABLE airplay ADD CONSTRAINT airplay_one_play UNIQUE (play_id);
ALTER TABLE airplay ADD CONSTRAINT airplay_end_fields CHECK (
	(ended_at IS NULL AND played_duration IS NULL AND without_incident IS NULL)
	OR (ended_at IS NOT NULL AND played_duration IS NOT NULL AND without_incident IS NOT NULL)
);
ALTER TABLE airplay ADD CONSTRAINT airplay_end_after_start CHECK (ended_at >= started_at);
CREATE INDEX airplay_unfinished ON airplay (started_at) WHERE ended_at IS NULL;

COMMENT ON COLUMN airplay.started_at IS 'Début du passage.';
COMMENT ON COLUMN airplay.ended_at IS 'Fin du passage ; NULL tant qu''il joue.';
COMMENT ON COLUMN airplay.played_duration IS 'Durée jouée ; NULL tant que le passage joue.';
COMMENT ON COLUMN airplay.without_incident IS 'Le passage s''est terminé sans incident ; NULL tant qu''il joue.';

GRANT UPDATE (ended_at, played_duration, without_incident) ON airplay TO machincast_player;
