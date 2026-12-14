-- Machin player lit les couleurs des émissions, pour la grille que publie le plugin « push »
-- (https://github.com/dascritch/machincast/issues/303) : lecture seule.

GRANT SELECT ON color_the_shows__genres, color_the_shows__priorities TO machincast_player;
