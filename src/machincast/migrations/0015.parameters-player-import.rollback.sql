-- Annulation (https://github.com/dascritch/machincast/issues/123) : Machin player ne fait plus que lire les paramètres.

REVOKE INSERT, UPDATE ON parameters FROM machincast_player;
