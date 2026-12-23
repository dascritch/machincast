-- Les sonores actifs dont la date de début de diffusion est ultérieure deviennent programmés
-- (https://github.com/dascritch/machincast/issues/962) ; la diffusion les rend actifs à leur date.

UPDATE sounds SET state = 'scheduled' WHERE state = 'active' AND broadcast_start > now();
