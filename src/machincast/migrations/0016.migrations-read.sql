-- Chaque binaire lit les migrations appliquées, sous son seul rôle, pour vérifier qu'un plugin est installé
-- (https://github.com/dascritch/machincast/issues/759) : le compte du service de diffusion, comme celui du serveur
-- intranet, n'a d'autres droits que ceux de son rôle. Lecture seule ; yoyo seul y écrit, au compte de MachinCast.

GRANT SELECT ON _yoyo_migration TO machincast_player, machincast_indexer, machincast_interface, machincast_webserver;
