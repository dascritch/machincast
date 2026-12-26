-- Les étiquettes des sonores (https://github.com/dascritch/machincast/issues/1095, ticket enfant de
-- https://github.com/dascritch/machincast/issues/385) : des mots posés à la main, par genre, ambiance ou tempo. Elles sont
-- dans le schéma général, et non dans celui d'un plugin : plusieurs fonctions s'en serviront.
--
-- Un nom se compare sans majuscules : « Calme » et « calme » sont la même étiquette.

CREATE TABLE tag_types (
	id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
	name varchar(255) NOT NULL,
	-- Le plugin qui se sert de ces étiquettes, par le nom de son répertoire ; NULL : aucun en particulier.
	plugin varchar(255) CONSTRAINT tag_types_plugin_name CHECK (plugin ~ '^[-_a-zA-Z0-9]+$'),
	properties jsonb NOT NULL DEFAULT '{}'
		CONSTRAINT tag_types_properties_object CHECK (jsonb_typeof(properties) = 'object')
);

CREATE UNIQUE INDEX tag_types_name_key ON tag_types (lower(name));

COMMENT ON TABLE tag_types IS 'Types d''étiquettes : « Ambiance », « Tempo »…';
COMMENT ON COLUMN tag_types.plugin IS 'Plugin qui se sert de ces étiquettes ; NULL : aucun en particulier.';

CREATE TABLE tags (
	id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
	-- Un type qui a encore des étiquettes ne se supprime pas.
	tag_type_id bigint NOT NULL REFERENCES tag_types (id) ON DELETE RESTRICT,
	name varchar(255) NOT NULL,
	properties jsonb NOT NULL DEFAULT '{}'
		CONSTRAINT tags_properties_object CHECK (jsonb_typeof(properties) = 'object')
);

-- Unique dans son type : deux types peuvent avoir une étiquette du même nom.
CREATE UNIQUE INDEX tags_name_key ON tags (tag_type_id, lower(name));

COMMENT ON TABLE tags IS 'Étiquettes des sonores : « calme », « 120bpm »…';

CREATE TABLE sound_tags (
	sound_id bigint NOT NULL REFERENCES sounds (id) ON DELETE CASCADE,
	tag_id bigint NOT NULL REFERENCES tags (id) ON DELETE CASCADE,
	PRIMARY KEY (sound_id, tag_id)
);

-- Les sonores d'une étiquette : une recherche, un tirage, la suppression de l'étiquette.
CREATE INDEX sound_tags_tag ON sound_tags (tag_id);

COMMENT ON TABLE sound_tags IS 'Étiquettes de chaque sonore.';

-- L'interface les pose et les gère ; l'indexation pourra poser le genre du fichier ; la diffusion les lit pour son tirage,
-- et l'intranet, pour les montrer.
GRANT SELECT, INSERT, UPDATE, DELETE ON tag_types, tags TO machincast_interface;
GRANT SELECT, INSERT, DELETE ON sound_tags TO machincast_interface;
GRANT SELECT ON tag_types, tags, sound_tags TO machincast_player, machincast_indexer, machincast_webserver;
GRANT INSERT ON tags, sound_tags TO machincast_indexer;
GRANT DELETE ON sound_tags TO machincast_indexer;
