-- Machin player relit à son démarrage les paramètres de machincast.toml plus récents que la base
-- (https://github.com/dascritch/machincast/issues/123, machincast.parameters_file) : il les écrit, sans pouvoir en
-- supprimer.

GRANT INSERT, UPDATE ON parameters TO machincast_player;
