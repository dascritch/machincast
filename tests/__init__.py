"""Scénarios de MachinCast.

Ils se jouent en français, la langue de leurs textes attendus (https://github.com/dascritch/machincast/issues/360) :
la langue est fixée ici, avant tout import de machincast, qui traduit ses constantes en se chargeant. Les programmes que
lancent les scénarios en héritent. Quelques scénarios dédiés vérifient l'anglais et le repli.

Seul Machin dev-screenshots en change, pour les captures du guide dans chacune de ses langues : il relance
tests.screenshots avec MACHINCAST_SCREENSHOTS_LANGUAGE (https://github.com/dascritch/machincast/issues/766).
"""

import os

os.environ["LANGUAGE"] = os.environ.get("MACHINCAST_SCREENSHOTS_LANGUAGE", "fr")
