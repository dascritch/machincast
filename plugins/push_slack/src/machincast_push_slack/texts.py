"""Les textes du plugin « push_slack », en anglais, et leur traduction, dans la langue de MachinCast."""

from machincast import i18n

TRANSLATIONS: dict[str, dict[str, str]] = {
	"fr": {
		"a message in the channel of the webhook": "un message dans le canal du webhook",
		"A trial from MachinCast: its messages will come in this channel.": (
			"Essai de MachinCast : ses messages arriveront dans ce canal."
		),
		"Address of the webhook": "Adresse du webhook",
		"give the address of the webhook, https://hooks.slack.com/services/…": (
			"donner l'adresse du webhook, https://hooks.slack.com/services/…"
		),
		"only a text goes to Slack, in .txt": "seul un texte part dans Slack, en .txt",
		"“{destination}” only sends texts, in .txt: {name}": "« {destination} » n'envoie que du texte, en .txt : {name}",
		"this address does not answer as a webhook": "cette adresse ne répond pas comme un webhook",
		"this webhook no longer exists: create another one": "ce webhook n'existe plus : en créer un autre",
		"the channel is archived": "le canal est archivé",
		"an administrator of Slack forbids it": "un administrateur de Slack l'interdit",
		"The webhook is created in Slack, api.slack.com/apps, Incoming Webhooks: it writes in one channel. Its address"
		" is a secret: whoever has it writes there.": (
			"Le webhook se crée dans Slack, api.slack.com/apps, Incoming Webhooks : il écrit dans un seul canal. Son adresse"
			" est un secret : qui l'a y écrit."
		),
	},
}


def t(text: str) -> str:
	return TRANSLATIONS.get(i18n.current(), {}).get(text, text)
