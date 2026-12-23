-- Annulation (https://github.com/dascritch/machincast/issues/962) : les sonores programmés repassent à l'état actif.

UPDATE sounds SET state = 'active' WHERE state = 'scheduled';
