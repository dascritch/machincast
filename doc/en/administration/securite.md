# Security of the service and application accounts

[Administration guide](README.md) › Security

*[Version française](securite.md)*

- [Principle: one account per use](#principle-one-account-per-use)
- [The accounts of the computer](#the-accounts-of-the-computer)
- [The roles in the database](#the-roles-in-the-database)
- [The sockets of Machin player](#the-sockets-of-machin-player)
- [For the network of the radio, never for the Internet](#for-the-network-of-the-radio-never-for-the-internet)
- [HTTPS only, even through a plain IP address](#https-only-even-through-a-plain-ip-address)
- [The intranet server, open to the network](#the-intranet-server-open-to-the-network)
- [What needs an administrator](#what-needs-an-administrator)
- [Secrets of the plugins](#secrets-of-the-plugins)
- [The sound files](#the-sound-files)
- [Test mode, without the service](#test-mode-without-the-service)
- [Known limits](#known-limits)

## Principle: one account per use

MachinCast runs no program with more rights than it needs. Each program has its system account, and each account takes in the database only the role of its program. A mistake or a flaw in a program therefore only gives what that program can already do.

This is what `./install.sh --service` sets up, on a computer dedicated to the on-air output ([#381](https://github.com/dascritch/machincast/issues/381), [#549](https://github.com/dascritch/machincast/issues/549)). Without the service, on a trial computer, everything runs under the account that launches the programs: see [Test mode](#test-mode-without-the-service).

## The accounts of the computer

| Account | What it runs | Its groups | It reads | It writes |
| --- | --- | --- | --- | --- |
| **The MachinCast account**, the one that installs it | The interface, Machin indexer, the regular tasks (purge, indexing, audit), the database maintenance | `machincast`, `systemd-journal` | The repository, the banks, the logs of the service | Its configuration files, the backups; it owns the production and test databases |
| **`machincast`**, the broadcast service | Machin player, its PipeWire and its WirePlumber | `machincast` | The repository, `/home/machincast`, the banks that `Machin grant-read` gave it to read | `/run/machincast`, `/var/log/machincast`, `/var/lib/machincast` |
| **`machincast-webserver`**, the intranet server | Machin webserver | `machincast-webserver` only | The repository and `machincast.toml`, the database as the `machincast_webserver` role, its socket of Machin player | `/var/lib/machincast-webserver`, its certificate, and nothing else |

- `machincast` and `machincast-webserver` are system accounts, without password or shell: nobody logs in to them.
- The MachinCast account joins the `machincast` group, to read the logs of the service, pre-listen to the on-air output and drive Machin player from the interface. It also joins `systemd-journal`, to read the journal of the service.
- **`machincast-webserver` is not in the `machincast` group.** That group gives the PipeWire of the service, through which sound could be played on air without going through Machin player, as well as the logs, the crash reports and the sound files of `/home/machincast`. The intranet server needs none of these.
- `./install.sh --remove-service` removes both system accounts and their roles in the database.

## The roles in the database

MachinCast connects to PostgreSQL only through the Unix socket, with **peer** authentication: the system account is the login role, without password.

- Four **group roles**, without login, one per program: `machincast_player`, `machincast_indexer`, `machincast_interface` and `machincast_webserver`. Their rights, table by table, are in [Rights of each program in the database](configuration.md#rights-of-each-program-in-the-database).
- Each account can **take** the roles of its programs, **without inheriting their rights** (`WITH INHERIT FALSE, SET TRUE`). Connected, it has access to nothing; each program takes its role as soon as it connects.

| Account | Roles it can take |
| --- | --- |
| The MachinCast account | All four, and it owns the databases |
| `machincast` | `machincast_player` only |
| `machincast-webserver` | `machincast_webserver` only |

**Why separate accounts, and not only roles.** Taking a role bounds the queries of a program that behaves. But a hijacked program, running arbitrary code, could leave that role and get back all the rights of its account. The MachinCast account, which owns the databases, therefore never runs the server open to the network.

The `machincast_webserver` role only reads, except the sessions of the intranet, of which it only changes the validation columns. It cannot accept a connection in place of the desk: only the interface can ([#547](https://github.com/dascritch/machincast/issues/547)).

## The sockets of Machin player

Machin player publishes its state and receives requests (cutting the on-air output, interrupting, inserting, advancing the next event…) through two Unix sockets, with the same protocol.

| Socket | Directory, rights | Who connects | The requests |
| --- | --- | --- | --- |
| `/run/machincast/lecture.sock`, the state socket | `2770`, group `machincast`; the socket in `0660` | Machin player, the interface of the MachinCast account | Without an account: a request that names an API account is ignored |
| `/run/machincast-webserver/intranet.sock`, the socket of the intranet | `2750`, owned by `machincast` and the `machincast-webserver` group; the socket in `0660` | The intranet server only | Each request names the API account that makes it, required |

- A socket does not separate reading from writing: whoever can connect can also send requests. That is why the intranet server has a socket of its own, rather than a place in the `machincast` group.
- Machin player believes the account of a request only on the socket of the intranet, where nobody else connects. The intranet server takes it from the session of the person logged in.
- The log of the database tells, for each on-air action requested, where it comes from (`interface` or `intranet`) and which API account made it. The name of the account stays, even once the account is deleted.
- The journal of Machin webserver notes each identified request to the player: the account, the identifier, the command and the outcome (`done`, `refused` or `unknown`), without sensitive data ([#1173](https://github.com/dascritch/machincast/issues/1173), [#1174](https://github.com/dascritch/machincast/issues/1174)). Machin player keeps the reply in memory by `(account, identifier)` for one minute: sending the same request again within that time does not replay it.

## For the network of the radio, never for the Internet

**MachinCast must never be reachable directly from the Internet.** The on-air computer makes the on-air output: it is protected like a control room, not like a web server.

- **No port forwarding** to the computer from the box or the router of the radio, neither to the port of the intranet (8443 by default) nor to any other.
- **To work remotely, go through the VPN of the radio**: first join its network, then the intranet, as from a computer of the radio.
- **Limit the listening to the network of the radio**: Machin webserver listens by default on all the addresses of the computer (`intranet.address`, `0.0.0.0`). On a computer with several network cards, or a public address, set `intranet.address` to the address on the network of the radio. A firewall on the computer can also accept the port of the intranet only from that network, for instance `sudo ufw allow from 192.168.1.0/24 to any port 8443 proto tcp`.
- **PostgreSQL does not listen for MachinCast**: all its programs connect through the Unix socket of the computer. Nothing requires the database to listen to the network.

**The number of users is limited, by design.** The intranet and its API serve the team of the radio, not a public:

- each account is created by hand, in the **API** tab of the interface, at the desk; there is no sign-up, nor password recovery;
- each connection is accepted by hand, at the desk, and an account has only two connections waiting at a time;
- each on-air action requested from the intranet is logged with the account that made it.

It is therefore managed like the keys of the studio: a few personal accounts, one per person, never shared, disabled when the person leaves the team. For a public, a page of the radio publishes the current title (the HTML and `.pls` outputs of Machin player); it does not go through the intranet.

## HTTPS only, even through a plain IP address

**All communications with Machin webserver are encrypted, in HTTPS, without exception** ([#538](https://github.com/dascritch/machincast/issues/538)): the pages, the API, the login, its cookies and its tokens.

- **No port in clear.** Machin webserver listens only in TLS; a request in plain HTTP on its port gets no HTTP answer. There is no redirection from clear to encrypted either, which would let the first request through in clear.
- **Even through a plain IP address.** The network of a radio often has neither an internal domain name nor a certificate authority. Without a certificate given, Machin webserver generates one, in the name of the computer and of **each of its IP addresses**: `https://10.0.0.12:8443/` is encrypted as a name would be.
- **The first contact is checked.** This certificate is self-signed: the browser warns at the first connection. Compare the fingerprint it shows with the one the journal of Machin webserver gives at startup (`intranet on https://10.0.0.12:8443/, certificate 9B:21:…`), then accept it. A certificate from the certificate authority of the radio, given by `intranet.certificate` and `intranet.key`, avoids this warning.
- **The browser never comes back in clear.** Each answer asks it to (`Strict-Transport-Security`), and the session cookie only leaves over an encrypted connection (`Secure`).
- **For a script that calls the API**, give it the certificate to trust (for instance `curl --cacert cert.pem`), rather than disabling the check (`curl -k`), which would expose it to interception.

Why even on the network of the radio: the Wi-Fi of shared premises, a guest computer or a compromised device are enough to read what passes in clear. The password, the code given at the desk and the session token therefore never pass in clear, whatever the network.

## The intranet server, open to the network

Machin webserver is the only MachinCast program that listens to the network. It is **switched off by default**, and is switched on in **File → Broadcast service settings…**, **Intranet** page ([Intranet server](commandes.md#intranet-server-machin-webserver)).

**The plugins** ([#999](https://github.com/dascritch/machincast/issues/999)): switched on, it does not start without the **API** plugin, to tick in the **Plugins** page of the same settings, and then only opens the login and the API; its pages also need the **Web space** plugin. Nothing else opens them, neither an existing account nor a past connection. Unticking one of these plugins restarts the server, which closes at once what it opened.

**The transport**: HTTPS only ([above](#https-only-even-through-a-plain-ip-address)). Each answer also forbids the browser to show the page in a frame, to load a resource from elsewhere or to keep the page in cache, and a form sent from another site is refused: the intranet relies first on what the browser says of where the form comes from, which a page cannot forge ([#571](https://github.com/dascritch/machincast/issues/571)).

**The connections**

- Only the accounts of the **API** tab connect. Passwords have at least 12 characters, and the database keeps only their salted scrypt hash.
- An unknown name, a disabled account or a wrong password get the same answer, in the same time.
- **Each connection is decided at the desk**: the orange banner of the interface tells who asks to connect, from where and with which browser. **Accept** shows a 6-digit code, to give to the person; **Refuse** closes the door. Before the acceptance, no code is even tried ([#547](https://github.com/dascritch/machincast/issues/547)).
- **The service settings ask for an administrator** ([#603](https://github.com/dascritch/machincast/issues/603)): with the service installed, **File → Broadcast service settings…** asks, through polkit, for an administrator's password, the account's own if it is one; without it, the window opens for consultation only. The on-air level, the sound card or the intranet are thus not changed by mistake in the studio.
- **A validated browser is kept** ([#601](https://github.com/dascritch/machincast/issues/601)): the first connection only applies once per browser and per account. The **API** tab counts the known browsers of each account and forgets them; changing the password of an account, or disabling it, forgets them too.
- **The second factor is set** ([#601](https://github.com/dascritch/machincast/issues/601)), **Intranet** page, **Second factor**, for each connection, even from a known browser: **None**, by default, the password is enough; **Authentication app**, the 6-digit code of an app such as FreeOTP, Aegis or Google Authenticator, whose key is set in the **API** tab; **Validation at the desk**, at each connection.
- **The first connection is set** ([#600](https://github.com/dascritch/machincast/issues/600)), **Intranet** page of the service settings, **First connection**: **Validation at the desk, with a code**, by default, the safest; **Validation at the desk**, without a code, when the studio surely knows who connects; **No validation**, for a trial computer only. In production, the intranet server installed as a service, **No validation** is greyed out, and Machin webserver asks for the desk and its code anyway.
- Five wrong codes from the same address or the same account make it wait a quarter of an hour, and an account has only two connections waiting at a time: a stolen password is not enough to force the code.
- A session lasts 12 hours by default. Changing the password of an account, or disabling it, ends all its sessions, which enabling it again does not revive ([#548](https://github.com/dascritch/machincast/issues/548)).
- The session cookie is never sent in clear, nor read by a script of the page, nor sent from another site; the database keeps only its hash.

**The partitioning of the unit** (`machincast-webserver.service`)

- The whole system is read-only, the repository and `machincast.toml` included; only its state directory, `/var/lib/machincast-webserver`, and its log, `/var/log/machincast/Machin_webserver.log`, are writable.
- No personal directory is visible, no device, no kernel capability; in `/proc`, only its own processes, without the settings or the state of the kernel ([#556](https://github.com/dascritch/machincast/issues/556)).
- Only Unix, IP and netlink sockets are allowed (netlink to read the addresses of the computer), and only the system calls of an ordinary service, without the privileged ones; `capset` stays allowed, which `ip` calls to drop its capabilities, even without any ([#556](https://github.com/dascritch/machincast/issues/556)): it can only remove some.
- `systemd-analyze security machincast-webserver` measures this partitioning.

**The log** ([#578](https://github.com/dascritch/machincast/issues/578))

Its messages go to the system journal, `journalctl -u machincast-webserver`, and to `/var/log/machincast/Machin_webserver.log`, which a log analyser can follow.
`install.sh --service` prepares this file for the account of the intranet server and the `machincast` group, which reads it; logrotate rotates it with the other logs.
The account of the intranet server can only go through `/var/log/machincast`: it can neither list it, nor read the logs of Machin player and of the other programs.

Each connection, accepted or refused, and each validation code leaves a line, the address of the remote computer in brackets at the head of the message; a refusal is a `WARNING`.
The password and the code are never in it; the name typed is cut at 64 characters, without line breaks, and comes after the address: it cannot make another address look guilty.

```text
2026-11-21T18:52:01+01:00 WARNING [10.0.0.31] intranet connection refused, user “regie”: unknown user, disabled account or wrong password
2026-11-21T18:52:02+01:00 INFO [10.0.0.31] intranet connection of “regie”, to validate at the desk
2026-11-21T18:52:40+01:00 WARNING [10.0.0.31] wrong validation code, user “regie”
2026-11-21T18:53:05+01:00 INFO [10.0.0.31] intranet connection of “regie” validated at the desk
```

For instance, for **fail2ban** to block an address after five refusals within a quarter of an hour, like the intranet itself, but for an hour and on every port, a filter `/etc/fail2ban/filter.d/machincast-webserver.conf`:

```ini
[Definition]
failregex = ^\s*WARNING \[<HOST>\]
ignoreregex =
```

and a jail `/etc/fail2ban/jail.d/machincast-webserver.conf`, the port being that of `intranet.port`:

```ini
[machincast-webserver]
enabled  = true
port     = 8443
logpath  = /var/log/machincast/Machin_webserver.log
maxretry = 5
findtime = 15m
bantime  = 1h
```

`fail2ban-regex /var/log/machincast/Machin_webserver.log /etc/fail2ban/filter.d/machincast-webserver.conf` checks the filter against the log.
The address heads the message in every language of MachinCast: the filter does not depend on the language of the computer.
After `install.sh --remove-service`, the logs stay; the right of the intranet server account to go through `/var/log/machincast` goes with `sudo rm -r /var/log/machincast`.

## What needs an administrator

- **Installing or removing the service**, `./install.sh --service` or `--remove-service`, asks for `sudo`: accounts, units, rules and fragments of the system. install.sh runs with your own account, and asks for `sudo` only for these steps.
- **Starting, stopping or restarting** the broadcast service or the intranet server from the interface: the polkit rule allows it to the MachinCast account only, with the password of an administrator. It allows nothing else, nor on another unit.
	An administrator account (group `sudo`) gives its own password, kept for a few minutes; another account, the password of an administrator ([#558](https://github.com/dascritch/machincast/issues/558)).
	Without a password dialog on the desktop, in an `ssh -X` session for example, it is asked in a terminal window that the interface opens; without a terminal, the interface gives the `sudo systemctl …` command to run.
- **Powering off, rebooting or suspending the computer** asks for the password of an administrator, from any account; the power keys, the lid and Ctrl+Alt+Del on the console are ignored ([#448](https://github.com/dascritch/machincast/issues/448)).

## Secrets of the plugins

([#123](https://github.com/dascritch/machincast/issues/123))

The settings of the plugins that talk to other services, such as the destinations of the « push » plugin, are in the `parameters` table of the database: their plain settings, and their secrets (password, token, API key) encrypted by pgcrypto, in AES-256 (`pgp_sym_encrypt`).

- **The key is in `machincast.toml`**, `parameters.key`, never in the database: a backup of the database (`Machin backup-db`, `pg_dump`) does not give the secrets without it. `./install.sh` writes one at random, of 64 characters, when it is missing.
	Keep it with the configuration, apart from the backup of the database, and never share it: without it, the secrets in the database can no longer be read, and must be typed again.
- **The key goes to PostgreSQL** with each reading or writing of a secret, through the Unix socket of the computer. Do not enable the logging of the queries and their parameters (`log_statement = 'all'`, `log_parameter_max_length`) on the PostgreSQL server: the key would appear there.
- **Only Machin player and Machin interface read the table** (roles `machincast_player` and `machincast_interface`); the interface writes it, and Machin player only writes to it, at its start, the parameters of `machincast.toml`, without deleting any. The intranet server and the indexing have no access to it.
- **The interface never shows a secret again**: a field left empty keeps the saved secret.
- **The PHP implant** of the « php_implant » plugin, a sending mode of « push » ([#665](https://github.com/dascritch/machincast/issues/665)), put on a website, only accepts the sendings signed with the Ed25519 private key of its destination, kept encrypted in the database, with its token, within 5 minutes of its clock, and only writes in its directory, files named `\w{4,16}` with the extensions `xml`, `json`, `html`, `svg`, `csv`, `jpg` and `ics`. An intercepted sending can be replayed during these 5 minutes: it only drops the same document again. Serve the site in HTTPS, so that the token does not travel in clear.
- **Deployment by Ansible**: the Ansible role writes `machincast.toml` with the secrets, in the `[parameters.<scope>.<name>.secret]` subsections, then runs `./install.sh`. The « Parameters » step encrypts them in the database, then removes them from the file, each replaced by a dated comment (`# password : stored encrypted in the database on 2026-12-01, removed from this file`).
	A new import, at the installation or at the start of Machin player and Machin interface, takes up a parameter of the file modified after its row in the database, and keeps the secrets already in the database; to change a secret, the Ansible role rewrites it in the file, and runs `./install.sh` again, or restarts the service.
	The broadcast service, under the `machincast` account, cannot always rewrite the file: it then encrypts the secrets in the database without removing them, and its journal says to run `./install.sh`.
	An Ansible that compares the file to its template will see it change after each installation: make it ignore these subsections, or do not replay the task once the secrets are imported.

## The sound files

- **MachinCast never writes, renames, moves, replaces or deletes a sound file**, nor a bank directory: deleting a sound or a bank only removes its entry in the database ([#96](https://github.com/dascritch/machincast/issues/96)). See [Sound files are never modified](configuration.md#sound-files-are-never-modified).
- The only exception is moving the sound files out of a personal directory, explicitly accepted at `./install.sh --service`.
- `Machin grant-read` gives only the `machincast` account the reading of the banks, through ACLs, without changing the owner nor the rights of the group. It refuses to touch the rights of a personal directory or of a system tree (`/etc`, `/usr`, `/media`, `/mnt`…) ([#381](https://github.com/dascritch/machincast/issues/381)).
- The intranet server reads no sound file: its API only gives what is in the database.

## Test mode, without the service

Without `./install.sh --service`, on a trial computer, all programs run under the account that launches them. The **Intranet** page of the settings reminds it.

| | With the service | In test mode |
| --- | --- | --- |
| Machin player | As `machincast`, with its PipeWire | As your account, in a terminal |
| Machin webserver | As `machincast-webserver`, partitioned unit | As your account, in a terminal, without partitioning |
| Roles in the database | One per account | Your account takes each of them, but it also owns the databases |
| Sockets of Machin player | In `/run/machincast` and `/run/machincast-webserver`, to their groups | In `$XDG_RUNTIME_DIR/machincast`, private to your account |
| Messages | System journal, and `/var/log/machincast` for Machin player and Machin webserver | The terminal, and `/var/log/machincast` if your account can write there |

The protocol of the sockets is the same: the API account stays required on the socket of the intranet, and the log tells where each action comes from. Test mode is for trying MachinCast and the intranet, **not for opening the computer to the network of the radio**.

## Known limits

- The self-signed certificate is made again when an address of the computer changes, in DHCP: each browser must then accept it again, comparing its fingerprint. A certificate given by the certificate authority of the radio (`intranet.certificate` and `intranet.key`) avoids it.
- The findings of the security review still to fix are followed in [#546](https://github.com/dascritch/machincast/issues/546).
