-- Annulation (https://github.com/dascritch/machincast/issues/759) : les rôles ne lisent plus les migrations appliquées.

REVOKE SELECT ON _yoyo_migration FROM machincast_player, machincast_indexer, machincast_interface, machincast_webserver;
