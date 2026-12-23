# 13. Intranet and API

MachinCast works offline; an intranet server and its API open on demand ([#524](https://github.com/dascritch/machincast/issues/524)), split into child tickets.

## 13.1 HTTPS server

`Machin_webserver` ([#538](https://github.com/dascritch/machincast/issues/538), `machincast.webserver`) serves an ASGI application, without a framework (`machincast.webserver.app`), through Hypercorn, a runtime dependency.

- **Off by default**, for obvious security reasons: as long as `intranet.enabled` is not true, it refuses to start, code 4 (`DISABLED_CODE`), which is not that of an invalid configuration, 2.
- **Closed without its plugins** ([#999](https://github.com/dascritch/machincast/issues/999)): even switched on, it refuses to start, code 4 too, if the virtual plugin « api » is not among those it has loaded, and its log says which plugins to enable.
	With « api » alone, it opens the login, its static files and the API; « web_space » adds the pages ([§ 14.21](14-plugins/14.21-api.md), [§ 14.22](14-plugins/14.22-web-space.md)).
- **HTTPS only**, even reached through a mere subnet IP address: Hypercorn has no plain-text address, and a plain-text connection gets no HTTP response.
	Each response carries `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin` (not `no-referrer`, under which the browser sends « Origin: null » even towards the intranet itself, [#571](https://github.com/dascritch/machincast/issues/571)), a `Content-Security-Policy` that only accepts the intranet itself, and `Cache-Control: no-store`; no `Server` header.
	Another path gives 404, another method than GET and HEAD 405.
- **Certificate** (`machincast.webserver.certificate`): a given certificate, `intranet.certificate` and `intranet.key`, is never touched.
	Without it, Machin webserver generates a self-signed one, through the `openssl` command of the system: EC P-256 key, readable by the account only, valid 825 days, server certificate (`CA:FALSE`, `serverAuth`), in the name of the computer, of its internal domain name if it has one, of `localhost`, and of each of its IP addresses (`machincast.webserver.network`, through `ip -json address`, or guessed without iproute2).
	It redoes it when it no longer covers an address of the computer, after a change of address in DHCP, or less than 30 days before its expiry.
	It keeps it in its state directory: `STATE_DIRECTORY` under systemd, `/var/lib/machincast-webserver`, or `~/.local/state/machincast/webserver`.
	Its log gives, at start, the address to give and the SHA-256 fingerprint of the certificate, to compare with the one the browser shows at the first connection.
- **Address to give** (`network.to_give`): the one listened on; on all addresses, `0.0.0.0`, the internal domain name of the computer, if it has one, then each of its IP addresses, `https://10.0.0.12:8443/` for example.
- **Service**: `install.sh --service` installs and enables the `machincast-webserver.service` unit (`installation.intranet_unit`), under its own account, `machincast-webserver`, outside the group of the broadcast service, which only takes on the `machincast_webserver` role ([#549](https://github.com/dascritch/machincast/issues/549)); it starts with the computer and stops at once as long as the intranet is off, without systemd restarting it (`SuccessExitStatus` and `RestartPreventExitStatus` 4).
	The polkit rule allows the MachinCast account to start, stop and restart it, with the password of an administrator, like the broadcast service; `install.sh --remove-service` removes it.
- **Broadcast service settings** ([#603](https://github.com/dascritch/machincast/issues/603)): `install.sh --service` also installs the polkit policy of the `org.machincast.service-settings` action, `/usr/share/polkit-1/actions/org.machincast.service-settings.policy` (`machincast.installation policy`), the only directory where polkit reads the actions, without touching the permissions of the tree: `auth_admin_keep` for any session; the rule gives it to the MachinCast account like its services, `auth_self_keep` for an administrator.
- **Revealing a secret** ([#797](https://github.com/dascritch/machincast/issues/797)): the same policy declares the `org.machincast.reveal-secret` action, `auth_self` for any session, every time: the eye of the password of a stream destination, in its card (`streaming` plugin), checks it by `pkcheck` (`machincast.interface.administrator`), after a window explaining that it is the password of the session, not the one of the stream; without the service installed, the password is revealed without asking anything.
	`install.sh --remove-service` removes it.
	Exposed to the network, the unit is hardened (`installation.INTRANET_HARDENING`): the whole system read only (`ProtectSystem=strict`), the repository and `machincast.toml` included, except its state directory; no home directory (`ProtectHome`); in `/proc`, only its processes (`ProtectProc=invisible`, `ProcSubset=pid`, [#556](https://github.com/dascritch/machincast/issues/556)); no capability; only the Unix, IP and netlink sockets (`ip address`, for the addresses of the computer); the system calls of a service (`SystemCallFilter=@system-service`), without the privileged calls nor the setting of the resources, except `capset`, which `ip` calls to drop its capabilities ([#556](https://github.com/dascritch/machincast/issues/556)), without memory both written and executed.
	Its messages go into the journal of the system, `journalctl -u machincast-webserver`, and into `/var/log/machincast/Machin_webserver.log` ([#578](https://github.com/dascritch/machincast/issues/578), `installation.INTRANET_LOG`), for a log analyser.
	tmpfiles.d prepares it, for the `machincast-webserver` account and the `machincast` group, as `0660`, and only gives the account the right to cross `/var/log/machincast` (ACL `u:machincast-webserver:--x`), without listing it nor reading the other logs; the unit only opens this file for writing (`ReadWritePaths=-…`, and starts without it); logrotate rotates it with the others.
	A log file already there, which is writable, serves even in a directory that the executable cannot write (`log._writable`).
- **Log of the connections** (`machincast.webserver.portal`, [#578](https://github.com/dascritch/machincast/issues/578)): each connection, accepted or refused, and each validation code leave a line, the address of the client in brackets at the head of the message, then the typed name, never the password nor the code; a refusal as `WARNING`, the rest as `INFO`.
	`2026-11-21T18:52:01+01:00 WARNING [10.0.0.31] intranet connection refused, user “regie”: unknown user, disabled account or wrong password`.
	The address comes before anything the client types, and each translation keeps it at the head: an analyser finds it at the same place in all the languages.
	The typed name is cut at 64 characters, and its control characters, line breaks included, replaced by `�` (`portal.shown`): it cannot forge a line.
	It reads the state of Machin player on the socket it reserves for it ([§ 5.4](5-binaire-lecture.md#54-state-socket)); without the service, Machin webserver reads that of its Machin player, next to its state socket.
	Without the service, `Machin webserver` is launched by hand, or through the « Intranet » page below ([#544](https://github.com/dascritch/machincast/issues/544)).
- **PID** (`machincast.webserver.process`): as long as it serves, Machin webserver notes its PID in its state directory, `machincast-webserver.pid`, and erases it when stopping.
	A PID left from an abrupt stop, or taken again by a program that is not Machin webserver, does not count ([#550](https://github.com/dascritch/machincast/issues/550)): only a process of the same account counts, one of whose arguments is the `Machin_webserver` executable, or `-m machincast.webserver`, element by element of `/proc/<pid>/cmdline` and never by substring, and which started before the writing of the file (`starttime` of `/proc/<pid>/stat`, within 2 seconds).
- **`--keep-open`**: a stop on an error keeps the terminal open on its reason, until it is closed; for the window that the interface opens.
- **Broadcast service settings**, « Intranet » page (`preferences.ui`, `PreferencesWindow._show_intranet`): « Switch on the intranet server, in HTTPS only », the port and the validation delay, greyed out with the server off, and the addresses to give to the other computers, for the intranet and its API: a bullet list, each as a link, which opens in the browser (`preferences.address_list`, [#604](https://github.com/dascritch/machincast/issues/604)).
	« OK » writes `enabled`, `port` and `validation` (`preferences._write_intranet`; an absent section does not receive the default values); the listening address and the certificate stay those of the file.
	A changed setting restarts the unit, or stops it, the intranet off (`machincast.interface.intranet_switch`); the status bar and an alert (`dialogs.warn_intranet`) say the answer of systemctl if it refuses, with what becomes of the saved setting: the server will start, or not, with the computer ([#558](https://github.com/dascritch/machincast/issues/558)).
	A plugin of Machin webserver ticked or unticked, the intranet switched on, restarts the unit too (`preferences.intranet_changed`, [#999](https://github.com/dascritch/machincast/issues/999)): it only loads its plugins when it starts, and an unticked plugin would stay open there.
	The authentication is asked as for the broadcast service ([§ 8.11](8-interface-graphique/8.11-menu.md)): systemctl in its own session, otherwise in a terminal window, otherwise an alert gives the `sudo systemctl …` command to run.
	Under the box, the page says the real state of the server, « Intranet server: running. » or « stopped. » (`intranet_switch.running`: the unit with the service, the noted PID without it), whatever the setting.
	systemctl succeeds as soon as Machin webserver is launched: the unit is followed a few seconds, like that of Machin player ([§ 8.11](8-interface-graphique/8.11-menu.md)), and « Intranet server switched on » is only announced, with the address, if it still runs; otherwise, its exit code, what it means, and the last line of its log ([#544](https://github.com/dascritch/machincast/issues/544)), in the status bar and in an alert.
	With code 4, which its settings make it return, the alert does not promise that it will start with the computer.
	Without the service, a changed setting stops the Machin webserver that runs, by SIGTERM like <kbd>Ctrl</kbd>+<kbd>C</kbd>, found by its PID; then, the intranet switched on, launches it again in a terminal, like the trial broadcast: `bin/Machin --config <configuration of the interface> webserver --keep-open`.
	The status bar says the address to give, or that no terminal is found, or that Machin webserver still runs after 10 seconds.

## 13.2 Login validated at the desk

([#539](https://github.com/dascritch/machincast/issues/539), `machincast.webserver.portal`, `machincast.webserver.sessions`)

1. **Login page** (`GET /login`): user name and password, without password recovery.
	`POST /login` checks an active account; an unknown name, a disabled account or a wrong password give the same response, 401, in the same time (a decoy hash is checked for an unknown name).
	Five failures from the same address in a quarter of an hour make it wait a quarter of an hour, 429 (`portal.Throttle`, in memory).
	Five wrong codes from the same address, or from the same account, also make it wait a quarter of an hour, even before the password is read: the response does not say whether it was right ([#547](https://github.com/dascritch/machincast/issues/547), `Portal.codes`).
	A successful login erases the refused passwords of the address, but not its wrong codes: only a session validated at the desk erases them.
- **Known browser** ([#601](https://github.com/dascritch/machincast/issues/601)): a session that has become valid makes its browser remembered for its account, through the `machincast_browser` cookie (`Secure`, `HttpOnly`, `SameSite=Strict`, 400 days), of which `api_browsers` only keeps the hash; the cookie of another account does not count.
	The first login, below, only holds for a browser unknown to the account; a known browser only goes through the second factor.
- **Second factor** (`intranet.second_factor`, [#601](https://github.com/dascritch/machincast/issues/601)), set in the « Intranet » page, « Second factor », for each login, even from a known browser:
	`none`, by default, « None »: a known browser enters with the password alone, and the log says so as `INFO`;
	`desk`, « Validation at the desk »: the session waits for the acceptance at the desk, without a code, like the `desk` first login;
	`totp`, « Authentication app »: the session waits for the 6-digit code of the authentication app of the account (`machincast.shared.totp`, RFC 6238: HMAC-SHA1, step of 30 seconds, one step ahead or behind accepted), after the desk for a first login; an accepted code does not serve twice for the same account (`Portal.used`); a wrong code counts like that of the desk; an account without an authentication app does not log in, 403.
	The key is set in the « API » tab ([§ 8.15](8-interface-graphique/8.15-onglet-api.md)), shown only once with its address `otpauth://totp/MachinCast <radio>:<account>?secret=…&issuer=…`.
- **Security of the first login** (`intranet.first_login`, [#600](https://github.com/dascritch/machincast/issues/600)), set in the « Intranet » page of the settings of the service, « First login »:
	`desk_code`, by default, « Validation at the desk, with a code », the steps below;
	`desk`, « Validation at the desk », the session to validate has no code: « Accept », at the desk, is enough, and the `/validation` page, which reloads every 5 seconds (`<meta http-equiv="refresh">`, the Content-Security-Policy accepting no script in the page), makes it valid and leads to the home page; a code sent is not read;
	`none`, « No validation », valid credentials open a valid session at once, and the log says so as `WARNING` (`sessions.open_valid`).
	In production, the intranet server installed as a service (`service.INTRANET_UNIT_FILE`), `none` is impossible: the « Intranet » page greys it out, with its tooltip, and Machin webserver, launched this way, requires `desk_code`, and says so in its log (`__main__.guarded`).
	Changing this setting has the intranet server switched on again.
2. **Session to validate**: valid credentials open a `pending` session, if the account does not already have two (`sessions.MAXIMUM_PENDING`, 429 otherwise; logging in again from the same browser replaces its session from before), a random 32-byte token in the `machincast_session` cookie (`Secure`, `HttpOnly`, `SameSite=Strict`, `Path=/`), of which the database only keeps the SHA-256 hash, and a 6-digit code; the response leads to `/validation`, which says that an action must be done at the desk.
3. **At the desk**: the interface reads again every 3 seconds the logins to validate (`machincast.interface.remote_connections`); an orange banner, above the tabs, names the account, the source IP address, the browser and the deadline.
	« Accept » shows the code to give, in two groups of three digits ([#547](https://github.com/dascritch/machincast/issues/547), `api_users.accept`): the studio decides whom it lets in before giving a code.
	« Refuse » makes the session invalid, accepted or not.
	A session that has already received wrong codes says so, « 3 wrong codes already typed »: perhaps someone trying to guess.
	The delay is `intranet.validation` minutes, 30 by default.
4. **Code** (`POST /validation`): before the desk accepts the login, no code is tried, not even the right one, nor counted, 409; afterwards, the exact code, spaces ignored, makes the session valid for `intranet.session` hours, 12 by default, and leads to the home page; a wrong code asks for it again, 400; at the fifth (`sessions.ATTEMPTS`), as when the delay has passed, the session is invalid, 401, and one must log in again.
	An address or an account that has typed five wrong codes in a quarter of an hour no longer tries any code, not even the right one, before a quarter of an hour, 429: a stolen password is not enough to force the code, which would take years at this rate.
5. **Valid session**: the same token serves the intranet and the API, as a cookie or as `Authorization: Bearer` (`portal.bearer`); a disabled account, or one whose password changes, loses all its sessions, which its enabling does not revive ([#548](https://github.com/dascritch/machincast/issues/548)).
	`POST /logout` makes the session invalid and erases the cookie.
- A form sent from another origin is refused, 403 (`Request.same_origin`, [#571](https://github.com/dascritch/machincast/issues/571)): first according to `Sec-Fetch-Site`, which the browser sets and which no script can forge, only `same-origin` accepted; without it, according to `Origin`, from another host or `null`; a body of more than 64 KiB, 413.
- A TLS connection that the browser has already closed, but on which it still sends data (`APPLICATION_DATA_AFTER_CLOSE_NOTIFY`), leaves no traceback in the log (`__main__.exception_handler`, [#572](https://github.com/dascritch/machincast/issues/572)): Hypercorn does not catch this error when closing the connection, already finished; any other exception of the asyncio loop stays written there.
- A repeated header is joined, by « , » (RFC 9110 § 5.3), and the `Cookie` headers by « ; »: in HTTP/2, which Hypercorn negotiates, a browser can send each cookie in its own header, and another service of the same computer shares the cookies of the host ([#551](https://github.com/dascritch/machincast/issues/551)).
- The times are those of the database (`clock_timestamp()`); an expired delay is judged at reading, without writing anything: only the login, the validation and the desk write the sessions ([#553](https://github.com/dascritch/machincast/issues/553)).
- The server reads the production database with the `machincast_webserver` role, one connection per request, outside the loop of the server (`asyncio.to_thread`).

## 13.3 REST API v1

([#540](https://github.com/dascritch/machincast/issues/540), `machincast.webserver.api`)

Under `/api/v1`, in GET only, for a valid session, whatever the role of the account: its token as a cookie, or as `Authorization: Bearer`.
Without a valid session, 401, with `WWW-Authenticate: Bearer`; another method, 405; an unknown path or element, 404.
The responses are in JSON, in UTF-8 (`api.dumps`): dates in ISO 8601, durations in seconds, an error `{"error": "…"}`.

| Path | Response |
| --- | --- |
| `/api/v1/live` | The air (`machincast.webserver.live`): `time`; `state` (`playing`, `dead_air` or `stopped`); `public_text`; `current`, the current sound, and its `position`; `next`, the next 5, the next one included; `previous`, the last 5 finished plays, the most recent at the top; `events`, the `previous`, `current` and `next` event, with `id`, `name`, `priority`, `start` and `end`, with their time offset. |
| `/api/v1/calendar` | The calendar of the days `?from=<date>&to=<date>`, `to` excluded, the current week by default, 62 days at most ([§ 13.5](#135-calendar-and-documentation)): `from`, `to`, and `events`, the occurrences in the order of their start. With `?format=html`, in hCalendar HTML. |
| `/api/v1/incidents` | `incidents`: the last 100 incidents of the log, `incident` level only, with the sound, the bank and the event concerned. |
| `/api/v1/openapi.json` | The OpenAPI 3.1 schema of the API, `MachinCast API`, of the installed version ([#602](https://github.com/dascritch/machincast/issues/602), `machincast.webserver.openapi`): each path below, its parameters and its responses; then the routes of the enabled plugins, each with its plugin as a tag (`tags`), the role it requires (`description` and `x-machincast-role`), and the summary that the plugin gives it (`Endpoint.summary`); the token as `Authorization: Bearer` or in the cookie of the session. The « Documentation » page of the intranet leads to it. |
| `/api/v1/events`, `/sequences`, `/banks`, `/sounds` | A page of the list, without the deleted elements, by identifier: `?after=<id>&limit=<n>` (100 by default, 1000 at most); `next`, the identifier to pass as `after` for the next page, or `null`. |
| `/api/v1/<list>/<id>` | The card of an element, even deleted, `deleted_at` filled in; its `items` (event, sequence) or its sounds (`items` of a bank, and its `directories`). |

- The current and upcoming sounds come from the state socket of Machin player ([§ 5.4](5-binaire-lecture.md#54-state-socket)), which the MachinCast account reads; without Machin player, `state` is `stopped`, without a sound.
- The events come from the grid (`shared.grid.plan`), over the week before and the week after: an event advanced or ended by hand, which only Machin player knows, is not here; a time outside this period is `null`.
- The sessions of `consult` and `actions` role all read the API; the actions will come in a later version.
- A new path of `/api/v1` keeps the others as they are; a change of meaning or of form opens `/api/v2`.

## 13.4 « Machin webserver » template and live home page

([#541](https://github.com/dascritch/machincast/issues/541), `machincast.webserver.template`, `machincast.webserver.home`)

Each page of the intranet, once logged in, has the same minimalist template: a banner with the name of the radio (`metadata.public_text`), « Machin webserver », the state of the broadcasting, the links to the pages of the intranet, the current page marked, the logged-in account and **Log out**.
Its style sheet and its script are served by the intranet itself, under `/static/`: the Content-Security-Policy accepts no resource from elsewhere, nor a script in the page.
Under `/static/`, only `intranet.css` and `intranet.js` are served; any other path answers 404.
The icon of the intranet, `GET /favicon`, without a session, is that of the application, chosen in the interface (`interface.icon`), or that of MachinCast without it, or if it cannot be read ([#598](https://github.com/dascritch/machincast/issues/598)); each page declares it.
The countdowns of the sounds, the time left for the current sound and the wait for the next one, are written as big as the time.

**Templates** ([#597](https://github.com/dascritch/machincast/issues/597), `machincast.webserver.rendering`): each page comes from a Jinja2 template of `machincast/webserver/templates/`: `page.html.jinja`, the HTML page; `layout.html.jinja`, which extends it with the banner (`banner.html.jinja`); then `home.html.jinja` and the live air (`live.html.jinja`), `calendar.html.jinja`, `documentation.html.jinja`, `login.html.jinja`, `validation.html.jinja`, `forbidden.html.jinja`.
- A plugin loaded by Machin webserver overrides a template by providing, in its `templates/`, a file of the same name; the first plugin, in the order of `[plugins] enabled`, wins; the original stays reachable under `machincast/<name>`, to extend it.
- The HTML escaping is automatic; a missing variable is an error (`StrictUndefined`).
- The texts go through `_()`, that of MachinCast: `machincast.catalog` collects the `_("…")` of the templates, like those of the code.
- The page and the routes of a plugin render its templates, or those of the intranet, through `Tools.render`.
- The hour grid of the calendar and its hCalendar list also come from them ([#736](https://github.com/dascritch/machincast/issues/736)): `hour_grid.html.jinja`, `hour_grid_document.html.jinja`, `hcalendar.html.jinja`, `vcalendar.html.jinja` and `metadata.html.jinja`.
- The standalone documents of MachinCast, outside the intranet, come from `machincast/templates/`, set likewise (`machincast.templating`): the public page of the broadcasting, the simulation, the audit of the indexing and the export of the Airplay tab, which all extend `document.html.jinja`.

The home page, `GET /`, titled « MachinCast - » and the name of the radio, and not « Home » ([#598](https://github.com/dascritch/machincast/issues/598)), shows the live air, in this order:

1. the time;
2. the current public text, on the right of the time, on the same line, wrapped on a narrow screen;
3. the current event: its name, its start, its end and the time left;
4. the next event: its name, its start and its end;
5. the current sound: its name, its duration and the time left;
6. the next sound: its name, its duration and the time before its start;
7. the last sounds broadcast, with their start time.

- The current event and the next one are side by side, the current sound and the next one too; on a narrow screen, one goes under the other ([#579](https://github.com/dascritch/machincast/issues/579)).
- Durations and countdowns are written `HH:MM:SS`, without the fractions of a second, the hours beyond 24 included; an elapsed countdown stays at `00:00:00`.
- The time and the countdowns are written in the font of the clocks, DSEG7 Classic in bold italics ([#732](https://github.com/dascritch/machincast/issues/732), `machincast.counter_font`), which a separate sheet, `/static/compteurs.css`, loads from `/static/DSEG7Classic-Italic.woff2` and `/static/DSEG7Classic-BoldItalic.woff2`; a document exported by a plugin, which takes `intranet.css`, does not fetch it.
- The server writes the page as the air is at its loading, from the same sources as `/api/v1/live`; without JavaScript, it stays readable.
- The script reads `/api/v1/live` again every 5 seconds, and keeps the countdowns, to the second, at the time of the server; a session that has become invalid brings it back to the login page.
- The times are those of the broadcasting computer; the API gives them with their time offset.
- Without a session, the home page leads to the login page; a session to validate, to the validation page.

## 13.5 Calendar and documentation

([#542](https://github.com/dascritch/machincast/issues/542), `machincast.webserver.calendar`, `machincast.webserver.pages`)

The calendar comes from the grid (`shared.grid.plan`), like that of the interface ([§ 8.2](8-interface-graphique/8.2-recherche-et-navigation.md)): the occurrences of the events of a period, past as upcoming, even those of a deleted event from before its deletion.
It also gives the occurrences that an event of higher priority covers, like a show under a special.

- Each occurrence has `id`, `name`, `priority`, `start` and `end`, its drawn hours, and `on_air`, the moments when it would be on air.
- `covered`: entirely covered by others, `on_air` empty; `skipped`: a skipped session, which plays nothing; `deleted`: of a deleted event; `defined`: at the defined schedule, neither a permanent background programming, nor an occurrence without end, nor a fallback ([#599](https://github.com/dascritch/machincast/issues/599)).
- `colour`: the colour that a plugin gives to the event or to its priority (`grid.event_colour`, [#635](https://github.com/dascritch/machincast/issues/635)), `#rrggbb`, or `null`; the grid draws it through the attributes of its blocks.
- In hCalendar HTML, each occurrence is a `vevent` (and `h-event`): its name as `summary`, its hours as `dtstart` and `dtend`, its priority as `category`.
- The `/calendar` page shows a week as an hour grid, like the calendar of the interface ([#580](https://github.com/dascritch/machincast/issues/580), `machincast.webserver.hour_grid`): one column per day, from the first day of the week to the last, Monday or Sunday according to `grid.first_day` ([#762](https://github.com/dascritch/machincast/issues/762)), from 0 h to 24 h, or from `grid.day_start` to the same hour the next day ([#787](https://github.com/dascritch/machincast/issues/787), `entries(…, day_start)`, `hour_grid.week(…, day_start)`), the hours on the left, from this start; today in bold, the current time with a red line, and the week of today, those of the day of the calendar: at 2:30 on a Monday, when a day starts at 4 h, it is still Sunday.
	A block keeps its hours, in hCalendar as in its tooltip; the API keeps days from midnight to midnight.
  The grid shows 12 hours in its height, scrolls, and opens at 07:00; the names of the days stay at the top.
  Each day is a section of its own, a single `<svg>` of blocks placed in percentages of its column ([#758](https://github.com/dascritch/machincast/issues/758)): the `intranet.css` style sheet, without a script nor a style attribute, lines them up side by side, and shows only one under 40 rem, today, or the first day of a week where it is not.
  An anchor of the address, `#jour-3`, shows this single day at full width, with its « Previous day » and « Next day » links (the anchor of another day, or the neighbouring week at the edge of the week, with `#jour-7` or `#jour-1`), and « Whole week » brings back the columns: all of this is handled in the browser, without a new request.
  Each hour of each day has its anchor, `#jour-3-heure-07`, which shows this day and scrolls the grid to it ([#887](https://github.com/dascritch/machincast/issues/887)); each day has its strip of hours, of which the style sheet shows only one when the days are side by side.
  Under 40 rem, two links above the grid, « Today » (« First day » in a week without today) and « Whole week », the latter, `#semaine`, stacking the seven days, each with its strip, its name (a link to its anchor) and its whole-day band, the page scrolling.
  The standalone documents of the `calendar` and `push` plugins keep the whole week at printing; on screen, they have the same `viewport` as the intranet and switch like it, a phone without it drawing them at 980 px ([#889](https://github.com/dascritch/machincast/issues/889)).
  In the strip of the hours, the middle of each hour is on its line; « 00:00 », at the top edge, hangs under its own ([#717](https://github.com/dascritch/machincast/issues/717)).
  `?week=<a day of the week>` chooses the week; the page leads to the previous one, to that of today and to the next one.
  A block only says its name, its mentions and its details; `?details=1` adds its hours and its priority, which the tooltip always gives, and the page leads from one view to the other, « Show the hours and the priorities » or « Hide the hours and the priorities », the links of the weeks keeping this choice ([#717](https://github.com/dascritch/machincast/issues/717)).
- The page shows the **agenda** ([#599](https://github.com/dascritch/machincast/issues/599), `machincast.webserver.agenda`): a single layer, what will go on air; the API, for its part, keeps the whole calendar.
  Only the occurrences at the defined schedule (`defined`) are there, without a skipped session nor a deleted event, and only at the moments when they are on air: a show that a special replaces does not appear; one that a special cuts appears before and after it, in two blocks.
  Only what ends after now is there: the ongoing and the upcoming.
  Each piece is a block at its hours, in the colour of its priority, as in the interface; the pieces never overlap.
- The agenda is a reusable element: `agenda.items` and `agenda.week` give its pieces, `agenda.render` its HTML (`agenda.html.jinja`, a `<section class="agenda">` as an hour grid), which the page includes; a plugin takes it up for another use, a PDF export for example, through `Tools.agenda`.
  Hovering a block gives its name, its priority, its hours and what plays of it.
- The hour grid is taken up outside the intranet, in a standalone document ([#715](https://github.com/dascritch/machincast/issues/715), `hour_grid.document`): the exported schedule of the « calendar » plugin ([§ 14.16](14-plugins/14.16-calendrier.md)) and the grid that the « push » plugin pushes ([§ 14.14](14-plugins/14.14-push.md)).
  Each session is an `hour_grid.Exported` there (its event, its name with its mentions, its priority, its hours, its colour, cancelled hatched, and its details, the metadata, in HTML under its name, `hour_grid.metadata_html`, and the address of its page, `link`, whose link its whole block is, `<a class="lien" aria-label="<name>">`, its frame thickened on hover and on focus, a value that is not an `http://` or `https://` address ignored, `hour_grid.web_address`, [#761](https://github.com/dascritch/machincast/issues/761)); `hour_grid.weeks` makes the weeks of them, from the first day of the week to the last, without a day in bold nor a line of the current time, the days starting at `grid.day_start` ([#817](https://github.com/dascritch/machincast/issues/817)); `hour_grid.typical_week` makes a typical week of them, without dates.
  The document is without a script, the style sheet of the intranet included (`hour_grid.stylesheet`), with what it adds: the whole day, without scrolling; at printing, one week per page, A4 landscape.
- A block coloured by a plugin writes its name in white (`texte-clair`) on a colour that is too dark: that of the air when it is there at the top of the block, otherwise its faded background ([#715](https://github.com/dascritch/machincast/issues/715)).
- The grid is in SVG, without a script nor a `style` attribute, which the Content-Security-Policy refuses: each block is placed by the attributes of its SVG, and its text stays in hCalendar.
  The script only opens it at 07:00; without it, it opens at 0 h.
- The `/documentation` page leads to the on-air guide and to this specification of the intranet, at the installed version: that of the tag of the release, or `main` (`interface.version.documentation`).
