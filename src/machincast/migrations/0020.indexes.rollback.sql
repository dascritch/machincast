-- Annulation (https://github.com/dascritch/machincast/issues/780) : les recherches relisent toute la table.

DROP INDEX sounds_limited, sounds_feed, log_sound, airplay_sequence_item, airplay_event_item;
