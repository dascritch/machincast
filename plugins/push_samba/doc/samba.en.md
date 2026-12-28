# Placing the documents on a Windows share

The « Windows share for Push » plugin adds a sending mode to [Push](../../push/doc/push.en.md), **Windows or Samba share**.
It places each document, under its name, on the share of a Windows computer, of a NAS or of a Samba server.
The destinations, the publications and their templates are set in the window of Push.

The administrator of the computer enables it in the **Broadcast service settings…**, “Plugins” tab; ticking it also ticks “Push”.

## Setting the destination

1. Create the destination, then choose **Sending mode**: **Windows or Samba share**.
2. **Address**: `smb://server/share/directory`. The way Windows writes it also works: `\\server\share\directory`.
3. **Username** and **Password** of an account that has the right to write on this share. **Domain** stays empty, except in a company network with a Windows domain.
4. **Test the destination**, then **Save**.

Nothing has to be mounted on the computer: MachinCast connects by itself, the time of a placing.
A share already mounted by the administrator is rather set with [Directory for Push](../../push_filesystem/doc/repertoire.en.md).

## When it does not work

| The test says | What to do |
| --- | --- |
| “the server refuses the account” | Check the username and the password; in a company, the domain. |
| “share or directory not found” | Check the address. The directory must exist: MachinCast does not create it. |
| “the account cannot write” | Ask whoever manages the share to give this account the right to write. |
| “Failed to connect” | The server is off, or a firewall closes port 445. |

A very old NAS, which only knows the first version of the protocol, “SMB 1”, is not supported: it is no longer safe.

## What readers of the share see

Each file is written next to the previous one, then replaces it in one go: whoever reads it gets the old one or the new one, never a part.
A sound file (`.mp3`, `.wav`…) is never written: Push refuses to save the publication.
