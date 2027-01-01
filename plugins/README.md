# Plugins

Each directory here is a MachinCast plugin, enabled in `machincast.toml`, section `[plugins]`
([#348](https://github.com/dascritch/machincast/issues/348)).
How to write one: [doc/fr/developpement/plugins.md](../doc/fr/developpement/plugins.md).

## Plugins

- [alternation](alternation/README.md): the shows in alternation, which share the same slot, one per week of the month ([#609](https://github.com/dascritch/machincast/issues/609)).
- [api](api/README.md): the intranet and its API, the « API » tab of the accounts and the « Intranet » page of the service settings; without it, Machin webserver does not start ([#374](https://github.com/dascritch/machincast/issues/374)).
- [backup_reminder](backup_reminder/README.md): “Backup reminder”, a banner that reminds you to redo the exports of the database and of the parameters, and to copy the sounds off the computer ([#828](https://github.com/dascritch/machincast/issues/828)).
- [bank_as_an_emoji](bank_as_an_emoji/README.md): an emoji at the start of the internal name of a bank, chosen in its card ([#505](https://github.com/dascritch/machincast/issues/505)).
- [breaking_feed](breaking_feed/README.md): cut the antenna towards a feed at once, as a breaking event, until the next show, for some hours, or until the feed stops ([#473](https://github.com/dascritch/machincast/issues/473)).
- [calendar](calendar/README.md): the schedule of the coming weeks, exported to print it, by week or by day, in PDF, HTML or CSV ([#662](https://github.com/dascritch/machincast/issues/662)).
- [cartwall](cartwall/README.md): the cartwall, touch buttons in Machin webserver that act on the antenna ([#512](https://github.com/dascritch/machincast/issues/512)).
- [color_the_banks](color_the_banks/README.en.md): “Coloured banks”, a colour for each bank, in the tables of the interface and on the timeline of the On-air tab ([#1312](https://github.com/dascritch/machincast/issues/1312)).
- [color_the_shows](color_the_shows/README.md): the colours of the shows by genre, or by priority, in the calendars and the airplay tables ([#628](https://github.com/dascritch/machincast/issues/628)).
- [crossfades](crossfades/README.md): « Mix adjustments », the « Transitions » tab, to see, hear and adjust how one sound follows another on air ([#1006](https://github.com/dascritch/machincast/issues/1006)).
- [feed](feed/README.md): the « Feeds » tab and their card, to use external feeds as a sound source ([#374](https://github.com/dascritch/machincast/issues/374)).
- [live_recording](live_recording/README.en.md): “Live recording”, the feeds and the audio inputs recorded while they are on air, from their source, without the processing of the antenna ([#733](https://github.com/dascritch/machincast/issues/733)).
- [loudness_normalization](loudness_normalization/README.md): the software normalisation of the loudness of the sounds, EBU R128, under a peak ceiling ([#43](https://github.com/dascritch/machincast/issues/43)).
- [metadata](metadata/README.md): the metadata of the shows and of the station, links, texts, e-mail addresses and images, published by push and in the exported calendars ([#649](https://github.com/dascritch/machincast/issues/649)).
- [php_implant](php_implant/README.en.md): one more sending mode for push, a small PHP script placed on a website, which drops the documents there ([#665](https://github.com/dascritch/machincast/issues/665), [#1138](https://github.com/dascritch/machincast/issues/1138)).
- [public_title](public_title/README.md): the hiding of the artist and title and the public name, on the cards ([#374](https://github.com/dascritch/machincast/issues/374)).
- [push](push/README.md): the on-air information, event and title, pushed to the partners of the station at each change, from a Jinja2 template, over HTTP ([#123](https://github.com/dascritch/machincast/issues/123)).
- [push_bluesky](push_bluesky/README.en.md): one more sending mode for push, a public message on Bluesky ([#684](https://github.com/dascritch/machincast/issues/684)).
- [push_email](push_email/README.en.md): one more sending mode for push, by e-mail, the documents in the text or as attachments ([#683](https://github.com/dascritch/machincast/issues/683)).
- [push_filesystem](push_filesystem/README.en.md): one more sending mode for push, into a directory of the computer or of an NFS share mounted there ([#681](https://github.com/dascritch/machincast/issues/681)).
- [push_mastodon](push_mastodon/README.en.md): one more sending mode for push, a message on Mastodon ([#685](https://github.com/dascritch/machincast/issues/685)).
- [push_s3](push_s3/README.en.md): one more sending mode for push, into an S3 storage, that of AWS or a compatible one ([#682](https://github.com/dascritch/machincast/issues/682)).
- [push_samba](push_samba/README.en.md): one more sending mode for push, onto a Windows or Samba share, without mounting it ([#680](https://github.com/dascritch/machincast/issues/680)).
- [push_sftp](push_sftp/README.en.md): one more sending mode for push, onto a server, over SFTP ([#679](https://github.com/dascritch/machincast/issues/679)).
- [push_signal](push_signal/README.en.md): one more sending mode for push, a Signal message to people or to a group, through a gateway ([#686](https://github.com/dascritch/machincast/issues/686)).
- [push_slack](push_slack/README.en.md): one more sending mode for push, a message in a Slack channel, through a webhook ([#395](https://github.com/dascritch/machincast/issues/395)).
- [simulation](simulation/README.md): the « Simulation » tab, to simulate the antenna and the programming ([#374](https://github.com/dascritch/machincast/issues/374)).
- [spectrum_wave](spectrum_wave/README.md): the waveform of the sounds coloured by their frequencies, bass in red, mids in green, treble in blue ([#807](https://github.com/dascritch/machincast/issues/807)).
- [rerun](rerun/README.md): the reruns, which replay the previous session of a show or a special, its same sounds or its list ([#664](https://github.com/dascritch/machincast/issues/664)).
- [rotation_audit](rotation_audit/README.md): the audit of the rotations, the estimated time between two plays of a same title of each bank, compared to the targeted rotation, warned in the card of the bank ([#433](https://github.com/dascritch/machincast/issues/433)).
- [spreadsheets](spreadsheets/README.md): the table exports as LibreOffice and Excel workbooks, with the columns and the colours of the other plugins ([#391](https://github.com/dascritch/machincast/issues/391)).
- [streaming](streaming/README.md): the on-air sound streamed to Icecast relays, in MP3, Ogg Vorbis or AAC, with the public text of each sound as the title ([#386](https://github.com/dascritch/machincast/issues/386)).
- [tags](tags/README.en.md): tags on the sounds, in your own words, by type: mood, genre, tempo ([#385](https://github.com/dascritch/machincast/issues/385)).
- [timely_station_id](timely_station_id/README.md): a station ID about every quarter of an hour, whatever the length of the songs ([#460](https://github.com/dascritch/machincast/issues/460)).
- [web_space](web_space/README.md): the pages of the private web space (home, calendar, documentation) ([#374](https://github.com/dascritch/machincast/issues/374)).
