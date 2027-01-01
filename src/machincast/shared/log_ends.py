"""Les sortes de lignes du log qui disent la fin d'un incident, et non un incident de plus
(https://github.com/dascritch/machincast/issues/395), quel que soit le niveau auquel elles se notent."""

from machincast.i18n import N_

STREAM_RESUMPTION = N_("stream resumption")
SOUND_BACK = N_("sound back on the antenna")
ENDS = (STREAM_RESUMPTION, SOUND_BACK)
