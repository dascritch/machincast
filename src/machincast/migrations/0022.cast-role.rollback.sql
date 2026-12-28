-- Annulation du rôle de Machin cast (https://github.com/dascritch/machincast/issues/1120). Le rôle reste, comme les autres : il
-- appartient au serveur.

REVOKE SELECT, INSERT, UPDATE ON parameters FROM machincast_cast;
REVOKE EXECUTE ON FUNCTION machincast_previous_start(text) FROM machincast_cast;
REVOKE INSERT ON log FROM machincast_cast;
REVOKE SELECT ON _yoyo_migration, sounds, banks, sequences, events, event_skips, airplay, named_plays FROM machincast_cast;
REVOKE USAGE ON SCHEMA public FROM machincast_cast;
