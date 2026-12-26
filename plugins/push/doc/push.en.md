# Pushing the information of the antenna

Our partners display what the station broadcasts: the RDS provider on FM and DAB+ receivers, a website, an app.
The « Push » plugin sends them, at each change of event or title, the documents that one writes oneself, XML, JSON, HTML or text, and files of the computer, such as the image of the current show.
It also publishes the grid of the shows, as a calendar or as an HTML table, at each change of the grid.

**Plugins** menu, **Push**. Two tabs, two notions, to set in this order; in each, the form only appears once a destination or a publication is created, or chosen in the list:

- a **destination** says where and how to send: an address at a partner's, for example;
- a **publication** says what to send, and when: its documents, its trigger, and the destinations that receive them.

A same destination serves several publications: a single address receives the on-air document, and the calendar of the grid.

## Creating a destination

**Destinations** tab.

1. **➕ New destination…**, then the name one gives it to find one's way, for example « site web » or « RDS FM »; it is changed afterwards in the **Name** field.
2. Set:
	- **Sending mode**: **HTTP**, towards the address of a partner, **Local test**, to try without sending anything: the documents are written in `/tmp/machincast-push-<account>/<destination>`, one directory per account, that of the broadcast service (`machincast`) or one's own for the trials from the window, or a mode that [another plugin adds](#adding-a-sending-mode);
	- **Address**: the one the partner gives, `https://…`; `{filename}` becomes in it the file name of each document, `https://rds.example/push/{filename}`, since each document goes in its own request;
	- **Method**, `POST` or `PUT`;
	- **Authentication**: none, **Username and password**, **Token**, or **Free headers**, one per line, `X-Api-Key: …`;
	- **Attempts** and **Wait between attempts**: 3 attempts, 10 seconds apart, by default.
3. **Test the destination** sends a small test document, `machincast_test.json`, and says in a window whether the communication works, even before creating a publication.
4. **Save**.

The tab only shows the useful fields: the username and the password for **Username and password**, the token for **Token**, the headers for **Free headers**.
The password, the token and the value of the headers are saved encrypted, and are never shown again: a field left empty keeps what is saved.
Without the key of the secrets, which the installation of MachinCast creates, the window refuses to save them, and says so.

## Changing a destination

A saved destination applies at once, without restarting anything:

- a sending that was waiting for its next attempt goes to the new address, through the new sending mode and with the new secrets;
- at the next change of title or event, all the documents of its publications leave again towards it, even those that did not change: the new address receives them right away;
- a destination deleted, with **❌ Delete**, receives nothing more, not even a sending that was waiting; the question asked before deleting it tells the publications that send it their documents.

A failing destination does not pile up sendings: those of a publication that are waiting are replaced by the most recent ones.

## Adding a sending mode

Another plugin can add a sending mode to the **Sending mode** choice, with its own fields.

- [PHP implant for Push](../../php_implant/doc/implant-php.en.md) drops the documents onto a website, through a small PHP script.

When the plugin of a mode is not enabled, its destinations keep their settings and their secrets, but send nothing.
The `push failed` incident and the **Plugins** menu say so: « the plugin of the sending mode “implant” is not enabled ».
Enabling it in the **Broadcast service settings…**, « Plugins » tab, is enough for them to send again once the broadcast restarts.

## Creating a publication

**Publications** tab.

1. **➕ New publication…**, then its name, for example `emission`. It starts with an example document, `onair.xml`.
2. **Trigger**: **At each change of event or title**, for the air, or **At each change of the grid, and every hour**, for the grid (below).
3. **Destinations**: tick those that receive it.
4. **Documents**: **➕ Add a document…**, an **Empty document** or a model to adapt (**On air, in XML**, **Grid, in iCalendar**, **Grid, in HTML**), its file name, then, with the document chosen in the list:
	- **The template gives**: **The document**, rendered as it is, or **The path of a file of the computer, sent as it is**, for example the image of the current show, `/srv/images/{{ event(0).internal_name }}.jpg`;
	- **Content type**, for example `application/xml`, `application/json`, `text/html; charset=utf-8` or `image/jpeg`;
	- **Encoding**, the character set of the document, `UTF-8` by default: `UTF-8 with BOM`, `UCS-2`, `UCS-2 with BOM`, `UTF-16`, `UTF-16 with BOM`, `ISO-8859-15` for an old piece of equipment, `ISO-8859-1` and `Windows-1252` (kept for the publications already set with them), `US-ASCII` (7 bits) or `MS-DOS CP437`.
		A character the set does not have becomes `?`, or `�` (U+FFFD, the Unicode replacement character) in UCS-2, which can write it.
		Two-byte sets are written in network byte order (big-endian); the BOM is the `U+FEFF` mark put at the start.
		UCS-2 only knows the characters of the basic plane: an emoji becomes `�` there, while UTF-16 writes it as a surrogate pair;
	- **Escaping**, what the `xml` filter of the template does: **Minimal**, the default, only escapes `&`, `<`, `>` and `"`; **No escaping** leaves the text as it is; **Extended** also escapes `'` and writes every character outside ASCII as a numeric entity (the em dash becomes `&#8211;`), for a document whose character set does not have them;
	- **Template** (below).
5. **Save**. MachinCast takes the publication at its next sending.

