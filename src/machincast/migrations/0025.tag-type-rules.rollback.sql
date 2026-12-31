-- Annulation des règles d'un type d'étiquettes (https://github.com/dascritch/machincast/issues/1098).

ALTER TABLE tag_types
	DROP CONSTRAINT tag_types_exclusive_plugin,
	DROP COLUMN single,
	DROP COLUMN exclusive;
