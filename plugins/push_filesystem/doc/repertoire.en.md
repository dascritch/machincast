# Publishing the documents in a directory

The « Directory for Push » plugin adds a sending mode to [Push](../../push/doc/push.en.md), **Directory of the computer**.
It writes each document, under its name, in a directory of the computer: that of a web server installed there, or a network share.
The destinations, the publications and their templates are set in the window of Push.

The administrator of the computer enables it in the **Broadcast service settings…**, “Plugins” tab; ticking it also ticks “Push”.

## Trying without publishing anything

Leave **Directory** empty: the documents are written in `/tmp/machincast-push-machincast/<destination>`, to look at them.
Nothing goes anywhere else.

## Publishing

1. Create the destination, then choose **Sending mode**: **Directory of the computer**.
2. **Choose the directory…**, or type its path. It must exist: MachinCast does not create it.
3. For a network share, tick **Only if a network share is mounted there**. Otherwise, a share that went down would let the documents be written on the disk of the computer, where nobody sees them.
4. **Test the destination**, then **Save**.

The broadcast service does the writing, with the account `machincast`, not the person in front of the screen.
If it does not have the right to, the test says so: “the account “machincast” cannot write in it”.
MachinCast never changes the rights of a directory: the administrator gives them, for instance like this:

```bash
sudo setfacl --modify u:machincast:rwx /srv/www/antenna
sudo -u machincast test -w /srv/www/antenna && echo "the service can write there"
```

## An NFS share

The administrator mounts it, in `/etc/fstab`, then `sudo mount /mnt/share`:

```text
server.radio:/export/antenna  /mnt/share  nfs  soft,timeo=50,retrans=2,_netdev,nofail  0  0
```

`soft` matters: without it, a server that is off blocks the sending until it comes back, instead of failing.
A Windows share (`cifs`) is mounted in the same way.

## What MachinCast does not write

- A file already there, that it did not create, is never replaced: the sending fails, and nothing is written. Choose another document name, or remove the file.
- A sound file (`.mp3`, `.wav`…) is never written: Push refuses to save the publication.

Each file is replaced in one go: whoever reads it gets the old one or the new one, never a part.
