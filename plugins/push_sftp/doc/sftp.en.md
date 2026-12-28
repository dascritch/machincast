# Placing the documents on a server, over SFTP

The « SFTP for Push » plugin adds a sending mode to [Push](../../push/doc/push.en.md), **SFTP**.
It places each document, under its name, in a directory of the server of a partner.
The destinations, the publications and their templates are set in the window of Push.

The administrator of the computer enables it in the **Broadcast service settings…**, “Plugins” tab; ticking it also ticks “Push”.

## Setting the destination

Ask your partner for the address of the server, its port, the username of the account, the directory where to place the files, and the fingerprint of the server.

1. Create the destination, then choose **Sending mode**: **SFTP**.
2. **Address**: `sftp://sftp.partner.example/antenna`, the server then the directory. A port other than 22 is written after the server, `sftp://sftp.partner.example:2222/antenna`.
	A directory inside that of the account is written with `~`: `sftp://sftp.partner.example/~/antenna`.
3. **Username**, and **Password**, or an [SSH key](#with-an-ssh-key).
4. **Test the destination**. The first time, nothing is sent: the test gives the fingerprint that the server shows, “SHA256:…”.
5. Compare this fingerprint with that of your partner, then paste it in **Fingerprint of the server**.
6. **Test the destination** again: “Sent: placed in /antenna, on sftp.partner.example”. Then **Save**.

The fingerprint proves that it is the server of your partner, and not another one in its place: without it, MachinCast sends nothing, not even the password.
If the test says one day “shows another fingerprint”, ask your partner whether the server changed before replacing it.

## With an SSH key

A key avoids exchanging a password.

1. **Generate an SSH key**: the public key is shown.
2. **Save** the destination.
3. **Copy the public key**, and send it to your partner, who adds it to the account.

The public key is not a secret.
The private key is stored encrypted, and is never shown; generating a new key makes the old one useless.

## What your partner sees

Each file is written next to the previous one, then replaces it in one go: whoever reads it gets the old one or the new one, never a part.
The directory must exist: MachinCast does not create it.
A sound file (`.mp3`, `.wav`…) is never written: Push refuses to save the publication.
