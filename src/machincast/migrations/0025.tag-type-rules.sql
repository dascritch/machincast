-- Les règles d'un type d'étiquettes (https://github.com/dascritch/machincast/issues/1098) : qui les change, et combien un
-- sonore en porte.

ALTER TABLE tag_types
	-- Le type et ses étiquettes ne se changent que par le plugin que nomme la colonne plugin.
	ADD COLUMN exclusive boolean NOT NULL DEFAULT false,
	-- Un sonore ne porte qu'une étiquette de ce type.
	ADD COLUMN single boolean NOT NULL DEFAULT false,
	ADD CONSTRAINT tag_types_exclusive_plugin CHECK ((NOT exclusive) OR (plugin IS NOT NULL));

COMMENT ON COLUMN tag_types.exclusive IS 'Vrai : seul son plugin change ce type et ses étiquettes.';
COMMENT ON COLUMN tag_types.single IS 'Vrai : un sonore ne porte qu''une étiquette de ce type.';
