# Pushing the information of the antenna

Our partners display what the station broadcasts: the RDS provider on FM and DAB+ receivers, a website, an app.
The « Push » plugin sends them, at each change of event or title, the documents that one writes oneself, XML, JSON, HTML or text, and files of the computer, such as the image of the current show ([#123](https://github.com/dascritch/machincast/issues/123)).
It also publishes the grid of the shows, as a calendar or as an HTML table, at each change of the grid ([#303](https://github.com/dascritch/machincast/issues/303)).

**Plugins** menu, **Push**. Two tabs, two notions, to set in this order; in each, the form only appears once a destination or a publication is created, or chosen in the list:

- a **destination** says where and how to send: an address at a partner's, or a PHP implant placed on our website;
- a **publication** says what to send, and when: its documents, its trigger, and the destinations that receive them.

A same destination serves several publications: a single implant receives the on-air document, and the calendar of the grid ([#303](https://github.com/dascritch/machincast/issues/303)).

## Creating a destination

**Destinations** tab.

1. **New destination…**, then the name one gives it to find one's way, for example « site web » or « RDS FM »; it is changed afterwards in the **Name** field.
2. Set:
	- **Sending mode**: **HTTP**, towards the address of a partner, **PHP implant** (below), or **Local test**, to try without sending anything: the documents are written in `/tmp/machincast-push-<account>/<destination>`, one directory per account, that of the broadcast service (`machincast`) or one's own for the trials from the window;
	- **Address**: the one the partner gives, `https://…`; `{filename}` becomes in it the file name of each document, `https://rds.example/push/{filename}`, since each document goes in its own request;
	- **Method**, `POST` or `PUT`;
	- **Authentication**: none, **Username and password**, **Token**, or **Free headers**, one per line, `X-Api-Key: …`;
	- **Attempts** and **Wait between attempts**: 3 attempts, 10 seconds apart, by default.
3. **Test the destination** sends a small test document, `machincast_test.json`, and says in a window whether the communication works, even before creating a publication.
4. **Save**.

The tab only shows the useful fields: the username and the password for **Username and password**, the token for **Token**, the headers for **Free headers**; in **PHP implant**, neither method nor authentication, only the address, the attempts and **Generate the PHP implant…**.
The password, the token and the value of the headers are saved encrypted, and are never shown again: a field left empty keeps what is saved.
Without the key of the secrets, which `./install.sh` writes into `machincast.toml`, the window refuses to save them, and says so.

## Dropping onto a website, through the PHP implant

Without a sending address at the partner's, the plugin itself drops the files onto a website, through a small PHP script to place there, the implant ([#665](https://github.com/dascritch/machincast/issues/665)): the partner, or a device, then only has to read the files, for example `https://radio.example/direct/onair.xml`.

1. Create the destination, then choose **Sending mode**: **PHP implant**.
2. **Generate the PHP implant…**, then choose where to write it on the computer: the script `implant_machincast_XXXX.php` is written there, and the destination saved with its key; a window says where it is written, or why it is not (no destination chosen, no key of the secrets, directory where one cannot write).
3. Copy this script onto the web server, into the directory where the files must go: it only writes there, and only files of 4 to 16 letters, digits or `_`, with the extension `xml`, `json`, `html`, `svg`, `csv`, `jpg` or `ics`. It needs PHP 7.2 at least, with sodium, present by default.
4. **Address**: that of the script on the server, name of the script included, `https://radio.example/direct/implant_machincast_XXXX.php`; **Copy the name of the script** puts it into the clipboard, to paste at the end of the address. Then **Save**, and **Test the destination**.
	An « HTTP 404 » answer most often comes from an address that stops at the directory, `https://radio.example/direct/`: the window says so, with the name of the script to add to it.

All the documents of a publication go in a single sending to the implant.
The script only recognises its destination: MachinCast signs each sending with a key that it alone keeps, encrypted in the database, and joins an 8-character token to it; the script refuses everything else, another method than POST, another token, a false signature or one older than 5 minutes, a file name not allowed.
Generating the implant again changes the key and the token: the old script no longer accepts anything, and the new one replaces it on the server.

A saved destination applies at once, without restarting Machin player ([#788](https://github.com/dascritch/machincast/issues/788)):

- a sending that was waiting for its next attempt goes to the new address, with the new key: the old script can be removed from the server as soon as it is saved, without the player still calling it;
- at the next change of title or event, all the documents of its publications leave again towards it, even those that did not change: the new implant receives them right away;
- a deleted destination receives nothing more, not even a sending that was waiting.

A failing destination does not pile up sendings: those of a publication that are waiting are replaced by the most recent ones.

### Keeping the implant up to date

The implant has a version number ([#781](https://github.com/dascritch/machincast/issues/781)), which changes when its script changes: a fixed security flaw, another way of signing the sendings.
After an update of MachinCast, a destination whose implant is older than that of the plugin reports it:

- the **Plugins** menu says so next to the entry of the plugin, with the warning icon: « push… — PHP implant to generate again: website »;
- in the **Destinations** tab, the note of the implant gives its version, that of the plugin, and what the versions since bring; the button becomes **Generate the PHP implant again…**.

Generate the implant again, then replace the old script with the new one on the server, correcting the **Address** with the new name of the script; **Test the destination** confirms: « Sent: HTTP 200, PHP implant version 2 ».
If the server kept the old script, the test says so: « The PHP implant on the server is version 1, and the plugin is at version 2: generate it again, then replace it on the web server. »
The implant only gives its version to a sending of MachinCast that it recognised; an implant from before this version does not give it, and counts as version 1.

## Creating a publication

**Publications** tab.

1. **New publication…**, then its name, for example `emission`. It starts with an example document, `onair.xml`.
2. **Trigger**: **At each change of event or title**, for the air, or **At each change of the grid, and every hour**, for the grid (below).
3. **Destinations**: tick those that receive it.
4. **Documents**: **Add a document…**, an **Empty document** or a model to adapt (**On air, in XML**, **Grid, in iCalendar**, **Grid, in HTML**), its file name, then, with the document chosen in the list:
	- **The template gives**: **The document**, rendered as it is, or **The path of a file of the computer, sent as it is**, for example the image of the current show, `/srv/images/{{ event(0).internal_name }}.jpg`;
	- **Content type**, for example `application/xml`, `application/json`, `text/html; charset=utf-8` or `image/jpeg`;
	- **Encoding**, the character set of the document, `UTF-8` by default: `UTF-8 with BOM`, `UCS-2`, `UCS-2 with BOM`, `UTF-16`, `UTF-16 with BOM`, `ISO-8859-15` for an old piece of equipment, `ISO-8859-1` and `Windows-1252` (kept for the publications already set with them), `US-ASCII` (7 bits) or `MS-DOS CP437`.
		A character the set does not have becomes `?`, or `�` (U+FFFD, the Unicode replacement character) in UCS-2, which can write it.
		Two-byte sets are written in network byte order (big-endian); the BOM is the `U+FEFF` mark put at the start.
		UCS-2 only knows the characters of the basic plane: an emoji becomes `�` there, while UTF-16 writes it as a surrogate pair;
	- **Escaping**, what the `xml` filter of the template does: **Minimal**, the default, only escapes `&`, `<`, `>` and `"`; **No escaping** leaves the text as it is; **Extended** also escapes `'` and writes every character outside ASCII as a numeric entity (the em dash becomes `&#8211;`), for a document whose character set does not have them;
	- **Template** (below).
5. **Save**. Machin player takes the publication at its next sending.

For a same publication, one can thus push, at each show, an XML, a JSON, an HTML and the image of the show.
A file name that the implant of a ticked destination would refuse is refused when saving.

## Writing the template

The template is a Jinja2 document, in the window, or in the text editor of the computer with **Edit in an external editor**: each save of the file comes back into the window.

```xml
<?xml version="1.0" encoding="UTF-8"?>
<onair>
	<event>{{ event(0).name | xml }}</event>
	<from>{{ event(0).start | hour }}</from>
	<title>{{ title(0).name | xml }}</title>
	<next>{{ title(-1).name | xml }}</next>
</onair>
```

| Tag | What it gives |
| --- | --- |
| `event(0).name` | The public name of the current event, otherwise its internal name. |
| `event(-1).name`, `event(1).name` | That of the next event, of the previous one; `event(2)`, that of the one before. |
| `event(0).start`, `event(0).end` | The start and the end of the event, to write with a filter: `hour`, `iso` or `date`. |
| `title(0).name` | The current title, as the public page shows it: « Artist – Title », or the public name that hides it. |
| `title(-1).name`, `title(-2).name`… | The next sound, and those that follow it, which Machin player has planned. |
| `title(1).name`, `title(2).name`… | The past titles. |
| `title(0).artist`, `title(0).title` | The artist and the title alone, empty when they are hidden. |
| `title(0).start`, `title(0).end`, `title(0).duration` | The start, the planned end, the duration in seconds. |
| `now`, `channel` | The time of the sending, the name of the publication. |

An unknown rank, or an empty field, is written empty.

| Filter | What it does |
| --- | --- |
| `xml` | Escapes the text for XML and HTML, according to the **Escaping** of the document: `Tom & Jerry` becomes `Tom &amp; Jerry`. |
| `json` | Writes the text as a JSON string, quotes included: `{"title": {{ title(0).name \| json }}}`. |
| `charset("iso-8859-15")` | Reduces the text to this character set: each character it does not have becomes `?`. |
| `hour`, `iso`, `date` | A time, `07:00`, in ISO 8601, or the day, `2026-12-01`. |

The filters of Jinja2 work too: `default("…")`, `upper`, `truncate(64)`…

## Publishing the grid in a calendar

The grid of the shows and the specials is published as a calendar, for the hosts to have it in the calendar of their smartphone, and as a table, for the website ([#303](https://github.com/dascritch/machincast/issues/303)).

1. A destination that drops the files where a calendar can read them: the PHP implant of our website, for example.
2. **New publication…**, `grille`, with the **At each change of the grid, and every hour** trigger, ticked towards this destination.
	**Grid published** sets how far the grid goes, in days ahead, from the start of the day: 14 by default, from 1 to 92; it always starts from the first day of the current week, Monday or Sunday according to the setting of the station ([#762](https://github.com/dascritch/machincast/issues/762)), to keep what has already been broadcast; a day starts at the hour set by the station, midnight or 2 am, 4 am or 6 am ([#817](https://github.com/dascritch/machincast/issues/817)): at 4 am, at 2:30 am on a Monday, the current week is still the one ending, and a show on Monday at 2 am is in the Sunday column of the hour grid: in a week from Monday, a calendar requested on Thursday keeps Monday, Tuesday and Wednesday. The hour grid, `hour_grid()`, goes until the last day of the week of the last published day ([#760](https://github.com/dascritch/machincast/issues/760)).
	**Mark the reruns**, unticked by default, has the models write « (rerun of 02/12/2026) » (« (rediffusion du 02/12/2026) » in French) after the name of a rerun (« Reruns » plugin, [#664](https://github.com/dascritch/machincast/issues/664)); unticked, a rerun is a session like any other, under the name of the rerun show.
3. **Add a document…**, **Grid, in iCalendar**: the `grille.ics` document, of type `text/calendar`.
	**Grid, in HTML** likewise adds `grille.html`, a table to embed in a page of the website, each row in the colour of its show when the « Show colours » plugin is enabled.
	**Grid, in hour grid (HTML)** adds `grille_horaire.html`, the hour grid of the agenda of the intranet, a self-contained page, in the same colours ([#715](https://github.com/dascritch/machincast/issues/715)).
4. **Save**, then **Send again** for the first publication.

The calendar is then at the address of the file, for example `https://radio.example/grille.ics`, to which one subscribes:

- on a smartphone, by opening the address, or by adding it as a subscribed calendar (iPhone: **Settings**, **Calendar**, **Accounts**, **Add Subscribed Calendar**);
- in Nextcloud, **Calendar**, **New calendar**, **New subscription from link**;
- in Google Calendar, **Other calendars**, **+**, **From URL**.

The calendar reads the address again at its own pace, from a few minutes to a few hours depending on the app.
Each session keeps its identifier from one publication to the next: a moved session moves in the calendar, a cancelled session disappears from it.

Machin player publishes the grid at its startup, at each change made in the interface (an event created or modified, a session cancelled or moved), and every hour, to follow the days that go by; it only goes again if it has changed.
It covers the set days from the same day on, the shows and the specials only, without the background programming.

| Tag | What it gives |
| --- | --- |
| `grid()` | The shows and specials of the grid, from the first day of the current week, what has already been broadcast included, to the last published day ([#760](https://github.com/dascritch/machincast/issues/760)), to go through: `{% for show in grid() %}…{% endfor %}`. |
| `hour_grid()` | The grid as an hour grid, like the agenda of the intranet ([#715](https://github.com/dascritch/machincast/issues/715)): a self-contained HTML page, in the colours of the shows, whole weeks, from the first day of the week to the last, from the current week to that of the last published day: the days already past of the current week keep their shows, and the last week goes until its last day ([#760](https://github.com/dascritch/machincast/issues/760)); `hour_grid("podcast")` writes under each name the value of this metadata field, and `hour_grid(details=True)` the hours and the priority of each block, which the tooltip always gives ([#717](https://github.com/dascritch/machincast/issues/717)); `hour_grid(link="site")` makes the block of a show a link to the address that this metadata field gives, when it is one, `http://` or `https://`, which the listener follows with the mouse as with the keyboard ([#761](https://github.com/dascritch/machincast/issues/761)): another value is ignored, and in a block that is a link, the metadata are written as text. The **Grid, in hour grid (HTML)** model writes it in `grille_horaire.html`, with `link="site"`, to replace with the field that gives the address of the show. |
| `show.name` | The public name of the show, otherwise its internal name; `show.public_name`, `show.internal_name`. |
| `show.priority` | `show` for a show, `special` for a special. |
| `show.start`, `show.end` | The start and the end of the session. |
| `show.uid` | The identifier of the session, for a calendar. |
| `show.rerun` | For a rerun, when the publication marks the reruns, the start of the replayed session: `{% if show.rerun %} (rerun of {{ show.rerun \| short_date }}){% endif %}`; empty otherwise. |
| `show.colour`, `show.text_colour` | The colour of the show, `#5b8def`, which the « Show colours » plugin gives ([#628](https://github.com/dascritch/machincast/issues/628)), and the text, black or white, the more readable on it; empty without this plugin. |
| `show.metadata.podcast` | A metadata of the show, which the « Metadata » plugin gives ([#649](https://github.com/dascritch/machincast/issues/649)), by the internal name of the field; empty without a value or the plugin. Likewise `event(0).metadata.podcast` for an event on air. An image gives the path of its copy. The example on-air state of « Test the documents » has the values of the station. |

| Filter | What it does |
| --- | --- |
| `ics` | Escapes the text for iCalendar: `Paris, Dakar` becomes `Paris\, Dakar`. |
| `ics_date` | An iCalendar time, in UTC: `20261201T060000Z`. |
| `short_date` | The day in the language of MachinCast: `02/12/2026` in French. |

A document of type `text/calendar` has its lines ended and folded as the calendars expect.

## Trying

- **Test the documents** renders the documents on an example on-air state, and shows in the preview the one that is chosen; a mistake in a template is told there, with the document and its line.
- **Test the sending** sends these example documents to each ticked destination, and tells each answer, « “rds”: Sent: HTTP 200 ».
- **Send again** sends the on-air documents of the moment, or of the grid of the moment for a publication of the grid.

These trials only make one attempt, and also work with a disabled publication, and without the broadcast service.

## On air

At each change of event or title, Machin player renders the documents of each active publication, and sends to each of its destinations those that have changed since their last successful sending: the document of a show that does not change from one title to the next does not go again.
Each destination sends on its own: a slow or unreachable partner delays neither the antenna nor the others.
A sending that fails after all its attempts is an incident, `push failed`, in the incidents tab, once an hour at most for a same destination, as long as it fails; its documents go again at the next change.
A document that cannot be rendered, a faulty template or a file of the computer not found, is an incident of its publication; the other documents go anyway.
