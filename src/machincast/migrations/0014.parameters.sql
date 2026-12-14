-- Les paramètres des plugins et de leurs destinations (https://github.com/dascritch/machincast/issues/123) : une ligne
-- par portée (le plugin, « push ») et par nom (le canal, « rds_fm »), avec ses réglages en clair, public, un objet
-- JSON, et ses secrets, secret, le même objet JSON chiffré par pgcrypto (pgp_sym_encrypt), dont la clé est dans
-- machincast.toml, jamais en base. pgcrypto est une extension de confiance : le propriétaire de la base la crée sans
-- droit particulier sur le serveur.

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE parameters (
	scope varchar(255) NOT NULL CONSTRAINT parameters_scope_name CHECK (scope ~ '^[-_a-zA-Z0-9]+$'),
	name varchar(255) NOT NULL CONSTRAINT parameters_name_name CHECK (name ~ '^[-_a-zA-Z0-9]+$'),
	public jsonb NOT NULL DEFAULT '{}' CONSTRAINT parameters_public_object CHECK (jsonb_typeof(public) = 'object'),
	secret bytea,
	updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
	PRIMARY KEY (scope, name)
);

-- La diffusion lit les canaux de ses plugins ; l'interface les règle ; l'installation les importe de
-- machincast.toml, au rôle de l'interface.
GRANT SELECT ON parameters TO machincast_player;
GRANT SELECT, INSERT, UPDATE, DELETE ON parameters TO machincast_interface;
