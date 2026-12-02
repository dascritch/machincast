-- Machin player rend effaçable l'imprévu du plugin terminé (https://github.com/dascritch/machincast/issues/729) : il
-- n'écrit que la date de suppression des événements, jamais rien d'autre de la grille.

GRANT UPDATE (deleted_at) ON events TO machincast_player;
