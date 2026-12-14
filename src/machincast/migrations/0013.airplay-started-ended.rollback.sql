-- Annulation d'un passage par ligne (https://github.com/dascritch/machincast/issues/674) : chaque passage fini
-- retrouve sa ligne de fin, qui recopie son début.

REVOKE UPDATE (ended_at, played_duration, without_incident) ON airplay FROM machincast_player;

COMMENT ON COLUMN airplay.played_duration IS NULL;
COMMENT ON COLUMN airplay.without_incident IS NULL;
DROP INDEX airplay_unfinished;
ALTER TABLE airplay DROP CONSTRAINT airplay_end_after_start;
ALTER TABLE airplay DROP CONSTRAINT airplay_end_fields;
ALTER TABLE airplay DROP CONSTRAINT airplay_one_play;
ALTER INDEX airplay_started_at RENAME TO airplay_logged_at;
ALTER TABLE airplay RENAME COLUMN started_at TO logged_at;
COMMENT ON COLUMN airplay.logged_at IS NULL;

CREATE TYPE airplay_line_type AS ENUM ('start', 'end');
ALTER TABLE airplay ADD COLUMN line_type airplay_line_type NOT NULL DEFAULT 'start';
INSERT INTO airplay (play_id, line_type, logged_at, sound_id, bank_id, event_id, event_item_id, sequence_id,
	sequence_item_id, location, artist, title, played_duration, without_incident, lender_event_id)
	SELECT play_id, 'end', ended_at, sound_id, bank_id, event_id, event_item_id, sequence_id, sequence_item_id,
	location, artist, title, played_duration, without_incident, lender_event_id
	FROM airplay WHERE ended_at IS NOT NULL;
UPDATE airplay SET played_duration = NULL, without_incident = NULL WHERE line_type = 'start';
ALTER TABLE airplay ALTER COLUMN line_type DROP DEFAULT;
ALTER TABLE airplay DROP COLUMN ended_at;

ALTER TABLE airplay ADD CONSTRAINT airplay_one_start_one_end UNIQUE (play_id, line_type);
ALTER TABLE airplay ADD CONSTRAINT airplay_end_fields CHECK (
	(line_type = 'start' AND played_duration IS NULL AND without_incident IS NULL)
	OR (line_type = 'end' AND played_duration IS NOT NULL AND without_incident IS NOT NULL)
);
