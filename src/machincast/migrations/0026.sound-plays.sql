-- Le nombre de diffusions d'un sonore depuis toujours (https://github.com/dascritch/machincast/issues/1301) : la purge
-- efface les vieux passages de l'airplay, qui ne suffit donc pas à compter un maximum de lectures.

ALTER TABLE sounds ADD COLUMN plays integer NOT NULL DEFAULT 0;

COMMENT ON COLUMN sounds.plays IS 'Nombre de diffusions depuis toujours, passages effacés de l''airplay compris.';

-- Une diffusion ne modifie pas le sonore : elle ne le date pas.
CREATE OR REPLACE TRIGGER sounds_modified_at BEFORE UPDATE ON sounds
	FOR EACH ROW WHEN (NEW.plays = OLD.plays) EXECUTE FUNCTION machincast_set_modified_at();

UPDATE sounds s SET plays = a.plays
	FROM (SELECT sound_id, count(*) AS plays FROM airplay WHERE sound_id IS NOT NULL GROUP BY sound_id) a
	WHERE a.sound_id = s.id;

-- La base compte elle-même, avec les droits de son propriétaire : aucun binaire n'écrit cette colonne. Une action de
-- l'interface sur beaucoup de sonores garde leurs lignes jusqu'à sa fin : au-delà de deux secondes, le passage est noté
-- sans être compté, plutôt que de retenir l'antenne.
CREATE FUNCTION machincast_count_play() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, public SET lock_timeout = '2s'
AS $$
BEGIN
	UPDATE sounds SET plays = plays + 1 WHERE id = NEW.sound_id;
	RETURN NULL;
EXCEPTION WHEN lock_not_available THEN
	RAISE WARNING 'sound %: a play is not counted, its line stayed locked', NEW.sound_id;
	RETURN NULL;
END;
$$;

REVOKE ALL ON FUNCTION machincast_count_play() FROM PUBLIC;

CREATE TRIGGER airplay_count_play AFTER INSERT ON airplay
	FOR EACH ROW EXECUTE FUNCTION machincast_count_play();
