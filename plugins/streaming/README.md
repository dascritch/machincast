# Diffusion en stream (streaming)

Le son de l'antenne envoyé à des relais Icecast, en MP3, Ogg Vorbis ou AAC, avec le texte public de chaque sonore pour titre du flux ([#386](https://github.com/dascritch/machincast/issues/386)).
Les auditeurs écoutent la radio sur le relais, jamais sur le poste d'antenne.
C'est `Machin cast` qui l'envoie, un programme à part de la diffusion ([#1123](https://github.com/dascritch/machincast/issues/1123)) : une panne d'un envoi n'atteint pas l'antenne.

- Guide d'utilisation : [doc/stream.md](doc/stream.md).
- Écrire un plugin : [doc/fr/developpement/plugins.md](../../doc/fr/developpement/plugins.md).

## Installer

Les encodeurs viennent des paquets que `./install.sh` installe déjà : `lamemp3enc` (MP3) de `gstreamer1.0-plugins-good`, `vorbisenc` et `oggmux` (Ogg Vorbis) de `gstreamer1.0-plugins-base`, `voaacenc` (AAC) de `gstreamer1.0-plugins-bad`, comme `proxysink` et `proxysrc`, qui relient la capture de l'antenne à son encodage ([#811](https://github.com/dascritch/machincast/issues/811)).

Le cocher dans l'onglet « Plugins » des « Paramètres du service… », puis valider, et régler ses destinations dans sa fenêtre, menu « Plugins », « Diffusion en stream ».
Il n'a ni table ni colonne à lui : ses destinations sont des paramètres de la table `parameters` du cœur, portée `streaming`, leurs mots de passe chiffrés par la clé `parameters.key` de `machincast.toml`.
Relancer ensuite la diffusion et l'interface, qui le chargent au démarrage ; une destination changée ensuite est relue par `Machin cast` toutes les 30 secondes, sans relancer la diffusion.

Une destination a aussi une URL de sortie, un délai et un nombre de tentatives de reconnexion, et une alerte dans le bandeau de l'interface ([#822](https://github.com/dascritch/machincast/issues/822)).

Le plugin déclare `virtual_output` dans son manifest : activé, l'entrée de l'antenne « Sortie virtuelle (streaming) » est permise dans les préférences, même avec le service de diffusion, pour une antenne qui ne part qu'en stream, sans carte son ([#822](https://github.com/dascritch/machincast/issues/822)).

L'antenne doit être sur une sortie PipeWire ou PulseAudio : le plugin capte le port de monitoring de sa carte, comme le VU-mètre, et la sortie ALSA n'en a pas.

## Déployer par Ansible

Les destinations peuvent venir de `machincast.toml`, importées en base par `./install.sh`, ou au démarrage de Machin player et de Machin interface, qui retirent ensuite les secrets du fichier ([Sécurité, secrets des plugins](../../doc/fr/administration/securite.md#secrets-des-plugins)) ; le mot de passe va dans la sous-table `secret` :

```toml
[plugins]
enabled = ["streaming"]

[parameters.streaming.principal]
address = "https://relais.example:8443/radio.mp3"
user = "source"
format = "mp3"          # mp3, ogg ou aac
mode = "cbr"            # cbr ; vbr, débit variable borné, en ogg seulement
bitrate = 128           # en kb/s : constant, ou le plus haut d'un débit variable
active = true
stream_name = ""        # le nom public du flux ; vide : metadata.public_text
latin1_titles = false   # mp3 et aac : titres translittérés en ISO-8859-1

[parameters.streaming.principal.secret]
password = "hackme"
```

## Ce qu'il contient

| Chemin | Rôle |
| --- | --- |
| `manifest.json` | S'accroche à `Machin_cast` et à `Machin_interface`. |
| `src/machincast_streaming/destinations.py` | Les destinations, leurs réglages, leur vérification et leur résumé, sans base. |
| `src/machincast_streaming/streams_repository.py` | Le port de la base : les destinations, l'état des flux et les incidents ([#920](https://github.com/dascritch/machincast/issues/920)). |
| `src/machincast_streaming/streams_postgres.py` | Ce port sur PostgreSQL. |
| `src/machincast_streaming/encoding.py` | Le pipeline GStreamer : le port de monitoring de l'antenne, encodé, et les flux Ogg chaînés. |
| `src/machincast_streaming/icecast.py` | Le client source Icecast (HTTP PUT) et le titre par l'administration du relais. |
| `src/machincast_streaming/streamer.py` | Les fils des destinations dans Machin cast, leurs essais et leurs incidents. |
| `src/machincast_streaming/window.py` | La fenêtre du plugin, menu « Plugins » : la liste des destinations. |
| `src/machincast_streaming/card.py` | La fiche d'une destination, son test de connexion et l'œil de son mot de passe ([#797](https://github.com/dascritch/machincast/issues/797)). |
| `src/machincast_streaming/texts.py` | Ses textes, et leur traduction. |
| `tests/` | Ses scénarios, vers un relais Icecast imité (`tests/relay.py`), lancés par `bin/Machin dev-test`, après ceux du cœur : les règles sans base (`streaming_rules.feature`), le plugin dans MachinCast sur la base de test (`streaming.feature`), et le contrat de son port (`contrat/`). |
