# Dropping the documents onto a website, through a PHP implant

The plugin « PHP implant for Push » adds a sending mode to [Push](../../push/doc/push.en.md), **PHP implant**.
The destinations, the publications and their templates are set in the window of Push.

The administrator of the computer enables it in the **Broadcast service settings…**, « Plugins » tab; ticking it also ticks « Push ».

## Placing the implant

Without a sending address at the partner's, MachinCast itself drops the files onto a website, through a small PHP script to place there, the implant: the partner, or a device, then only has to read the files, for example `https://radio.example/direct/onair.xml`.

1. Create the destination, then choose **Sending mode**: **PHP implant**.
2. **Generate the PHP implant…**, then choose where to write it on the computer: the script `implant_machincast_XXXX.php` is written there, and the destination saved with its key; a window says where it is written, or why it is not (no destination chosen, no key of the secrets, directory where one cannot write).
3. Copy this script onto the web server, into the directory where the files must go: it only writes there, and only files of 4 to 16 letters, digits or `_`, with the extension `xml`, `json`, `html`, `svg`, `csv`, `jpg` or `ics`. It needs PHP 7.2 at least, with sodium, present by default.
4. **Address**: that of the script on the server, name of the script included, `https://radio.example/direct/implant_machincast_XXXX.php`; **Copy the name of the script** puts it into the clipboard, to paste at the end of the address. Then **Save**, and **Test the destination**.
	An « HTTP 404 » answer most often comes from an address that stops at the directory, `https://radio.example/direct/`: the window says so, with the name of the script to add to it.

All the documents of a publication go in a single sending to the implant.
The script only recognises its destination: MachinCast signs each sending with a key that it alone keeps, encrypted in the database, and joins an 8-character token to it; the script refuses everything else, another method than POST, another token, a false signature or one older than 5 minutes, a file name not allowed.
Generating the implant again changes the key and the token: the old script no longer accepts anything, and the new one replaces it on the server.
The old script can be removed from the server as soon as the destination is saved: nothing calls it any more.

Push refuses to save a publication that has a document whose file name the implant would refuse.

## Keeping the implant up to date

The implant has a version number, which changes when its script changes: a fixed security flaw, another way of signing the sendings.
After an update of MachinCast, a destination whose implant is older than that of the plugin reports it:

- the **Plugins** menu says so next to the entry of Push, with the warning icon: « Push… — PHP implant to generate again: website »;
- in the **Destinations** tab, the note of the implant gives its version, that of the plugin, and what the versions since bring; the button becomes **Generate the PHP implant again…**.

Generate the implant again, then replace the old script with the new one on the server, correcting the **Address** with the new name of the script; **Test the destination** confirms: « Sent: HTTP 200, PHP implant version 2 ».
If the server kept the old script, the test says so: « The PHP implant on the server is version 1, and the plugin is at version 2: generate it again, then replace it on the web server. »
The implant only gives its version to a sending of MachinCast that it recognised; an implant from before this version does not give it, and counts as version 1.
