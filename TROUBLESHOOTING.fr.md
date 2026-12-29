# Dépannage

*[English version](TROUBLESHOOTING.md)*

Les pannes connues de MachinCast, leurs causes, ce qu'il faut vérifier, et les scénarios qui les surveillent. Les messages du journal se lisent par `Machin logs` (la diffusion), ou dans l'onglet **Incidents** de l'interface.

## Un stream tombe, mais l'antenne reste sur un blanc

**Symptôme** : un stream tombe, par exemple quand le réseau est coupé. L'antenne reste sur un blanc, sans repli sur l'événement de secours ni sur le fil musical, et le journal ne note aucun `flux tombé`. Quand le réseau revient, le stream ne reprend pas : il faut relancer la diffusion.

**Cause** ([#278](https://github.com/dascritch/machincast/issues/278)) : le flux est servi en **HTTP/2**, souvent derrière un serveur nginx, comme celui de France Inter. En HTTP/2, libsoup 3, la bibliothèque par laquelle GStreamer lit les streams, ne signale pas qu'une connexion ne donne plus rien ([ticket 256 de libsoup](https://gitlab.gnome.org/GNOME/libsoup/-/issues/256), [ticket 367 de libsoup](https://gitlab.gnome.org/GNOME/libsoup/-/issues/367), [ticket 296 de libsoup](https://gitlab.gnome.org/GNOME/libsoup/-/issues/296)) : le lecteur attend sans fin, sans erreur. Un flux servi en HTTP/1.1, comme un Icecast direct, n'est pas touché. Le type du flux (MP3, AAC) n'y est pour rien. Un autre lecteur bâti sur GStreamer a contourné le même défaut de la même façon ([ticket 252 de sone](https://github.com/lullabyX/sone/issues/252)).

**Ce que fait MachinCast** :

- Il lit tous ses flux en HTTP/1.1 : la variable `SOUP_FORCE_HTTP1` est posée au lancement de chacun de ses programmes. Le délai de 10 secondes de la connexion s'applique alors, et le lecteur signale le flux tombé.
- Il tient aussi pour tombé un stream dont la lecture n'avance plus pendant **10 secondes**, le même délai de garde que pour une lecture bloquée et pour la connexion d'un flux en HTTP/1.1, même si le lecteur ne signale rien. Le journal note alors `flux tombé` : « plus de son depuis 10 secondes, sans erreur du lecteur ».
- La reconnexion reprend le stream dès que du son revient.

**À vérifier** :

- La version de HTTP d'un flux : `curl -I <adresse>`. La première ligne dit `HTTP/2 200` ou `HTTP/1.1 200`.
- Le journal pendant la panne : `Machin logs`. Un `flux tombé` doit apparaître une dizaine de secondes après la coupure, un peu plus si le lecteur avait du son d'avance, puis `reprise du flux` après son retour.
- Si l'antenne reste encore sur un blanc sans `flux tombé`, ouvrir un ticket avec le journal, l'adresse du flux et la réponse de `curl -I`.

## L'interface se ferme d'un coup : pré-écoute, préférences audio, session verrouillée, écrans en veille

**Symptôme** : l'interface se ferme sans message, en ouvrant la pré-écoute, en changeant sa sortie, en ouvrant la page « Audio » des préférences, ou au retour d'une session verrouillée ou d'écrans en veille. Le terminal, s'il y en a un, montre `Fatal Python error: Aborted`, `Segmentation fault` ou `double free or corruption`, dans `gst_device_monitor_stop`, `g_slist_delete_link`, ou un fil de PipeWire (`libgstpipewire.so`, `libpipewire-module-metadata.so`) ; `coredumpctl list` en garde la trace.

**Cause** : un défaut de GStreamer 1.28.0 à 1.28.2, celui d'Ubuntu 26.04 ([#289](https://github.com/dascritch/machincast/issues/289)). La liste des périphériques audio arrêtait le moniteur de périphériques avant qu'il ait fini de démarrer. Depuis [#289](https://github.com/dascritch/machincast/issues/289), MachinCast attend ce démarrage, et la liste est aussi complète. GStreamer 1.28.3 corrige le défaut de son côté. Avec PipeWire 1.6.2, arrêter le moniteur pendant que des sorties apparaissent ou disparaissent, comme une sortie HDMI quand l'écran se met en veille, tuait aussi l'interface ([#305](https://github.com/dascritch/machincast/issues/305)) : depuis, l'interface garde un seul moniteur, ouvert jusqu'à sa fermeture.

**À vérifier** :

- La version de MachinCast : une installation d'avant [#305](https://github.com/dascritch/machincast/issues/305) se met à jour par `git pull`, puis `./install.sh`.
- Le journal de l'interface : « le moniteur de périphériques n'a pas fini de démarrer en 5 secondes » dit qu'un fournisseur de périphériques, PipeWire, PulseAudio ou ALSA, met trop longtemps à répondre. La liste peut alors être incomplète ; l'interface ne se ferme pas. Vérifier que le serveur audio tourne : `systemctl --user status pipewire`.
- `python -m tests.device_measures --switch`, depuis le dépôt, mesure le défaut sur le poste, pendant qu'une sortie apparaît et disparaît ([Mesurer la liste des périphériques audio](doc/fr/developpement/poste.md#mesurer-la-liste-des-périphériques-audio)).

**Scénario qui le surveille** : « La liste des périphériques du poste, en boucle, ne fait jamais tomber son processus », dans `tests/features/device_list.feature`, à chaque passage des tests.

## Des sons du bureau passent à l'antenne

**Symptôme** : une notification, le son d'une vidéo, d'une visioconférence ou du navigateur s'entend à l'antenne, par-dessus la diffusion.

**Cause** ([#250](https://github.com/dascritch/machincast/issues/250)) : le périphérique de l'antenne est la sortie par défaut du bureau, celle de tous les programmes qui n'en choisissent pas. MachinCast n'y est pour rien : `Machin player` joue sur `audio.device`, quelle que soit la sortie par défaut.

**À vérifier** :

- Avec le [service de diffusion](INSTALL.fr.md#service-de-diffusion) installé, la carte de l'antenne est au PipeWire du service, cachée aux sessions du poste ([#381](https://github.com/dascritch/machincast/issues/381)) : aucun programme du bureau ne peut plus y jouer. Ce qui suit vaut pour une diffusion sans service.
- `pactl get-default-sink` ne doit pas donner l'identifiant de `audio.device`. Sinon, choisir une autre sortie par défaut, et couper les sons de notification : voir [Préparer le poste d'antenne](INSTALL.fr.md#préparer-le-poste-dantenne).
- `wpctl status`, sous PipeWire, liste dans « Streams » les programmes qui jouent, et sur quelle sortie.

## La pré-écoute s'arrête, ou le VU-mètre se rouvre, au retour d'un écran éteint

**Symptôme** : au retour d'une session verrouillée ou d'un écran en veille, la pré-écoute s'est arrêtée (« Lecture impossible : … »), ou le VU-mètre de l'antenne dit un moment « Indisponible : le port de monitoring ne donne plus rien depuis 3 secondes. ».

**Cause** : à la mise en veille de l'écran, des sorties audio disparaissent, comme celle de l'écran HDMI, et le serveur audio du poste peut interrompre les flux en cours. La pré-écoute s'arrête alors, et le dit ([#259](https://github.com/dascritch/machincast/issues/259)) ; le VU-mètre ne garde pas ses derniers niveaux, et rouvre son port toutes les 5 secondes, jusqu'à ce que le son revienne ([#311](https://github.com/dascritch/machincast/issues/311)). La diffusion n'est pas touchée.

**À vérifier** :

- Relancer la pré-écoute une fois le son revenu. Si le VU-mètre reste indisponible plus de 10 secondes, vérifier que le serveur audio tourne (`systemctl --user status pipewire` pour celui de la session ; `systemctl status machincast-pipewire.service machincast-wireplumber.service` pour celui du service de diffusion, qui porte l'antenne), puis ouvrir un ticket avec la sortie console de `Machin interface`.

## L'antenne passe sur la pré-écoute quand la session se verrouille

**Symptôme** : quand la session se verrouille ou que l'écran s'éteint, l'antenne quitte son périphérique et passe sur la sortie par défaut du poste, souvent la pré-écoute.

**Cause** ([#345](https://github.com/dascritch/machincast/issues/345)) : à la mise en veille, WirePlumber, qui gère les sorties de PipeWire, peut changer le profil d'une carte son, par exemple pour préférer une sortie qu'il juge disponible. Le changement de profil retire un moment la sortie de l'antenne. PipeWire envoyait alors l'antenne sur la sortie par défaut.

**Ce que fait MachinCast** : sous PipeWire, l'antenne est verrouillée sur `audio.device` (`node.dont-fallback`, `node.linger`, `node.dont-move`). Elle ne passe jamais sur une autre sortie, et le réglage du son du poste ne peut pas l'y déplacer. Tant que son périphérique manque, le sonore en cours se met en pause, sans erreur ; il reprend où il en était dès que le périphérique revient. Le VU-mètre écoute de même toujours ce périphérique.

**À vérifier** :

- La version de MachinCast : une installation d'avant [#345](https://github.com/dascritch/machincast/issues/345) se met à jour par `git pull`, puis `./install.sh`.
- Avec le service de diffusion, l'antenne est dans le PipeWire du service : `pw-dump`, `pw-top` et `pw-mon` le joignent par sa socket, depuis un compte du groupe `machincast`, par exemple `PIPEWIRE_RUNTIME_DIR=/run/machincast pw-dump`.
- Le verrou du flux de l'antenne, pendant la diffusion : `pw-dump` doit montrer, sur le nœud dont `application.name` vaut « MachinCast lecteur » et qui a un `target.object`, le périphérique de l'antenne et `true` pour `node.dont-fallback`, `node.linger` et `node.dont-move`.
- Pendant le verrouillage, `pw-top`, depuis une autre machine par SSH : la ligne **MachinCast lecteur** ne doit jamais apparaître sous une autre sortie que celle de l'antenne.
- `pw-mon`, lancé avant le verrouillage, montre si le profil de la carte change : dans ce cas, la sortie de l'antenne disparaît puis revient, et l'antenne se tait pendant ce temps.

**Scénarios qui le surveillent** : `tests/features/locked_output.feature`, sur un PipeWire et un WirePlumber à part, à chaque passage des tests ; ignorés si `pipewire` et `wireplumber` ne sont pas installés.

## Une entrée audio, ou le stream, se joue haché

**Symptôme** : sous PipeWire, le son d'une entrée audio se coupe plusieurs fois par seconde, en pré-écoute comme à l'antenne. Le stream peut avoir le même défaut, alors que l'antenne s'entend bien sur sa carte.

**Cause** ([#1248](https://github.com/dascritch/machincast/issues/1248)) : PipeWire range le son capté dans des tampons. S'il n'en a pas assez pendant que la sortie attend l'heure de jouer, il jette le son. Le nombre qu'il faut dépend de sa version, des cartes son, et de la taille de son cycle.

**Ce que fait MachinCast** : il en réserve 16 à chaque capture.

**À vérifier** :

- Augmenter `capture_buffers` dans la section `[audio]` de `machincast.toml`, 32 au plus ([#1255](https://github.com/dascritch/machincast/issues/1255)), puis relancer l'interface et la diffusion :

  ```toml
  [audio]
  capture_buffers = 32
  ```

- Si rien ne change, remettre la valeur d'origine, en retirant la ligne : la cause est ailleurs. Ouvrir un ticket avec la version de PipeWire (`pipewire --version`), la taille du cycle (`pw-metadata -n settings`), et la carte son.

## L'antenne claque, ou perd son début, quand une carte son se réveille

**Symptôme** : après un moment sans son sur une carte, un claquement (« pop ») passe à l'antenne, ou le début du sonore suivant manque, le temps que la carte se réveille. Une carte son USB peut aussi disparaître un instant, puis revenir.

**Cause** ([#499](https://github.com/dascritch/machincast/issues/499)) : Ubuntu met les cartes son en **économie d'énergie** quand elles ne jouent rien. Le module `snd_hda_intel`, celui des cartes intégrées à la carte mère, éteint leur codec après quelques secondes de silence (`power_save`) : la documentation du noyau prévient qu'on peut entendre un claquement au changement d'état, et que le réveil prend du temps ([Notes on Power-Saving Mode](https://docs.kernel.org/sound/designs/powersave.html)). Le noyau suspend de même les périphériques USB inactifs (« autosuspend ») : une carte son USB suspendue se reconnecte à son réveil. Sur un poste d'antenne, un blanc, un événement vide ou un arrêt de la diffusion suffisent à endormir une carte.

**Ce que fait MachinCast** : avec le service de diffusion, `install.sh --service` installe deux réglages, et les applique aussitôt :

- `/etc/modprobe.d/machincast.conf`, `options snd_hda_intel power_save=0` : les cartes intégrées ne s'éteignent plus ;
- `/etc/udev/rules.d/50-machincast-usb.rules` : les périphériques USB, cartes son USB comprises, ne sont plus suspendus. Le poste étant dédié à l'antenne, la règle vaut pour tout l'USB.

`./install.sh --remove-service` les retire ; l'économie d'énergie revient au prochain redémarrage. Sur un poste d'essai, sans service, la case **Cartes son toujours éveillées**, page **Audio** de **Fichier → Paramètres du service…**, les règle depuis l'interface, avec le mot de passe d'un administrateur.

**Ce que cela coûte en électricité** : peu. D'après les mesures publiées, le codec d'une carte intégrée consomme de l'ordre de 0,2 à 0,3 W, que son économie d'énergie récupère ([ThinkWiki, audio codec power saving](https://www.thinkwiki.org/wiki/How_to_enable_audio_codec_power_saving)). Un périphérique USB suspendu ne tire presque plus rien ; éveillé, un périphérique alimenté par l'USB 2 tire 0,5 W par unité de charge (100 mA sous 5 V), 2,5 W au plus, mais bien moins quand il ne fait rien : la différence dépend de ce qui est branché, et une carte son USB que la diffusion fait jouer ne s'endort de toute façon pas. Pour un poste d'antenne allumé jour et nuit, compter au plus quelques watts, soit quelques dizaines de kWh par an : 1 W en continu fait 8,8 kWh par an. C'est peu devant la consommation du poste lui-même, de plusieurs dizaines de watts. Sur un portable, l'autonomie sur batterie baisse un peu : un poste d'antenne reste branché sur le secteur.

**À vérifier** :

- `cat /sys/module/snd_hda_intel/parameters/power_save` donne `0` ; sans le fichier, le module n'est pas chargé, et le poste n'a pas de carte intégrée en service.
- `cat /sys/bus/usb/devices/*/power/control` donne `on` partout ; `auto` sur une ligne : la règle n'est pas encore appliquée, `sudo udevadm trigger --subsystem-match=usb --action=change` le fait.
- `ls /etc/modprobe.d/machincast.conf /etc/udev/rules.d/50-machincast-usb.rules` : les deux réglages sont en place.
- Un outil d'économie d'énergie, comme TLP ou powertop (`powertop --auto-tune`), peut remettre l'économie d'énergie après MachinCast : ne pas l'installer sur un poste d'antenne, ou en exclure le son et l'USB.

**Scénarios qui le surveillent** : `tests/features/power_save.feature`, dans une racine du système à part, à chaque passage des tests.

## Le VU-mètre de l'antenne ralentit après l'écoute du direct

**Symptôme** : après une écoute de l'antenne sur la pré-écoute, sous PipeWire, le VU-mètre de l'onglet Antenne se rafraîchit moins souvent, de moins en moins à chaque écoute ; le journal note « port de monitoring ralenti, rouvert ».

**Cause** ([#627](https://github.com/dascritch/machincast/issues/627)) : la pré-écoute du direct relie, par `pw-link`, la carte de l'antenne à celle de la pré-écoute. Quand ces deux cartes n'ont pas la même fréquence d'échantillonnage, ou pas la même horloge, PipeWire doit les accorder à chaque lien posé ou défait : le lecteur et le port du moniteur de l'antenne décrochent (colonne **ERR** de `pw-top`), et ce port ne donne plus ensuite qu'une part du son. La diffusion elle-même peut en souffrir.

**Ce que fait MachinCast** : le moniteur compte ses relevés ; un port qui en donne moins de la moitié sur 2 secondes est rouvert, sans griser le VU-mètre, au plus 3 fois d'affilée. Relayer le son par un pipeline, sans lien, évite les décrochages, mais retarde et déforme parfois la pré-écoute : le lien est resté.

**À faire** : mettre **toutes les cartes son du poste à la même fréquence d'échantillonnage**, de préférence 48 000 Hz, celle que PipeWire prend par défaut. Le fragment `/etc/pipewire/pipewire.conf.d/50-frequence.conf` la fixe, pour le PipeWire de la session comme pour celui du service de diffusion :

```
context.properties = {
	default.clock.rate          = 48000
	default.clock.allowed-rates = [ 48000 ]
}
```

puis relancer PipeWire : `systemctl --user restart pipewire wireplumber`, et, avec le service, `sudo systemctl restart machincast-pipewire.service machincast-wireplumber.service`, hors antenne. Une carte qui n'accepte pas 48 000 Hz se règle de même à la fréquence qu'elle et les autres partagent.

**À vérifier** :

- `pw-top` : la colonne **RATE** des cartes son, qui mènent le graphe, donne la même fréquence, et la colonne **ERR** ne monte plus à l'ouverture ni à la fermeture de la pré-écoute du direct.
- La mesure du poste : `.venv/bin/python -m tests.vu_measures` garde 20 relevés par seconde, avant, pendant et après chaque écoute ([poste de développement](doc/fr/developpement/poste.md)).

## Le menu « Onglets » s'ouvre vide, ou le menu « Diffusion » perd ses entrées

**Symptôme** : le menu « Onglets » s'ouvre parfois vide ; la console de `Machin interface` se remplissait d'erreurs « RuntimeError: Internal C++ object (PySide6.QtGui.QAction) already deleted. », à chaque état de Machin player.

**Cause** : sur un poste, Qt détruit ces entrées sans que l'interface le demande ; la cause n'est pas encore connue ([#658](https://github.com/dascritch/machincast/issues/658)). Les entrées du menu « Diffusion » se recréent au prochain état de Machin player, et celles du menu « Onglets » à sa prochaine ouverture : l'interface reste utilisable, sans flot d'erreurs.

**À vérifier** :

- La console, ou le journal de l'interface, consigne une fois « entrées du menu Diffusion détruites, recréées au prochain état de Machin player : », ou « entrées du menu Onglets détruites, recréées à sa prochaine ouverture : », suivi de la pile des appels de leur destruction. Copier ce message entier dans le ticket : il dit qui a détruit les entrées.

## Des sonores s'enchaînent sans fondu, ou avec un autre que celui de leur banque

**Symptôme** : un sonore commence ou finit sans fondu, ou avec un fondu qui n'est ni celui de sa banque, ni celui des paramètres du service.

**Cause** : le fondu réglé sur le sonore lui-même l'emporte sur ceux-là. Un fondu de 0 seconde est un réglage comme un autre : il enlève le fondu.

**À vérifier** : dans la fiche du sonore, **Crossfade de début** et **Crossfade de fin**. Cochés, ils sont réglés sur le sonore ; décochés, ils viennent de la banque ou des paramètres du service.

**À faire, selon ce qu'on veut changer** :

- **Un sonore** : décocher **Crossfade de début** et **Crossfade de fin** dans sa fiche, ou, dans les **Paramètres fins de lecture** de la pré-écoute, cliquer sur **Valeurs défaut**, sur la ligne des durées.
- **Les sonores joués par une banque**, sans rien effacer : dans l'encart **Enchainement** de sa fiche, choisir `Imposer à tous les sonores`.
- **Tous les sonores de la base** : `Machin indexer --reset-fades` ([#1225](https://github.com/dascritch/machincast/issues/1225)) efface les fondus réglés sur chacun, avec leurs points et leurs positions. Avec `--sound N`, il ne le fait que pour le sonore N.

Il n'y a pas de retour en arrière, sauf par une sauvegarde. Avec le compte qui lance l'interface :

```bash
Machin backup-db
Machin indexer --reset-fades
```

La réponse, `fondus effacés sur 128 sonores`, donne le nombre de sonores changés. Les silences, les règles de crête, les banques et les paramètres du service restent tels quels. L'antenne suit dès le prochain sonore qu'elle prépare, sans relancer la diffusion ; une fiche déjà ouverte dans l'interface se relit quand on y revient.

Une indexation, même un audit complet, n'efface pas ces fondus : l'indexeur ne change jamais un champ saisi à la main.

## Scénarios à lancer avant une version

Certains scénarios ne tournent ni avec `pytest`, ni avec `bin/Machin dev-test` : ils sont lents, ou ont besoin d'un serveur à part. Ils sont marqués `@release`, et se lancent avant chaque version ([#208](https://github.com/dascritch/machincast/issues/208)), et après toute mise à jour de GStreamer ou de libsoup :

```bash
.venv/bin/pytest -m release
```

Ils demandent les dépendances de test (`./install.sh --dev`, ou `pip install --editable ".[dev]"`, qui installe hypercorn) et `openssl`.

| Fonctionnalité | Ce qu'elle vérifie | Si elle échoue |
| --- | --- | --- |
| `tests/features/http2_stream.feature` ([#278](https://github.com/dascritch/machincast/issues/278)) | Un serveur local sert un flux AAC en HTTP/2, chiffré, qui gèle au bout de 3 secondes. Lu comme le lit MachinCast, il est servi en HTTP/1.1, et le lecteur le signale en erreur au plus 15 secondes après le gel. Lu en HTTP/2, le lecteur ne signale rien, mais la garde de MachinCast voit la voie gelée. | Sur « servi en HTTP/1.1 » ou « en erreur » : `SOUP_FORCE_HTTP1` n'a plus d'effet, la panne ci-dessus peut revenir. Sur « toujours en cours » en HTTP/2 : libsoup signale désormais le gel en HTTP/2, et le passage forcé en HTTP/1.1 peut être reconsidéré, dans un ticket. |
