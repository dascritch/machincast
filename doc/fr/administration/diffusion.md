# Diffusion : Machin player

[Guide d'administration](README.md) › Diffusion

- [Ce que fait Machin player](#ce-que-fait-machin-player)
- [Lancer et arrêter la diffusion](#lancer-et-arrêter-la-diffusion)
- [Simuler la diffusion](#simuler-la-diffusion)
- [État de la diffusion pour l'interface](#état-de-la-diffusion-pour-linterface)
- [Sortie audio](#sortie-audio)
- [Priorité de la diffusion](#priorité-de-la-diffusion)
- [Fichiers AIFF : non pris en charge](#fichiers-aiff--non-pris-en-charge)
- [Historique de diffusion et log](#historique-de-diffusion-et-log)
- [Vérifier le service sur le poste de l'antenne](#vérifier-le-service-sur-le-poste-de-lantenne)

## Ce que fait Machin player

`Machin player` diffuse la grille sur la sortie audio de la configuration, en continu, jusqu'à ce qu'on l'arrête ([#88](https://github.com/dascritch/machincast/issues/88)), fichiers et streams. Il sait aussi simuler une période à l'avance, sans son ni écriture en base (voir [Simuler la diffusion](#simuler-la-diffusion)). Sur un ordinateur dédié à l'antenne, il tourne comme service, `machincast.service` ([INSTALL.md](../../../INSTALL.fr.md#service-de-diffusion)), que l'interface démarre, arrête et redémarre ([Piloter la diffusion depuis l'interface](../utilisateur/antenne.md#piloter-la-diffusion)).

## Lancer et arrêter la diffusion

```bash
Machin player                   # avec le machincast.toml du répertoire de MachinCast
Machin player --config <fichier>
```

- **Base** : `Machin player` diffuse la grille de la base de production (`database.production`), avec le rôle `machincast_player`. Si la base est injoignable, il s'arrête aussitôt avec le code 1 et le message `base de données injoignable`.
- **Sortie** : il joue sur la sortie de `audio.output`, sur le périphérique de l'antenne, `audio.device`. Sans ce périphérique, il refuse de diffuser avec le code 2 et le message `périphérique de l'antenne non renseigné` : le périphérique par défaut pourrait être celui de la pré-écoute. Il se règle dans `machincast.toml` ou dans les [paramètres du service](../utilisateur/prise-en-main.md#page-audio) de l'interface ([#116](https://github.com/dascritch/machincast/issues/116)) ; seule la sortie factice des essais, `dummy`, s'en passe. Si la sortie ne peut pas être créée, il s'arrête avec le code 1 et le message `sortie audio indisponible`. Le périphérique de l'antenne ne doit pas être la sortie par défaut du bureau, et les sons de notification doivent être coupés : sinon, ils passent à l'antenne ([#250](https://github.com/dascritch/machincast/issues/250), [Préparer le poste d'antenne](../../../INSTALL.fr.md#préparer-le-poste-dantenne)).
- **En marche** : il affiche la sortie utilisée, note `démarrage` dans le log (sauf en simulation), puis enchaîne les sonores sans intervention. Chaque passage est écrit dans l'airplay au moment où il commence et où il finit.
- **Arrêt** : `Ctrl-C` dans le terminal, ou le signal `SIGTERM` (arrêt d'un service). Le sonore en cours s'arrête, son passage est terminé dans l'airplay, sans incident, `arrêt` est noté dans le log, et le programme s'arrête avec le code 0.
- **Perte de la base en cours de diffusion** : la sortie se coupe, et le programme s'arrête avec le code 1 et le message `erreur de base de données`.
- **Un seul `Machin player` à la fois** : deux diffusions en même temps joueraient chacune leurs sonores et écriraient chacune leur airplay. Un second `Machin player` lancé sur la même socket d'état est refusé : il s'arrête avec le code 1 et le message `diffusion refusée : … un autre Machin player diffuse déjà`.

## Simuler la diffusion

Pour vérifier une grille avant sa mise à l'antenne, `Machin player` simule ce qu'il diffuserait entre deux dates et heures ([#21](https://github.com/dascritch/machincast/issues/21)) :

```bash
Machin player --simulation "2026-10-20 06:00" "2026-10-20 22:00"
Machin player --simulation "2026-10-20 06:00" "2026-10-21 06:00" --seed 42 --name essai-mardi
```

| Option | Rôle |
| --- | --- |
| `--simulation DEBUT FIN` | Période simulée, en heure du poste : `2026-10-20 20:00`, ou `2026-10-20T20:00:00`. La fin doit suivre le début. |
| `--seed N` | Graine du hasard : la même graine donne la même simulation, tirages aléatoires compris. Sans graine, chaque simulation tire autrement. |
| `--name NOM` | Nom des fichiers produits, sans extension ni `/`. Par défaut, `simulation-` suivi des dates de début et de fin, par exemple `simulation-2026-10-20T0600-2026-10-20T2200`. |
| `--directory REPERTOIRE` | Répertoire où écrire les fichiers produits ([#37](https://github.com/dascritch/machincast/issues/37)). Par défaut, celui de `outputs.csv` de la configuration. L'écran de simulation de l'interface s'en sert pour son répertoire temporaire. |
| `--temporary` | Fichiers produits temporaires : ils ne vont pas dans la [liste des fichiers créés par MachinCast](configuration.md#fichiers-créés-par-machincast) ([#652](https://github.com/dascritch/machincast/issues/652)). L'écran de simulation de l'interface s'en sert, avec `--directory`. Sans elle, les quatre fichiers y sont inscrits, et un fichier du même nom qui n'y est pas n'est jamais remplacé : la simulation s'arrête avec le code 1. |
| `--progress` | Compte sur la sortie standard la part simulée de la période, de 0 à 100, un nombre par ligne ([#996](https://github.com/dascritch/machincast/issues/996)). L'écran de simulation de l'interface en tire sa barre de progression. |

- **Rien n'est écrit en base**, au sens strict : la simulation lit la base de production dans une transaction en lecture seule, où PostgreSQL refuse toute écriture. Elle part de l'état réel, c'est-à-dire la position dans chaque liste, le cycle de chaque banque aléatoire et le nombre de lectures de chaque sonore, puis tient ses propres passages en mémoire. Un sonore qui atteindrait son maximum de lectures pendant la simulation est noté expiré dans la simulation seulement.
- **Aucun son n'est joué**, et la sortie audio n'est pas ouverte : une simulation peut tourner pendant la diffusion, sur le même poste. Elle dure d'autant plus que la période est longue et les sonores courts : quelques secondes au moins pour une journée.
- **Durées** : ce sont celles de la base, mesurées par l'indexation. Un stream n'est pas contacté : la simulation suppose qu'il tient jusqu'à la fin de son événement.
- **Mêmes règles que la diffusion** : priorités, coupures nettes, crossfades, fichiers disparus (incident `fichier introuvable`), blancs (alerte `blanc`).
- **Résultat** : quatre fichiers dans le dossier des sorties (celui de `outputs.csv`, ou celui de `--directory`), pour toute la période :
  - un CSV, avec les colonnes de l'airplay CSV et le texte public ;
  - une playlist `.pls` ;
  - une page HTML, avec la liste des alertes et incidents simulés puis le tableau des passages ;
  - un `.json`, le montage : pour chaque sonore, son instant, la partie jouée de son fichier, ses fondus, son gain et ses effets. L'onglet Simulation de l'interface en tire l'export en son ([#107](https://github.com/dascritch/machincast/issues/107), [Simulation](../utilisateur/grille.md#simulation)).

  Dans la playlist et la page HTML, l'artiste et le titre sont masqués comme sur la page publique (voir [Sorties de la diffusion](configuration.md#sorties-de-la-diffusion)) ; le CSV garde les vrais, et ajoute la colonne du texte que le public lirait ([#878](https://github.com/dascritch/machincast/issues/878)). L'emplacement de chaque fichier, donné partout, permet de vérifier ce qui sera joué. Un fichier du même nom n'est remplacé que s'il est dans la [liste des fichiers créés par MachinCast](configuration.md#fichiers-créés-par-machincast).
- **Messages** : les alertes et incidents simulés s'affichent aussi au fil de l'eau sur la sortie d'erreur, datés et préfixés de `simulation :`. Le bilan, avec le nombre de passages, d'alertes et d'incidents et les chemins des fichiers, s'affiche à la fin.
- **Codes de sortie** : 0 une fois la simulation finie, même avec des alertes ; 1 si la base est injoignable ou si les fichiers ne peuvent pas être écrits ; 2 pour une période ou un nom invalides, ou pour `--seed`, `--name`, `--directory`, `--temporary` ou `--progress` sans `--simulation`.

## État de la diffusion pour l'interface

`Machin player` publie son état sur une socket Unix, que l'interface lit pour afficher ce qui passe à l'antenne ([#20](https://github.com/dascritch/machincast/issues/20)) :

- **Emplacement** : `player.state_socket` dans la configuration, ou par défaut, avec le service de diffusion, `/run/machincast/lecture.sock`, que lisent le service et les comptes du groupe `machincast` ([#381](https://github.com/dascritch/machincast/issues/381)) ; sans lui, `lecture.sock` dans le dossier `machincast` du répertoire d'exécution du compte (`$XDG_RUNTIME_DIR`, en général `/run/user/1000`), que seul le compte qui diffuse peut lire. Elle disparaît à l'arrêt de la diffusion et au redémarrage du poste.
- **Contenu** : l'état de marche (diffusion, blanc ou arrêt), le sonore en cours (emplacement, début, durée, fin prévue, progression), le prochain sonore (emplacement, début et fin prévus, durée, s'il est sain), et les 5 sonores à venir après lui, avec les mêmes informations ([#228](https://github.com/dascritch/machincast/issues/228)). Pour un stream, la durée est inconnue ; sa fin prévue est celle de son événement, où il s'éteint, et le prochain sonore est celui qui reprendra l'antenne à ce moment-là ([#242](https://github.com/dascritch/machincast/issues/242)). Le format, binaire, est décrit dans le [contrat des échanges avec Machin player](../developpement/contrat-player.md).
- **Le prochain sonore annoncé est celui qui passera** : il est choisi dès le début du sonore en cours, même tiré au hasard dans une banque. Il ne change que si un événement coupe la diffusion, si son événement est fini, ou s'il est désactivé ou expiré entre-temps.
- **Les sonores à venir aussi** ([#228](https://github.com/dascritch/machincast/issues/228)) : chacun est choisi à l'heure où il serait demandé, coupures par les événements comprises, et ils passeront dans cet ordre. À chaque changement de sonore, la liste avance d'un cran, et `Machin player` prévoit le cinquième. Sur un imprévu (interruption depuis l'interface, coupure qui n'était pas prévue, grille modifiée, stream tombé, sonore qui n'est plus jouable), elle est recalculée en entier. La prévision n'écrit rien, ni dans l'airplay, ni dans le log.
- **Sain** : un fichier présent, lisible, à l'état `actif`, dont la dernière lecture s'est terminée sans incident. Un stream n'est pas testé : son état sain est inconnu.
- **Demandes** : dans l'autre sens, l'interface y envoie ses demandes d'interruption ([Interrompre l'antenne](../utilisateur/antenne.md#interrompre-lantenne), [#104](https://github.com/dascritch/machincast/issues/104)).

**Lire cet état en clair** ([#1093](https://github.com/dascritch/machincast/issues/1093)) : `Machin status antenna` écrit le dernier état publié, en JSON, avec les champs que décrit le [contrat des échanges avec Machin player](../developpement/contrat-player.md). Elle ne fait que lire : elle n'envoie aucune demande à Machin player.

```bash
Machin status antenna                    # tout l'état
Machin status antenna | jq .current      # le sonore à l'antenne (paquet jq)
```

- Les instants y sont en temps universel, avec un `Z` : `09:30:00Z` est 10 h 30 en France en hiver. Les heures des événements (`wall_start`, `wall_end`) sont celles du poste.
- Un champ absent est inconnu ou sans objet : un stream n'a pas de durée, un sonore qui va jusqu'à sa fin n'a pas de `cut_by`.
- Sans réponse, avec le code 1 : Machin player ne diffuse pas, ou le compte n'est pas dans le groupe `machincast`.

Une socket impossible à créer (dossier sans droit d'écriture, par exemple) est signalée dans le log par l'alerte `socket d'état indisponible` : la diffusion continue sans elle.

La diffusion suit les règles ci-dessous.

## Sortie audio

La sortie audio de l'antenne se règle dans la configuration (`audio.output` : `pipewire`, `pulseaudio`, `alsa`, ou `dummy`, la sortie factice, pour un essai sans son), et `install.sh` vérifie qu'elle peut être créée. Les sonores s'y enchaînent ainsi ([#15](https://github.com/dascritch/machincast/issues/15)) :

- **Crossfade de début** d'un sonore : il monte progressivement, de silencieux à plein volume, pendant ce temps.
- **Crossfade de fin** d'un sonore : le sonore suivant démarre autant avant la fin, et celui-ci s'éteint progressivement pendant ce temps. Les deux se superposent.
- **Les deux crossfades sont nécessaires** : deux sonores ne se superposent que si le premier a un crossfade de fin **et** le second un crossfade de début. Si l'un des deux est à 0, le premier joue jusqu'au bout à plein volume, puis le second démarre aussitôt à plein volume, sans fondu.
- **D'où viennent les crossfades** ([#145](https://github.com/dascritch/machincast/issues/145)) : ceux qu'impose la banque qui a fourni le sonore ; sinon ceux de la fiche du sonore, s'ils y sont paramétrés (0 seconde en est un) ; sinon ceux que la banque applique à défaut ; sinon ceux des [paramètres du service](../utilisateur/prise-en-main.md#page-ajustements-de-sonores), section `[crossfades]` du `machincast.toml` ; sinon aucun. Pour un sonore joué sans ses silences, leur position autour du début et de la fin détectés vient des clés `fade_in_position` et `fade_out_position` de la même section, quelle que soit la banque ([#234](https://github.com/dascritch/machincast/issues/234)).
	Un fondu ne recouvre pas un pic de dynamique ([#823](https://github.com/dascritch/machincast/issues/823)) : la crête de chacune des dix secondes qui suivent le silence du début, et qui précèdent celui de la fin, mesurée par l'audit complet, est comparée au seuil de la fiche du sonore, sinon de `crossfades.peak_limit` (−10 dB par défaut). Le seuil se compte après le gain que le plugin de normalisation du niveau range dans les propriétés du sonore (`applied_gain`). Le fade-in finit avant le premier pic et le fade-out commence après le dernier, sans changer de durée. Si le fondu déborde alors dans le silence, la lecture s'étend pour le jouer en entier quand le silence est détecté automatiquement ; réglé à la main, le silence n'est pas joué, et le fondu commence, ou finit, au volume qu'il aurait à cet instant. La fiche d'une banque peut forcer le fade-in ou le fade-out de ses sonores, sans tenir compte des pics, ou l'interdire. Un sonore dont la crête n'est pas mesurée n'a pas de pic.
- **Coupure nette** : au début d'un événement, le sonore en cours s'arrête aussitôt, sans fondu.
- **Avant de jouer un fichier**, sa date de modification et sa taille sont comparées à celles de l'indexation. Un écart est noté dans le log en alerte `fichier modifié`, et le fichier est quand même joué ; la prochaine indexation, même rapide, le revérifie et met la base à jour. Un fichier disparu n'est pas joué : l'incident `fichier introuvable` est noté dans le log, et la diffusion passe aussitôt au sonore suivant. Le sonore n'est plus proposé pendant une heure, pour ne pas noter le même incident à chaque tour de liste ; la prochaine indexation le passera à l'état `introuvable`.
- **Analyse au dernier moment** ([#181](https://github.com/dascritch/machincast/issues/181)) : au début de chaque sonore, `Machin player` regarde le prochain, ceux à venir, puis les fichiers placés dans la liste des événements des six heures suivantes ([#646](https://github.com/dascritch/machincast/issues/646)). Si l'un d'eux est un fichier sans audit complet depuis la dernière modification de son fichier ([#401](https://github.com/dascritch/machincast/issues/401)) — jamais audité, même s'il a été vérifié par une indexation rapide, audité avant la dernière modification du fichier, ou dont le fichier a changé depuis —, il lance `Machin indexer --full-audit --sound N` sur lui seul, en arrière-plan, sans fenêtre ; ses lignes s'ajoutent au journal de `Machin player`. La diffusion ne l'attend pas : si l'analyse plante, ou n'a pas fini, le sonore est joué à son heure. Elle est notée dans le log, en info `analyse du prochain sonore`. Cette analyse se fait même pendant une indexation rapide ou un audit complet. Deux analyses tournent à la fois, au plus ; un même sonore n'est pas redemandé avant une heure ; un stream n'est jamais analysé.
- **Dans le réglage du son du poste** ([#296](https://github.com/dascritch/machincast/issues/296)) : sous PipeWire ou PulseAudio, l'antenne apparaît comme **MachinCast lecteur**, flux « Antenne », la pré-écoute comme **MachinCast interface**, flux « Pré-écoute », l'écoute de l'antenne pour le vumètre de l'interface comme **MachinCast interface**, flux « Écoute de l'antenne » ([#343](https://github.com/dascritch/machincast/issues/343)), et l'essai de la sortie d'`install.sh` comme **MachinCast installation**, flux « Son de test », avec l'icône de MachinCast, qu'`install.sh` installe dans le thème d'icônes du compte. Sans elle, le réglage du son de Plasma n'y montre qu'une icône générique. Les outils de PipeWire, comme `pw-top` ou `pw-cli ls Node`, nomment les flux de MachinCast de la même façon, plutôt que « python3.14 ». Pour tout autre client du serveur audio, comme celui qui liste les périphériques, `Machin_player` et `Machin_interface` se nomment aussi auprès de GLib, dès leur lancement. Leur configuration de client PipeWire, `src/machincast/pipewire/`, leur donne ce nom dès la connexion ([#1113](https://github.com/dascritch/machincast/issues/1113)) : elle remplace pour eux `client.conf` du système, et les réglages ajoutés dans `client.conf.d` ne valent pas pour MachinCast.
- **L'antenne reste sur son périphérique** ([#345](https://github.com/dascritch/machincast/issues/345)) : sous PipeWire, avec un périphérique d'antenne renseigné (`audio.device`), l'antenne ne joue jamais ailleurs. Si ce périphérique disparaît, l'antenne n'est pas renvoyée sur la sortie par défaut du poste, souvent la pré-écoute : elle attend, et le sonore en cours se met en pause. Dès que le périphérique revient, le sonore reprend où il en était. Le réglage du son du poste ne peut pas non plus déplacer l'antenne vers une autre sortie : pour en changer, modifier `audio.device`. Le VU-mètre écoute de même toujours ce périphérique.
- **Avec le service de diffusion** ([#381](https://github.com/dascritch/machincast/issues/381)) : la carte de l'antenne est au PipeWire du service, cachée aux sessions du poste. Le réglage du son de la session ne la montre plus : son niveau et sa sourdine se règlent dans l'interface, **Fichier → Paramètres du service…**, page **Audio**. Une autre carte choisie, ou la sortie virtuelle, le service lâche l'ancienne aussitôt, sans relancer `install.sh --service` : la pré-écoute peut la prendre, dans **Fichier → Préférences de l'interface…** ([#1103](https://github.com/dascritch/machincast/issues/1103)). Un mot de passe d'administrateur peut être demandé. La sortie `pulseaudio` n'existe pas pour le service : `install.sh --service` la refuse.
- **Les entrées audio** ([#622](https://github.com/dascritch/machincast/issues/622)) : les entrées de carte son que MachinCast peut passer à l'antenne, `audio.inputs`, se choisissent et se nomment dans **Fichier → Paramètres du service…**, page **Audio**. Avec le service, elles sont à son PipeWire, comme la carte de l'antenne : enregistrées, elles lui sont réservées aussitôt, sans relancer `install.sh --service`. `pkexec` lance `python -m machincast.input_reservation --config <configuration>`, qui réécrit `/etc/wireplumber/wireplumber.conf.d/50-machincast.conf` et relance `machincast-wireplumber.service`, puis l'interface relance le WirePlumber de la session. Une entrée que le service n'a pas le dit sur la même page, et **Réserver au service** recommence ([#1250](https://github.com/dascritch/machincast/issues/1250)).
- **Superposition** : pendant un crossfade, deux sonores jouent en même temps. PipeWire et PulseAudio les mélangent toujours. En `alsa`, il faut un périphérique qui mélange, comme `default` ; un périphérique matériel direct (`hw:…`) ne joue qu'un son à la fois.

## Priorité de la diffusion

`Machin player` passe devant les autres applicatifs de MachinCast ([#514](https://github.com/dascritch/machincast/issues/514)) : sur un poste de faible capacité, une indexation ou un audit complet ne doit jamais faire attendre l'antenne.

- **Avec le service de diffusion**, son unité lui donne, ainsi qu'au PipeWire du service, par lequel passe son son, une gentillesse de -10 (`Nice`), la meilleure priorité d'entrées-sorties et un poids processeur et disque dix fois plus grand que celui d'un service ordinaire. L'indexation rapide et les tâches régulières, elles, ont une gentillesse de 10, un poids cinq fois plus petit, et ne lisent le disque que quand personne d'autre ne le demande (classe d'entrées-sorties `idle`). Rien n'est en temps réel : un `Machin player` bloqué ne bloque pas le poste.
- **Sans le service**, une gentillesse négative demande des droits d'administrateur : c'est `Machin indexer` qui s'efface, en se mettant de lui-même à une gentillesse de 10 au moins, et en classe d'entrées-sorties `idle`, qu'il soit lancé à la main, depuis l'interface ou par `Machin player` pour l'[analyse au dernier moment](#sortie-audio), qui sinon hériterait de sa priorité.

## Fichiers AIFF : non pris en charge

MachinCast ne prend pas en charge l'AIFF (`.aiff`, `.aif`) ([#284](https://github.com/dascritch/machincast/issues/284)) : l'indexation ignore ces fichiers, comme une extension inconnue, et le sélecteur de fichiers de l'interface ne les propose plus.

**Pourquoi** : GStreamer, qui décode les sonores, bloque de temps en temps le démarrage d'un fichier AIFF, sans erreur ni son. Ce défaut est déjà référencé et suivi par MachinCast : [#236](https://github.com/dascritch/machincast/issues/236), [#280](https://github.com/dascritch/machincast/issues/280), [#281](https://github.com/dascritch/machincast/issues/281) et [#284](https://github.com/dascritch/machincast/issues/284). Il ne vient ni du fichier, ni de MachinCast : il se reproduit sans MachinCast, sur des AIFF sains, avec GStreamer 1.24 comme avec 1.28, celui d'Ubuntu 26.04. Il touche la vérification de l'indexation (`decodebin`, 44 démarrages bloqués sur 1 000). Le décodeur de l'AIFF, `aiffparse`, fait partie des greffons « bad » de GStreamer, ceux qu'il juge encore peu éprouvés.

**Les AIFF déjà en base** y restent, dans leurs banques : ils se jouent, et l'audit complet les vérifie encore, mais sans garantie. Un lecteur qui ne démarre pas est relancé après 2 secondes ([#1202](https://github.com/dascritch/machincast/issues/1202)), puis remplacé après 10 secondes par le sonore suivant, avec l'incident `lecture bloquée` ([#281](https://github.com/dascritch/machincast/issues/281)). La vérification reprend un décodage bloqué jusqu'à six fois ([#280](https://github.com/dascritch/machincast/issues/280)). Pour les garder à l'antenne durablement, les convertir dans un format pris en charge, FLAC ou WAV, sans perte : MachinCast ne modifie jamais un fichier sonore, l'AIFF compris ([#96](https://github.com/dascritch/machincast/issues/96)).

Les mesures, et l'état des signalements chez GStreamer et ailleurs, sont dans [le guide du poste de développement](../developpement/poste.md#mesurer-les-blocages-de-gstreamer).

## Historique de diffusion et log

Chaque passage à l'antenne est noté dans l'historique de diffusion, l'**airplay** ([#17](https://github.com/dascritch/machincast/issues/17)) :

- une ligne par passage, son début, puis sa fin, vide tant qu'il joue ([#674](https://github.com/dascritch/machincast/issues/674)) ;
- l'emplacement, l'artiste et le titre du sonore, **tels qu'ils étaient au moment du passage**, même s'ils sont modifiés ensuite ou si le sonore est supprimé ;
- la banque qui a fourni le sonore, l'événement et l'élément de sa liste ;
- à la fin du passage, la durée effectivement diffusée, et si la lecture s'est déroulée sans incident. Un sonore coupé net par le début d'un événement n'est pas un incident.

Un passage resté sans fin, Machin player arrêté brutalement (coupure de courant, processus tué), est fermé au démarrage suivant, avant toute autre action : il finit au plus tard à la fin de son sonore, et le log note l'incident **player interrompu**.

Le **log** note les opérations du binaire lecture, avec leur heure, leur niveau et ce qu'elles concernent (sonore, banque, événement) :

| Nature | Niveau | Quand |
| --- | --- | --- |
| `démarrage` | info | `Machin player` démarre la diffusion ; le message donne sa version, son numéro de processus et ses options ([#342](https://github.com/dascritch/machincast/issues/342)). |
| `fin` | info ou incident | `Machin player` a fini, avec son code de sortie : info pour 0, incident pour 1 (une erreur l'a arrêté) ou 2 (configuration ou sortie son invalide). |
| `plantage probable` | incident | Au démarrage : la diffusion précédente n'a pas noté sa fin (tuée, privée de courant) ; le message donne le chemin de son [rapport de crash](commandes.md#rapports-de-crash), s'il y en a un. |
| `arrêt` | info | `Machin player` arrête la diffusion, sur `Ctrl-C` ou `SIGTERM`. |
| `coupure nette` | info | Un événement commence et coupe le sonore en cours. |
| `interruption manuelle` | info | Depuis l'interface ou le cartouchier de l'intranet, le sonore, la séquence ou l'événement en cours a été sauté, recommencé, ou coupé par le fil musical, par un secours ou par un feed ([Interrompre l'antenne](../utilisateur/antenne.md#interrompre-lantenne)) ; le message dit lequel, par exemple `du sonore « Café à minuit »`. Le sonore coupé s'éteint pendant le crossfade de fin par défaut de la configuration, ou net sans lui. |
| `insertion manuelle` | info | Une séquence, le sonore d'une banque ou un sonore a été inséré après celui qui jouait, depuis l'interface ou le cartouchier ; le message dit quoi, après quoi, et s'il est entouré d'un blanc de 5 secondes. |
| `interruption manuelle ignorée`, `avance ignorée`, `insertion ignorée` | alerte | Une demande de l'intranet n'a pas pu être suivie ([#593](https://github.com/dascritch/machincast/issues/593)) ; le message donne la raison, comme `aucune séquence à l'antenne`. Une demande de l'interface, elle, ne laisse sa raison que dans le journal du binaire. |
| `événement avancé` | info | Depuis l'interface, l'événement suivant a été avancé : il a pris l'antenne aussitôt, jusqu'à sa fin prévue ([#257](https://github.com/dascritch/machincast/issues/257), [Interrompre l'antenne](../utilisateur/antenne.md#interrompre-lantenne)). Le message dit lequel et quand il était prévu : `de l'événement « Journal », prévu le 14/10/2026 à 20:30`. Une demande ignorée ne laisse pas de ligne, mais le journal du binaire dit pourquoi : `avance ignorée : aucun événement suivant`, ou `avance ignorée : l'événement suivant est « Journal », pas « Concert »` quand la grille a changé depuis l'affichage. |
| `blanc` | alerte | Rien à diffuser : un blanc à l'antenne. |
| `analyse du prochain sonore` | info | Le prochain sonore n'a pas été vérifié en entier, ou son fichier a changé : `Machin indexer` l'analyse en arrière-plan ([Sortie audio](#sortie-audio)). |
| `analyse impossible` | alerte | `Machin indexer` n'a pas pu être lancé pour le prochain sonore ; le message donne l'erreur. Le sonore est joué quand même. |
| `fichier modifié` | alerte | Le fichier a changé depuis l'indexation ; il est quand même joué. |
| `fichier illisible` | alerte | Le compte du service n'a pas le droit de lire le fichier ; il n'est pas joué ([Machin grant-read](commandes.md#lecture-par-le-service-de-diffusion--machin-grant-read)). |
| `fichier introuvable` | incident | Le fichier a disparu ; il n'est pas joué. |
| `lecture interrompue` | incident | La lecture d'un fichier s'est arrêtée sur une erreur, dont le message est noté. |
| `lecture bloquée` | incident | Le lecteur d'un fichier n'a rien joué 10 secondes après son démarrage, même relancé au bout de 2 secondes ; le sonore suivant est joué ([#281](https://github.com/dascritch/machincast/issues/281)). Chaque relance est dans le journal de `Machin_player`, « aucun son 2 s après son démarrage, lecture relancée » ([#1202](https://github.com/dascritch/machincast/issues/1202)) : si elles sont fréquentes, le poste est trop chargé. Pour un AIFF, voir [Fichiers AIFF : non pris en charge](#fichiers-aiff--non-pris-en-charge). Fortuit : le sonore rejoue normalement ensuite. |
| `blanc dans un sonore` | incident | Le sonore en cours ne donne plus de son : il est resté 10 secondes sous -90 dB crête ([#122](https://github.com/dascritch/machincast/issues/122), section `[dead_air]` de `machincast.toml`, réglable dans les [paramètres du service](../utilisateur/prise-en-main.md#page-audio), page « Audio »). Le message donne l'emplacement, la durée, où commence le blanc dans le fichier et son niveau moyen : `…/jingle.flac : blanc de 10 s à 1:23,4 du sonore, niveau moyen -95,2 dB`, ou `silence numérique` pour un fichier vide de tout son. Sans passage au secours, le sonore continue. Avec, un fichier laisse aussitôt l'antenne au sonore suivant (`, le sonore suivant est joué`), son passage terminé en incident ; un stream la laisse à son événement de secours, ou à l'événement inférieur, et la reprend dès que son son revient, avec l'incident `reprise du flux`. À ne pas confondre avec l'alerte `blanc`, rien à diffuser. |
| `flux tombé` | incident | Le flux d'un stream ne répond pas, s'est arrêté avant la fin de son événement, ou ne donne plus de son depuis 10 secondes, sa connexion ouverte ([#278](https://github.com/dascritch/machincast/issues/278)) ; le message donne l'adresse et l'erreur, ou « plus de son depuis 10 secondes, sans erreur du lecteur ». Voir [TROUBLESHOOTING.md](../../../TROUBLESHOOTING.fr.md#un-stream-tombe-mais-lantenne-reste-sur-un-blanc). |
| `adresse de flux sans son` | alerte | Une adresse d'un feed ne donne aucun son : l'adresse de secours suivante est essayée ([#805](https://github.com/dascritch/machincast/issues/805)) ; le message donne les deux. |
| `reprise du flux` | incident | Le flux d'un stream tombé, ou en blanc, est revenu, et le stream reprend l'antenne ; le message donne l'adresse et la durée de la panne. |
| `sonore activé` | info | La date de début de diffusion d'un sonore `programmé` est venue : il devient `actif` ([#962](https://github.com/dascritch/machincast/issues/962)) ; le message donne cette date. |
| `sonore expiré` | info | Un sonore a atteint son maximum de lectures ou la fin de sa période de diffusion ; le message donne la cause. |
| `socket d'état indisponible` | alerte | La socket d'état ne peut pas être créée ; la diffusion continue sans elle. |
| `sortie inaccessible` | alerte | Une sortie (CSV, .pls ou page HTML) ne peut pas être écrite ; le message donne le chemin et l'erreur. |
| `élément sauté` | info | Un élément rappelle la banque « ne pas répéter » qui vient de passer : il est sauté. Le message donne la banque et la position de l'élément. |
| `événement terminé plus tôt` | alerte | Une émission ou un spécial n'a plus rien de jouable une fois la banque « ne pas répéter » sautée : il se termine, et l'événement en dessous reprend. |
| `début d'événement`, `fin d'événement` | info | Un événement prend l'antenne, avec son premier sonore, ou la laisse, quand un sonore d'un autre événement commence, ou à l'arrêt de `Machin player` ([#153](https://github.com/dascritch/machincast/issues/153)). Le message donne son nom, sa priorité et ses heures : « « Journal », émission, de 20:00 à 20:30 ». Un blanc ne termine pas l'événement. Une émission qui prête son nom au fil musical ([#399](https://github.com/dascritch/machincast/issues/399)) prend l'antenne dès son heure, même pendant un sonore du fil musical : « « Matinale », émission, de 20:00 à 20:30, qui prête son nom à « Continue » » ; le fil musical, qui la reprend à sa fin, a de nouveau son début d'événement. |
| `début de séquence`, `fin de séquence` | info | De même pour une séquence : « « Pub », dans « Continue » ». Une séquence qui revient aussitôt recommence. |
| `reconnexion abandonnée` | info | L'événement d'un stream tombé n'est plus à l'antenne : plus de tentative de reconnexion. |

L'airplay et le log ne sont jamais modifiés ni effacés par le binaire lecture : il ne peut qu'y ajouter des lignes.

## Vérifier le service sur le poste de l'antenne

Le service de diffusion tourne sous son propre compte, `machincast`, avec son PipeWire ([#381](https://github.com/dascritch/machincast/issues/381), [Service de diffusion](../../../INSTALL.fr.md#service-de-diffusion)). Les scénarios éprouvent chaque morceau à part ; sur le poste, après `./install.sh --service`, ces vérifications se font à la main, dans l'ordre.

1. **Avant** : arrêter tout `Machin player` lancé à la main, puis `./install.sh --simulation --service`, qui montre les commandes sans les lancer. Puis `./install.sh --service` : il dit que le poste devient dédié à l'antenne et le demande ; depuis un répertoire personnel, il propose de déplacer MachinCast vers `/opt/machincast`, puis reprend depuis là ; il liste les sonores de la base dans un répertoire personnel, et propose de les déplacer dans `/home/machincast`. Vérifier ensuite `ls -ld ~` : ses droits n'ont pas changé, sans `+` ; `ls -l ~/machincast` est un lien vers `/opt/machincast`.
2. **Groupe** : fermer la session, puis la rouvrir. `id -nG` doit citer `machincast`.
3. **Redémarrer le poste**, sans ouvrir de session : le service démarre seul. Puis, une session ouverte :

	```bash
	systemctl status machincast-pipewire.service machincast-wireplumber.service machincast.service machincast-cast.service
	ls -l /run/machincast            # pipewire-0 et lecture.sock, au groupe machincast
	Machin logs                       # la diffusion, en direct
	tail /var/log/machincast/Machin_player.log
	```

4. **Carte de l'antenne** : `PIPEWIRE_RUNTIME_DIR=/run/machincast wpctl status` liste les cartes du service, celle de l'antenne comprise ; `wpctl status`, celles de la session, sans elle. Le son de l'antenne sort de sa carte.
5. **Interface** : `Machin interface` ; la barre d'état ne dit plus `Installation non définitive`. Le VU-mètre de l'antenne bouge, et son infobulle nomme « PipeWire du service de diffusion ». La pré-écoute de l'antenne s'entend sur la carte de pré-écoute. **Fichier → Paramètres du service…**, page **Audio** : la carte de l'antenne y est, grisée pendant la diffusion.
6. **Pilotage** : menu **Diffusion**, arrêter, puis redémarrer le service, avec le mot de passe d'un administrateur.
7. **Protection du poste** ([#448](https://github.com/dascritch/machincast/issues/448)) : éteindre ou mettre en veille depuis le menu du bureau demande le mot de passe d'un administrateur, et l'écran de connexion ne propose plus de l'éteindre ; un appui bref sur le bouton d'alimentation ne fait rien. `systemctl is-enabled ctrl-alt-del.target` répond `masked`.
8. **Lecture des sonores** : `Machin grant-read` doit finir par le code 0 (`echo $?`). Ajouter à une banque un répertoire de `~` : l'interface le refuse. Un répertoire de `/home/machincast` : accepté sans question. `Machin grant-read ~/Musique` part en échec, sans rien changer.
9. **Priorité** ([#514](https://github.com/dascritch/machincast/issues/514)) : `ps -o ni,cls,args -u machincast` donne `-10` à `Machin player` et à `pipewire` ; pendant une indexation, `ps -o ni,args -C Machin_indexer` donne `10`.
10. **Plantage** : `sudo systemctl kill --signal=SIGSEGV machincast.service` ; le service redémarre 5 secondes plus tard, et un rapport s'ajoute dans `/var/log/machincast/crash-dump`, lisible depuis la session.
	Avec le plugin de diffusion en stream ([#1123](https://github.com/dascritch/machincast/issues/1123)), les auditeurs entendent une coupure, mais restent connectés.
	`sudo systemctl kill --signal=SIGKILL machincast-cast.service` coupe les streams, qui reprennent quelques secondes plus tard ; l'antenne ne bouge pas.
11. **Diffusion figée** ([#1131](https://github.com/dascritch/machincast/issues/1131)) : `sudo systemctl kill --signal=SIGSTOP machincast.service` ; l'antenne se tait, et revient seule en une minute ; `journalctl --unit=machincast.service` dit `Watchdog timeout`. Ubuntu y ajoute en rouge la pile de chaque programme tué, `bash`, `pw-cli` et `python3` (`systemd-coredump`) : c'est attendu.
12. **Retrait**, si besoin : `./install.sh --remove-service`, puis `wpctl status` montre de nouveau la carte de l'antenne dans la session ; `getent passwd machincast` ne répond plus rien ; le poste s'éteint de nouveau sans mot de passe ; les logs restent dans `/var/log/machincast`.

Un échec à une étape : `journalctl --unit=machincast-pipewire.service --unit=machincast-wireplumber.service --unit=machincast.service --unit=machincast-cast.service --boot` dit pourquoi.
