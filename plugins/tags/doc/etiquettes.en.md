# Tags

The « Tags » plugin describes the sounds in your own words: « rockabilly », « calm », « 120bpm »…
Each tag has a type, which you name too: « Genre », « Mood », « Tempo »…

## Putting tags on a sound

1. Open the card of the sound, a file or a stream.
2. In the **Tags** block, under « Metadata », type a few letters into **Add a tag…**
	The existing tags are proposed, with their type, whatever the case and the accents.
	Typing the name of a type proposes all of its tags.
3. Choose one, or type its whole name then Enter.
4. Save the card.

Each tag of the sound shows in its pill, with its type: « Mood: festive ».
Its **×** removes it.
Nothing changes before the card is saved, and **Cancel the changes** brings the tags back as they were.

Collapsed, the block still shows the tags, after its title.

## Tagging several sounds at once

In the list of sounds, the card of a bank or a search, choose the sounds (Ctrl or Shift for several), then right-click one of them:

- **Add a tag…** opens the same entry, for all these sounds.
	Choosing the tag adds it at once to those that do not have it.
- **Remove a tag** shows the ones these sounds carry, each with their number: « Mood: festive (12) ».
	Choosing one removes it from these sounds, after a confirmation if there are several.

The status bar tells how many sounds have changed.
Both actions are saved at once, without going through a card.

In a search, they apply only to the sounds among the chosen results.
In a bank, a file just dropped there can only get a tag once the bank is saved.

## Searching by tag

The Search tab (Ctrl+F) has a list to the right of the text:

- a tag only shows the sounds that carry it;
- **Without any tag** shows those that have none, to finish tagging a library.

The typed text narrows it further; it is not required.
Then choose the sounds found to copy them into a bank, or to add a tag to them with a right click.

A reopened search takes back its text, not its tag.

## Creating a tag

A name that nothing proposes is new: the card asks for its type.
Choose it in the list, or type another one, then click **Create**.
If the name is only the start of an existing tag, such as « cal » for « calm », Enter also asks for its type.

The tag, and its type if it is new, are only created when the card is saved.
A name typed but not added refuses the saving, so as not to get lost: add it, or clear it.

« Calm » and « calm » are the same tag.

A tag removed from its last sound is still proposed, until it is deleted.

## Managing the types and the tags

**Plugins → Tags…** menu: the window shows each type, then its tags, with the number of sounds of each.
Each change is saved at once.

- **Rename**: double-click a name, or choose it then click **Rename**, type it, then Enter.
	The name of another tag of the same type offers to **merge** both: one disappears, and its sounds get the other.
- **Delete…**: the tag leaves all its sounds, after a confirmation that tells how many carry it.
	A type is deleted once its tags are.
- **Only one per sound**: ticked for a type, a sound carries only one tag of it, and putting another one replaces it.
	As long as sounds carry several, the window refuses it and tells how many.

A greyed type is reserved to another plugin, which its tooltip names: its tags are read in the cards, but only that plugin changes them.

## Taking the genre written in the files

Many files already tell their genre.
**Plugins → Tags…** menu, tick **Tag each file read with the genre written in it**: the « Genre » type is created if it is missing, and each file that Machin indexer reads from then on gets its tag there.

- The option is unticked at first, and applies as soon as it is ticked, without restarting anything.
- A sound already indexed only gets it if its file is read again: when it changes, or by a full audit that reads everything again, `Machin indexer --full-audit --force`.
- The genre is taken as it is written: « Rock/Pop » makes a single tag.
	If it was corrected in the card of the sound, the corrected genre is taken.
- **A tag you remove does not come back.**
	Only another genre in the file puts a new one, in place of the previous one.
- If the type accepts only one tag per sound, the one you chose stays.
- The type can be renamed: it still gets the genre of the files.
- A tag renamed, or merged into another, keeps its sounds, but the next file that carries the old name creates it again.

The file is never changed.

Once disabled, the plugin no longer shows the tags; they come back as they were if it is enabled again.
