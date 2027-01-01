# Public titling

The « Public titling » plugin offers, on the cards, the choice of hiding the artist and title and the public name that replaces them.

- The cards: [Event card](../../../doc/en/utilisateur/aide/fiche-evenement.md), [Sequence card](../../../doc/en/utilisateur/aide/fiche-sequence.md), [Bank card](../../../doc/en/utilisateur/aide/fiche-banque.md), [Sound card](../../../doc/en/utilisateur/aide/fiche-sonore.md), which only has **Artist and title**.
- What decides, and what the listeners read: [Public page and hiding](../../../doc/en/utilisateur/antenne.md#public-page-and-hiding).

## Laying out the artist and the title

The public name of a bank, a sequence or an event is:

- a **fixed text**, such as `The Morning Show`: listeners read it instead of a hidden artist and title;
- a **format**, which quotes `{artist}` or `{title}`: it lays out the artist and the title when they are shown.

| Public name | What listeners read |
| --- | --- |
| `♪ {artist} - {title} - My Station` | ♪ The Electric Waffles - Midnight Coffee - My Station |
| `{title}, by {artist}` | Midnight Coffee, by The Electric Waffles |
| `The Morning Show: {title}` | The Morning Show: Midnight Coffee |

The help icon, on the right of the **Public name** field, gives these examples; **Use** puts one into the field.
The **preview**, under the **Artist and title** field, shows what a listener would read for a made-up sound, at each keystroke.

- **Several formats**: the first one that fits is used, that of the event, then of the sequence, then of the bank.
- **A sound without an artist or a title**: a format is only used if the sound has everything it quotes.
- **Hidden**: a format is never used, it would show what is hidden.
- **In a published schedule** or the calendar, a show whose public name is a format keeps its internal name.
- **In a stream with titles in ISO-8859-1**, a character such as `♪` becomes `?`.

## Enabling

Without the plugin, these fields are hidden; what was entered there stays applied.
To enable it, tick « Public titling » in the « Plugins » tab of the « Broadcast service settings… », then restart the interface.
