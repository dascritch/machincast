-- Annulation de la lecture du log par Machin cast (https://github.com/dascritch/machincast/issues/687).

REVOKE SELECT (id, logged_at, level, kind, message) ON log FROM machincast_cast;
