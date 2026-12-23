-- Le statut « programmé » (https://github.com/dascritch/machincast/issues/962) : un sonore dont la date de début de
-- diffusion est ultérieure précède l'état actif. Une valeur ajoutée à un type énuméré ne s'emploie pas dans la
-- transaction qui l'ajoute : les sonores concernés passent à ce statut dans la migration suivante.

ALTER TYPE sound_state ADD VALUE 'scheduled' BEFORE 'active';
