# La diffusion en stream

Le plugin « Diffusion en stream » envoie le son de l'antenne à un ou plusieurs relais Icecast, qui le diffusent aux auditeurs ([#386](https://github.com/dascritch/machincast/issues/386)).
Personne n'écoute la radio directement sur la machine de diffusion : le relais s'en charge, et supporte la charge.

## Ce qui part en stream

- Le son de l'antenne, tel que la carte de l'antenne le joue, capté sur son port de monitoring, comme le VU-mètre de l'onglet Antenne : sonores, fondus et streams compris.
	La pré-écoute ne part jamais en stream.
- Le titre du flux : le texte public de chaque sonore, comme sur la page publique, masquage compris ; un sonore masqué donne le nom public de son émission, de sa séquence ou de sa banque, sinon le texte public de la radio.
	En MP3 et en AAC, il passe par l'administration du relais ; en Ogg Vorbis, il est dans le flux lui-même : chaque sonore commence un nouveau flux chaîné, comme le font les autres sources Icecast.

L'antenne doit être sur une sortie PipeWire ou PulseAudio : la sortie ALSA n'a pas de port de monitoring, et le stream ne part pas.

## Régler les destinations

Menu **Plugins**, **Diffusion en stream**.

1. **➕ Ajouter une destination**, puis remplir sa ligne :
	- son **Nom**, des lettres sans accent, des chiffres, `-` et `_` : `principal`, `mobile` ;
	- **Active**, cochée pour qu'elle parte ;
	- son **Adresse** : `http://` ou `https://`, le relais, son port, 8000 sans port, puis le point de montage : `https://relais.example:8443/radio.mp3` ;
	- le **Compte** et le **Mot de passe** de la source sur le relais, `source` le plus souvent ;
	- le **Format** : **MP3**, **Ogg Vorbis** ou **AAC** ;
	- le **Mode** : **CBR**, débit constant, ou **VBR**, débit variable borné, en Ogg Vorbis seulement ;
	- le **Débit**, en kb/s : constant, ou le plus haut d'un débit variable ;
	- le **Nom public** du flux, que montre le relais ; vide, c'est le texte public de la radio.
2. **Enregistrer** : une destination mal réglée est refusée, et la fenêtre dit pourquoi.

Le mot de passe en base ne se montre jamais : le champ vide, marqué « inchangé », le garde.
Il est chiffré en base par la clé `parameters.key` de `machincast.toml` ; sans clé, il ne s'enregistre pas.

Une destination changée est relue par Machin player en moins d'une minute, sans relancer la diffusion : elle repart avec ses nouveaux réglages.
**➖ Retirer la destination**, puis enregistrer, l'arrête.

Les destinations actives se montrent dans les **Paramètres du service**, page **Audio**, sous la carte de l'antenne, une ligne **Stream** chacune : « relais.example (MP3, CBR 128 kb/s) ».

## Quand le relais ne répond pas

Un relais injoignable, qui refuse la source (mauvais mot de passe, point de montage déjà pris), ou qui coupe la connexion, est un incident, « stream failed », dans l'onglet Incidents : « « principal » : le relais refuse la source : 401 Unauthorized ».
Il n'est noté qu'une fois tant que la destination échoue ; Machin player réessaie toutes les 5 secondes, et l'envoi reprend dès que le relais l'accepte.
Pendant ce temps, l'antenne continue : le stream n'est jamais attendu.
