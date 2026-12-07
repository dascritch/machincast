-- Annulation de la table des paramètres (https://github.com/dascritch/machincast/issues/123) : les paramètres et
-- leurs secrets sont perdus. pgcrypto reste : une autre base du serveur, ou un autre usage, peut s'en servir.

DROP TABLE parameters;
