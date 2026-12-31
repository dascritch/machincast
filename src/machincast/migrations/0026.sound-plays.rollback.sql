-- Annulation du nombre de diffusions d'un sonore (https://github.com/dascritch/machincast/issues/1301).

DROP TRIGGER airplay_count_play ON airplay;
DROP FUNCTION machincast_count_play();

CREATE OR REPLACE TRIGGER sounds_modified_at BEFORE UPDATE ON sounds
	FOR EACH ROW EXECUTE FUNCTION machincast_set_modified_at();

ALTER TABLE sounds DROP COLUMN plays;
