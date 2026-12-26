-- Le rôle de Machin cast (https://github.com/dascritch/machincast/issues/1120), qui raconte l'antenne à ceux qui l'envoient
-- ailleurs : il lit la programmation et l'airplay, sans rien pouvoir y changer.
-- Le rôle appartient au serveur : install.sh le crée d'abord, cette migration seulement s'il manque.

DO $$
BEGIN
	IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'machincast_cast') THEN
		CREATE ROLE machincast_cast NOLOGIN;
	END IF;
END;
$$;

GRANT USAGE ON SCHEMA public TO machincast_cast;
GRANT SELECT ON _yoyo_migration, sounds, banks, sequences, events, event_skips, airplay, named_plays TO machincast_cast;

-- Ses démarrages, ses fins et ses incidents, sans lire le log.
GRANT INSERT ON log TO machincast_cast;
GRANT EXECUTE ON FUNCTION machincast_previous_start(text) TO machincast_cast;

-- Les destinations, que règle l'interface, et l'état de chaque envoi, qu'il y tient pour elle.
GRANT SELECT, INSERT, UPDATE ON parameters TO machincast_cast;
