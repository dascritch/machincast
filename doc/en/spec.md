# MachinCast — Functional specification

Revised version of 14 October 2026, resulting from the review of the initial specification.

MachinCast is an automated sound broadcasting system for radio.
It provides an on-air thread that can be broadcast outside the live shows, from banks of sounds and timed events.
It runs under Linux (Ubuntu LTS).

This page is the table of contents of the specification ([#987](https://github.com/dascritch/machincast/issues/987)): each chapter has its page, and each subsection of chapters 8 and 14, the longest ones, has its own.
The number of a reference leads to the page: « § 8.3 » starts the name of the file `spec/8-interface-graphique/8.3-ecran-sonore.md`; « § 4.7 » is a section of chapter 4, `spec/4-ordonnancement.md`.

## 1. Vocabulary

[The words of the trade](spec/1-vocabulaire.md): sound, bank, event, sequence, background programming, airplay, playlist, feed, silence, dead air.

## 2. Components

[The executables and their role](spec/2-composants.md), the communication between them, the crash reports and the language of the messages.

## 3. Database

[The data model](spec/3-base-de-donnees.md): the tables, column by column (§ 3.1), the PostgreSQL roles and their privileges (§ 3.2).

## 4. Scheduling rules

[What goes on air, and when](spec/4-ordonnancement.md): the active event (§ 4.1), the transitions (§ 4.2), the playlist of an event (§ 4.3), the choice of a sound in a bank (§ 4.4), the playable (§ 4.5) and « sound » (§ 4.6) sound, the streams (§ 4.7), the public metadata and their hiding (§ 4.8), the manual interruption (§ 4.9), the immediate playlist (§ 4.10).

## 5. Playing binary

[`Machin_player`](spec/5-binaire-lecture.md): the audio playing (§ 5.1), the writes in the database (§ 5.2), the output modules (§ 5.3), the state socket (§ 5.4), the simulation mode (§ 5.5).

## 6. Indexing binary

[`Machin_indexer`](spec/6-binaire-indexation.md): its modes (§ 6.0), the check of the sounds (§ 6.1), the indexing of the directories of banks and the reading of the tags (§ 6.2), its outputs (§ 6.3).

## 7. Machin wrapper

[The `Machin` command](spec/7-wrapper.md): its options, its subcommands, its exit codes, and the maintenance programs of the database.

## 8. Graphical interface

[`Machin_interface`](spec/8-interface-graphique/README.md): the rules common to all the screens, then the list of the pages, one per screen or per function.

## 9. Configuration

[The `machincast.toml` file](spec/9-configuration.md), key by key.

## 10. Installation and deployment

[`install.sh`](spec/10-installation.md), the list of the files created by MachinCast and the broadcast service.

## 11. Future developments

[What is postponed, and why](spec/11-developpements-ulterieurs.md).

## 12. Points to confirm

[The pending points, and the settled ones](spec/12-points-a-confirmer.md).

## 13. Intranet and API

[`Machin_webserver`](spec/13-intranet-et-api.md): the HTTPS server (§ 13.1), the login validated at the desk (§ 13.2), the REST API v1 (§ 13.3), the template and the live home page (§ 13.4), the calendar and the documentation (§ 13.5).

## 14. Plugins

[The plugins](spec/14-plugins/README.md): the list of the pages, the foundation and the extension points, then one per plugin.