For a same publication, one can thus push, at each show, an XML, a JSON, an HTML and the image of the show.
A file name that the sending mode of a ticked destination would refuse is refused when saving.
**❌ Delete**, under the list of the publications, deletes the chosen publication, its documents and their templates, after a confirmation.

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
| `title(-1).name`, `title(-2).name`… | The next sound, and those that follow it, which MachinCast has planned. |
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

The grid of the shows and the specials is published as a calendar, for the hosts to have it in the calendar of their smartphone, and as a table, for the website.

1. A destination that drops the files where a calendar can read them: on our website, through the [PHP implant](../../php_implant/doc/implant-php.en.md), for example.
2. **➕ New publication…**, `grille`, with the **At each change of the grid, and every hour** trigger, ticked towards this destination.
	**Grid published** sets how far the grid goes, in days ahead, from the start of the day: 14 by default, from 1 to 92; it always starts from the first day of the current week, Monday or Sunday according to the setting of the station, to keep what has already been broadcast; a day starts at the hour set by the station, midnight or 2 am, 4 am or 6 am: at 4 am, at 2:30 am on a Monday, the current week is still the one ending, and a show on Monday at 2 am is in the Sunday column of the hour grid: in a week from Monday, a calendar requested on Thursday keeps Monday, Tuesday and Wednesday. The hour grid, `hour_grid()`, goes until the last day of the week of the last published day.
	**Mark the reruns**, unticked by default, has the models write « (rerun of 02/12/2026) » (« (rediffusion du 02/12/2026) » in French) after the name of a rerun (« Reruns » plugin); unticked, a rerun is a session like any other, under the name of the rerun show.
3. **➕ Add a document…**, **Grid, in iCalendar**: the `grille.ics` document, of type `text/calendar`.
	**Grid, in HTML** likewise adds `grille.html`, a table to embed in a page of the website, each row in the colour of its show when the « Show colours » plugin is enabled.
	**Grid, in hour grid (HTML)** adds `grille_horaire.html`, the hour grid of the agenda of the intranet, a self-contained page, in the same colours.
4. **Save**, then **Send again** for the first publication.

The calendar is then at the address of the file, for example `https://radio.example/grille.ics`, to which one subscribes:

- on a smartphone, by opening the address, or by adding it as a subscribed calendar (iPhone: **Settings**, **Calendar**, **Accounts**, **Add Subscribed Calendar**);
- in Nextcloud, **Calendar**, **New calendar**, **New subscription from link**;
- in Google Calendar, **Other calendars**, **+**, **From URL**.

The calendar reads the address again at its own pace, from a few minutes to a few hours depending on the app.
Each session keeps its identifier from one publication to the next: a moved session moves in the calendar, a cancelled session disappears from it.

MachinCast publishes the grid when the broadcast starts, at each change made in the interface (an event created or modified, a session cancelled or moved), and every hour, to follow the days that go by; it only goes again if it has changed.
It covers the set days from the same day on, the shows and the specials only, without the background programming.

| Tag | What it gives |
| --- | --- |
| `grid()` | The shows and specials of the grid, from the first day of the current week, what has already been broadcast included, to the last published day, to go through: `{% for show in grid() %}…{% endfor %}`. |
| `hour_grid()` | The grid as an hour grid, like the agenda of the intranet: a self-contained HTML page, in the colours of the shows, whole weeks, from the first day of the week to the last, from the current week to that of the last published day: the days already past of the current week keep their shows, and the last week goes until its last day; `hour_grid("podcast")` writes under each name the value of this metadata field, and `hour_grid(details=True)` the hours and the priority of each block, which the tooltip always gives; `hour_grid(link="site")` makes the block of a show a link to the address that this metadata field gives, when it is one, `http://` or `https://`, which the listener follows with the mouse as with the keyboard: another value is ignored, and in a block that is a link, the metadata are written as text. The **Grid, in hour grid (HTML)** model writes it in `grille_horaire.html`, with `link="site"`, to replace with the field that gives the address of the show. |
| `show.name` | The public name of the show, otherwise its internal name; `show.public_name`, `show.internal_name`. |
| `show.priority` | `show` for a show, `special` for a special. |
| `show.start`, `show.end` | The start and the end of the session. |
| `show.uid` | The identifier of the session, for a calendar. |
| `show.rerun` | For a rerun, when the publication marks the reruns, the start of the replayed session: `{% if show.rerun %} (rerun of {{ show.rerun \| short_date }}){% endif %}`; empty otherwise. |
| `show.colour`, `show.text_colour` | The colour of the show, `#5b8def`, which the « Show colours » plugin gives, and the text, black or white, the more readable on it; empty without this plugin. |
| `show.metadata.podcast` | A metadata of the show, which the « Metadata » plugin gives, by the internal name of the field; empty without a value or the plugin. Likewise `event(0).metadata.podcast` for an event on air. An image gives the path of its copy. The example on-air state of « Test the documents » has the values of the station. |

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

At each change of event or title, MachinCast renders the documents of each active publication, and sends to each of its destinations those that have changed since their last successful sending: the document of a show that does not change from one title to the next does not go again.
Each destination sends on its own: a slow or unreachable partner delays neither the antenna nor the others.
A sending that fails after all its attempts is an incident, `push failed`, in the incidents tab, once an hour at most for a same destination, as long as it fails; its documents go again at the next change.
A document that cannot be rendered, a faulty template or a file of the computer not found, is an incident of its publication; the other documents go anyway.
