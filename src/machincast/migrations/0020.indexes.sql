-- Les index que des mesures ont montrés, sur une base de 100 000 sonores et d'un an d'airplay
-- (https://github.com/dascritch/machincast/issues/780) : sans eux, chacune de ces recherches lisait toute la table.

-- Retirer un élément de la liste d'un événement ou d'une séquence cherche les passages qu'il a fait jouer, pour vider
-- leur référence.
CREATE INDEX airplay_event_item ON airplay (event_item_id);
CREATE INDEX airplay_sequence_item ON airplay (sequence_item_id);

-- Machin purge efface les sonores supprimés : chacun cherche ses lignes du log.
CREATE INDEX log_sound ON log (sound_id);

-- Les streams d'un feed : la liste des feeds, la coupure de l'antenne par un feed, et la suppression d'un feed.
CREATE INDEX sounds_feed ON sounds (feed_id) WHERE feed_id IS NOT NULL;

-- Les sonores à activer à leur date, ou à expirer : les seuls qui ont une limite. L'état n'entre pas dans la condition :
-- il change souvent, et chaque changement réécrirait tous les index du sonore.
CREATE INDEX sounds_limited ON sounds (id)
	WHERE broadcast_start IS NOT NULL OR broadcast_end IS NOT NULL OR max_plays IS NOT NULL;
