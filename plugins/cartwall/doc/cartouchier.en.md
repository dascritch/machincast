# The cartwall

The cartwall adds to the home page of Machin webserver, under the live on-air block, the buttons of the connected account, made for a touch screen in the studio: no separate page, nor an entry in the banner.

## What the home page shows

At the top, the live antenna: the time, the public text, the current event (start, end, time left) and the next one (start, end), the current sound (duration, time left) and the next one (duration, time before its start).
The countdowns are shown to the second, computed to the hundredth; the page reloads by itself.

Below, the « Cartwall » section: the buttons of the connected account, wide, each in its colour.
An account without a button keeps the home page as it is.
A greyed-out button cannot be used now; its tooltip says why:

- it inserts a sound from a bank marked « do not repeat », and the sound on air comes from it;
- what it targets, a sequence, a bank or a fallback, is deleted.

A « consult » account sees the antenna, and its buttons greyed out: only an « API actions » account presses them.

## Pressing

Each button asks Machin player for an action, on behalf of the connected account, and the line under the buttons tells the answer: ✓ done, ✗ refused with its reason (for example « no sequence on air »), or ⚠ unknown outcome when Machin player did not answer.
In that last case, check the antenna before pressing again: the cartwall sends the same request again, which Machin player recognises so it does not replay it as long as it has not restarted.
A restart of Machin player erases that memory, and a request sent again with the old identifier would then be replayed.
The log of MachinCast records each action with the account that asked for it; the Incidents tab shows the action, or the reason of its refusal.

The possible actions are those of the « Broadcast » menu of the interface, except starting and stopping the broadcast:

| Action | What it does |
| --- | --- |
| Skip to the next sound | The current sound fades out, the next sound starts. |
| Skip after the sequence | The current sequence stops, the rest of the list resumes. |
| Cut the event by the background programming | The current show stops, the background programming takes the air back. |
| Back to the start of the sound, Back to the start of the event, Restart the sequence | Plays again from the start. |
| Advance the next event | The next event starts at once, until its planned end. |
| Cut the antenna by a fallback, by a feed | The fallback, or the stream of the feed, holds the air until the planned end of the cut show. |
| Insert a sequence, a sound of a bank after this sound | Plays after the current sound, with, if the button sets it, a blank of 5 seconds before, after, or both. |

## Setting the buttons

In Machin interface, « Plugins » menu, « Cartwall… »: choose the account, then, for each button, its label, its colour (`#rrggbb`), its action, what it targets (a sequence, a bank, a fallback or a feed) and, for an insertion, its blank.
As long as the label is not written, it fills itself with the name of the action and its target, for example « Cut the antenna by a fallback “Attente” »; a written label, or that of a button already saved, is never replaced.
« ➕ Add » puts it at the end, « Replace » changes the chosen button, « ↥ Move up » and « ↧ Move down » move it, « ➖ Remove » takes it away.
Each change is saved at once; the home page shows it at its next load.

For example, the « Infos » show will have « Cut the antenna » by the fallback, and insertions of the « Identifiant station court » bank, of the « Partenariats » sequence and of the « Chronique info » sequence; the « Les gaufres électriques » show will have insertions of the « Identifiant station court », « Identifiant station long » and « Musiques jazz » banks.
