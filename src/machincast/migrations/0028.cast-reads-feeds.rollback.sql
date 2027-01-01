-- Annulation de la lecture des feeds par Machin cast (https://github.com/dascritch/machincast/issues/733).

REVOKE SELECT (id, properties) ON feeds FROM machincast_cast;
