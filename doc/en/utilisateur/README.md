# On-air guide

*[Version française](../../fr/utilisateur/README.md)*

This guide is for the on-air team: programmers, presenters, station managers. It explains what MachinCast puts on air, and how to use it from its graphical interface, **Machin interface**. It needs neither a terminal nor technical knowledge.

Installing the computer, the commands and the configuration are in the [administration guide](../administration/README.md).

![The On air tab of MachinCast: the time, the current sound, the next one, the on-air VU meter and the history of the last hours](../captures/accueil.png)

## The air in a few words

MachinCast runs the station on its own, outside live shows, from four kinds of elements:

- a **sound** is an audio file (a song, a jingle, an advert) or a **stream**, an audio feed received over the Internet, such as an outside broadcast;
- a **bank** is a pool of sounds, for instance « Music heavy rotation »: each time it is called, it provides **a single one**, in order or at random;
- a **sequence** is a series of sounds and banks played in one block, like an advertising break;
- an **event** is a slot of the schedule, with its list: a **background programming**, which holds the air when nothing else is planned, a **show** or a **special**, which take over at their time.

At any moment, a single event is on air; it plays its list, element after element. The details are in [What goes on air](antenne.md).

## Contents

1. [Getting to know the interface](prise-en-main.md): the window, the On air tab, the tabs, the menus, the preferences, the search.
2. [What goes on air](antenne.md): which event, which sound, the transitions, the streams, controlling and interrupting the broadcast, the history and the incidents.
3. [Programming the schedule](grille.md): the events, the sequences, the calendar and the simulation.
4. [Sounds, banks and feeds](sonores.md): adding sounds, their states, their cards, the pre-listen, the banks and their indexing.
5. [Lists and actions](listes.md): the lists, acting on several elements, duplicating, deleting.
6. [Following the air from another computer](intranet.md): the intranet, on a computer, a tablet or a phone.
7. [Plugins](#plugins): what they add, and their guides.
8. Help of each tab, given by **Help → Help on …**: [On air](aide/antenne.md), lists of the [sounds](aide/liste-sonores.md), [banks](aide/liste-banques.md), [sequences](aide/liste-sequences.md), [events](aide/liste-evenements.md) and [feeds](aide/liste-feeds.md), cards of a [sound](aide/fiche-sonore.md), a [bank](aide/fiche-banque.md), a [sequence](aide/fiche-sequence.md), an [event](aide/fiche-evenement.md) and a [feed](aide/fiche-feed.md), [hour grid](aide/grille.md), [simulation](aide/simulation.md), [transitions](aide/enchainements.md), [Airplay](aide/airplay.md), [API](aide/api.md), [search](aide/recherche.md) and [Incidents](aide/incidents.md).

## Plugins

A plugin adds a function to MachinCast; the administrator of the computer enables it in the **Broadcast service settings…**, « Plugins » tab ([ticking them](prise-en-main.md#plugins-page)).
Once enabled, it often has its window, in the **Plugins** menu, and adds its settings to the cards or its entries to the menus.
Each has its guide:

| Plugin | What it does |
| --- | --- |
| [Alternating shows](../../../plugins/alternation/doc/alternance.en.md) | Shows that share the same slot, one per week of the month. |
| [Reruns](../../../plugins/rerun/doc/rediffusion.en.md) | Play again the previous session of a show or a special, its same sounds or its list. |
| [Breaking event towards a feed](../../../plugins/breaking_feed/doc/imprevu.en.md) | Cut the air at once towards a feed, from the « Cut » submenu. |
| [Streaming](../../../plugins/streaming/doc/stream.en.md) | Send the air to Icecast relays. |
| [Calendar](../../../plugins/calendar/doc/calendrier.en.md) | The planning of the coming weeks, to print. |
| [LibreOffice and Excel spreadsheets](../../../plugins/spreadsheets/doc/tableurs.en.md) | Export a table, the airplay or a simulation as `.ods` or `.xlsx`. |
| [Show colours](../../../plugins/color_the_shows/doc/couleurs.en.md) | The colours of the shows, by genre or by priority. |
| [Coloured banks](../../../plugins/color_the_banks/doc/couleurs-des-banques.en.md) | A colour for each bank, in the tables and on the on-air timeline. |
| [Metadata](../../../plugins/metadata/doc/metadonnees.en.md) | Links, texts, e-mail addresses and images of the shows and of the radio. |
| [Push](../../../plugins/push/doc/push.en.md) | The information of the air, pushed towards the partners of the radio. |
| [PHP implant for Push](../../../plugins/php_implant/doc/implant-php.en.md) | A sending mode of Push: a small PHP script drops the documents onto a website. |
| [Bluesky for Push](../../../plugins/push_bluesky/doc/bluesky.en.md) | A sending mode of Push: a public message on Bluesky. |
| [E-mail for Push](../../../plugins/push_email/doc/e-mail.en.md) | A sending mode of Push: by e-mail. |
| [Directory for Push](../../../plugins/push_filesystem/doc/repertoire.en.md) | A sending mode of Push: into a directory of the computer, or of an NFS share. |
| [Mastodon for Push](../../../plugins/push_mastodon/doc/mastodon.en.md) | A sending mode of Push: a message on Mastodon. |
| [S3 storage for Push](../../../plugins/push_s3/doc/s3.en.md) | A sending mode of Push: into an S3 storage, of AWS or compatible. |
| [Windows share for Push](../../../plugins/push_samba/doc/samba.en.md) | A sending mode of Push: onto a Windows or Samba share. |
| [SFTP for Push](../../../plugins/push_sftp/doc/sftp.en.md) | A sending mode of Push: onto a server, over SFTP. |
| [Signal for Push](../../../plugins/push_signal/doc/signal.en.md) | A sending mode of Push: a Signal message, through a gateway. |
| [Slack for Push](../../../plugins/push_slack/doc/slack.en.md) | A sending mode of Push: a message in a Slack channel. |
| [Cartwall](../../../plugins/cartwall/doc/cartouchier.en.md) | Touch buttons, in the intranet, that act on the air. |
| [Loudness normalisation](../../../plugins/loudness_normalization/doc/normalisation.en.md) | The level of the sounds brought to the same loudness. |
| [Live recording](../../../plugins/live_recording/doc/enregistrement-du-direct.en.md) | Keeping a trace of a feed or an audio input, to edit it or broadcast it again. |
| [Tags](../../../plugins/tags/doc/etiquettes.en.md) | Describe the sounds in your own words: genre, mood, tempo. |
| [Regular station ID](../../../plugins/timely_station_id/doc/station-id.en.md) | A station ID about every quarter of an hour. |
| [Rotation audit](../../../plugins/rotation_audit/doc/rotations.en.md) | The time between two plays of the same title of each bank, compared to the aimed rotation. |
| [Backup reminder](../../../plugins/backup_reminder/doc/rappel-pra.en.md) | A banner that reminds you to redo the exports of the database and of the parameters. |
| [Bank as an emoji](../../../plugins/bank_as_an_emoji/doc/banque-emoji.en.md) | An emoji at the start of the name of a bank. |
| [Spectrum wave](../../../plugins/spectrum_wave/doc/arc-en-ciel.en.md) | The waveform coloured by the frequencies of the sound. |

Other plugins add nothing new: they show, or hide, a function of MachinCast, to keep the interface simple.
**If a tab or a field this guide mentions does not appear**, most often its plugin is not enabled:

| Plugin | What it shows |
| --- | --- |
| [Feeds](../../../plugins/feed/doc/feed.en.md) | The **Feeds** tab and the cards of the feeds. They stay shown if a feed already exists. |
| [Simulations](../../../plugins/simulation/doc/simulation.en.md) | The **Simulation** tab. |
| [Mix adjustments](../../../plugins/crossfades/doc/enchainements.en.md) | The **Transitions** tab, to see, hear and adjust how one sound follows another. |
| [Public titling](../../../plugins/public_title/doc/titrage-public.en.md) | The **Public name** and **Artist and title** fields of the cards. |
| [API](../../../plugins/api/doc/api.en.md) | The **API** tab, and the **Intranet** page of the service settings. |
| [Web space](../../../plugins/web_space/doc/web-space.en.md) | The pages of the [intranet](intranet.md). |

## One rule to remember: files are never touched

MachinCast only **reads** the sound files. It never deletes, renames, moves or replaces them, nor writes to them, whatever is done in the interface:

- disabling a sound, deleting it from the database, removing it from a bank leaves its file in place, intact;
- deleting a bank leaves its directories and their files;
- a file dropped into the interface is only referenced, where it is, without a copy.

Deleting or moving a file remains a human decision, taken outside MachinCast, for instance in the computer's file manager.

## An idea, a problem?

This guide is that of MachinCast 0.9.4, ahead of 1.0; **Help → Version** gives what is new.

**Help → Report a problem…** opens the [MachinCast tickets](https://github.com/dascritch/machincast/issues).
