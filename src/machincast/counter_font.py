"""La police des horloges et des décomptes (https://github.com/dascritch/machincast/issues/732) : DSEG7 Classic, en
italique, un afficheur à sept segments, de Keshikan, sous licence SIL Open Font License 1.1 (fonts/DSEG-LICENSE.txt),
version 0.46.0 du paquet npm « dseg ».

La Digital-7 que demandait le ticket est gratuite pour un usage personnel seulement : ni MachinCast, sous GPL, ni une
radio commerciale ne peuvent la livrer ; DSEG7 en donne le même rendu, sous une licence libre.

Elle sert à l'heure et aux décomptes de l'onglet Antenne, au temps de la fenêtre de pré-écoute (Machin interface, qui la
charge par load) et à l'heure et aux décomptes de l'accueil de l'intranet (Machin webserver, qui la sert sous
/static/, FILE_NAME). Elle dessine aussi les lettres en sept segments : elle ne s'applique qu'aux chiffres ; un
caractère qu'elle n'a pas prend la police de repli.
"""

from importlib import resources

FAMILY = "DSEG7 Classic"
"""La famille de la police, telle que Qt et les navigateurs la nomment."""
FILE_NAME = "DSEG7Classic-Italic.woff2"
LICENSE_NAME = "DSEG-LICENSE.txt"


def read(name: str = FILE_NAME) -> bytes:
	"""Le fichier de la police, ou de sa licence, livré avec MachinCast."""
	return resources.files("machincast").joinpath("fonts", name).read_bytes()
