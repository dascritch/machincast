-- Machin cast envoie les incidents du log (https://github.com/dascritch/machincast/issues/687) : il en lit ce qu'il
-- envoie, et rien de qui a demandé une action (origin, api_user).

GRANT SELECT (id, logged_at, level, kind, message) ON log TO machincast_cast;
