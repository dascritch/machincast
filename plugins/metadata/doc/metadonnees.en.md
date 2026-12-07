# The metadata of the shows

The « Metadata » plugin gives each show, and the station, links, texts, e-mail addresses and images: the podcast, the Facebook page, the partner, the logo… ([#649](https://github.com/dascritch/machincast/issues/649)).
The « Push » plugin sends them to the partners of the station, and the « Calendar » plugin exports them in the schedule.

## Setting the fields

**Plugins** menu, **Metadata**.

1. **➕ Add a field**, then write its **internal name**: lower-case letters without accents, digits and `_`, starting with a letter, `podcast`, `facebook`, `sponsor`, `logo`.
	It is under this name that the push templates write it, `{{ event(0).metadata.podcast }}`.
2. Choose its **type**: **Link**, which starts with `http://` or `https://`; **Text**; **Image**; or **E-mail address**.
3. Write the **value of the station**, or, for an image, **Choose the image…**.
4. Tick **Value of the station if missing** so that a show without a value takes that of the station, like the logo of the station for a show that does not have its own.
5. **Directory of the documents**, **Choose…**: the directory where the images are copied.
6. **Save**.

**➖ Remove the field** also removes its value from all the shows that had one, when saving: renaming a field means removing one and adding another.

## Giving its metadata to a show

1. Open the card of the show, or of the special: the **Metadata** box is under **Fallback of a dropped stream**, one row per field.
	A background programming, a fallback or a breaking event has none.
2. Write each value; for an image, **Choose the image…**.
	A field that takes the value of the station shows it, greyed out, as long as the show does not have its own.
3. Save.
	A badly written link or e-mail address is refused, and the card says why.

A chosen image is **copied** into the directory of the documents, under the name of the field and of the show, `logo-12.png`, or of the station, `logo-radio.png`: the original image is never touched.
The copy is added to the list of the files created by MachinCast; a copy replaced by an image of another extension is erased.
Without a directory of the documents, an image is refused.

## In the publications

- Push ([plugins/push/doc/push.md](../../push/doc/push.en.md)): `event(0).metadata.podcast` for the current event, `show.metadata.podcast` for a session of the grid.
	A field without a value is empty; an image gives the path of its copy, which a document « read from a file of the computer » sends as it is: `{{ event(0).metadata.logo }}`.
- Calendar ([plugins/calendar/doc/calendrier.md](../../calendar/doc/calendrier.en.md)): tick, in **Metadata to show**, the fields to export.
