-- Machin cast lit les couleurs des émissions, pour la grille que publie le plugin « push »
-- (https://github.com/dascritch/machincast/issues/1124) : lecture seule. Machin player ne les lit plus.

GRANT SELECT ON color_the_shows__genres, color_the_shows__priorities TO machincast_cast;
REVOKE SELECT ON color_the_shows__genres, color_the_shows__priorities FROM machincast_player;
