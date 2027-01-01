"""Les textes du plugin « live_recording », en anglais, et leur traduction, dans la langue de MachinCast."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"Each checked source is recorded from its own sound, without the processing of the antenna, as long as it is on air."
		" Each time makes a new file.": (
			"Chaque source cochée s'enregistre à partir de son propre son, sans les traitements de l'antenne, tant qu'elle"
			" est diffusée. Chaque passage fait un nouveau fichier."
		),
		"Choose…": "Choisir…",
		"FLAC, lossless": "FLAC, sans perte",
		"Ogg Vorbis": "Ogg Vorbis",
		"MP3": "MP3",
		"{rate} kb/s on average": "{rate} kb/s en moyenne",
		"Save": "Enregistrer",
		"Sources to record": "Sources à enregistrer",
		"Directory": "Répertoire",
		"Format": "Format",
		"Quality": "Qualité",
		"Estimated size": "Taille estimée",
		"{size} per hour": "{size} par heure",
		"{size} per hour, for {free} free": "{size} par heure, pour {free} libres",
		"Where to record": "Où enregistrer",
		"{name} (with a password: cannot be recorded)": "{name} (avec un mot de passe : ne s'enregistre pas)",
		"The settings cannot be read: {error}": "Les réglages ne peuvent être lus : {error}",
		"The settings cannot be saved: {error}": "Les réglages ne peuvent être enregistrés : {error}",
		"Choose the directory of the recordings.": "Choisissez le répertoire des enregistrements.",
		"{bank} is the directory of a bank: MachinCast never writes there.": (
			"{bank} est le répertoire d'une banque : MachinCast n'y écrit jamais."
		),
		"The broadcast service does not find the directory {directory}.": (
			"Le service de diffusion ne trouve pas le répertoire {directory}."
		),
		"The broadcast service may not write in {directory}.": (
			"Le service de diffusion n'a pas le droit d'écrire dans {directory}."
		),
		"“{title}” is not recorded: {reason}": "« {title} » ne s'enregistre pas : {reason}",
		"no sound for {delay} seconds": "aucun son depuis {delay} secondes",
		"the source has ended": "la source s'est arrêtée",
		"recorded: {path}": "enregistré : {path}",
		"live recording: settings unreadable: {error}": "enregistrement du direct : réglages illisibles : {error}",
		"live recording: incident unwritable: {error}": "enregistrement du direct : incident non noté : {error}",
	},
}


def t(text: str) -> str:
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
