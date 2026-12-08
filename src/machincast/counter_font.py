"""La police des horloges et des décomptes (https://github.com/dascritch/machincast/issues/732) : DSEG7 Classic, en
italique, un afficheur à sept segments, de Keshikan, sous licence SIL Open Font License 1.1 (fonts/DSEG-LICENSE.txt),
version 0.46.0 du paquet npm « dseg ».

La Digital-7 que demandait le ticket est gratuite pour un usage personnel seulement : ni MachinCast, sous GPL, ni une
radio commerciale ne peuvent la livrer ; DSEG7 en donne le même rendu, sous une licence libre.

Elle sert à l'heure et aux décomptes de l'onglet Antenne, en gras, au temps de la fenêtre de pré-écoute (Machin
interface, qui en charge les deux graisses) et à l'heure et aux décomptes de l'accueil de l'intranet, en gras aussi
(Machin webserver, qui les sert sous /static/, FILE_NAMES). Elle dessine aussi les lettres en sept segments : elle ne s'applique qu'aux chiffres ; un
caractère qu'elle n'a pas prend la police de repli.
"""

from importlib import resources

FAMILY = "DSEG7 Classic"
"""La famille de la police, telle que Qt et les navigateurs la nomment."""
FILE_NAME = "DSEG7Classic-Italic.woff2"
BOLD_FILE_NAME = "DSEG7Classic-BoldItalic.woff2"
"""La graisse grasse, pour l'heure et le temps restant (https://github.com/dascritch/machincast/issues/732)."""
FILE_NAMES = (FILE_NAME, BOLD_FILE_NAME)
LICENSE_NAME = "DSEG-LICENSE.txt"


def read(name: str = FILE_NAME) -> bytes:
	"""Le fichier de la police, ou de sa licence, livré avec MachinCast."""
	return resources.files("machincast").joinpath("fonts", name).read_bytes()
