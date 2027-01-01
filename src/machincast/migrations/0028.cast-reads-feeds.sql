-- Machin cast enregistre les feeds protégés par un mot de passe (https://github.com/dascritch/machincast/issues/733) : il en
-- lit les propriétés, où leur secret est chiffré, et rien d'autre. Leur adresse lui vient de l'état de l'antenne.

GRANT SELECT (id, properties) ON feeds TO machincast_cast;
