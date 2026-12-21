# Help on the On air tab

![The On air tab, its elements numbered as below](../../captures/aide/antenne.png)

The On air tab shows what is playing and what will play, live.
The numbers refer to the picture; **Help → Contextual help**, or <kbd>F1</kbd>, gives each of these helps as a tooltip, on the element itself.

1. **Time** (`hour`) : the time of the workstation, to the second, in display digits; its tooltip gives the date.
2. **Public text** (`public_text`) : the text of the current sound, as the public page of the radio shows it; `—` without text, for instance for a hidden sound.
3. **Broadcast state** (`playback_state`) : `On air`, `Dead air` or `Stopped`; its outline is red when the broadcast service is installed, green on a trial workstation.
4. **On-air monitor** (`monitor`) : the headphones, in the box of the broadcast state, only while it runs; listens to what goes on air, in the monitor window; while listening, it becomes **Stop the on-air monitor**.
5. **Event on air** (`on_air_event`) : its name and hours, or “permanent” for a background programming.
6. **Current sound** (`ongoing_frame`) : 🟥 when it plays, ⛶ otherwise; the artist, the title, the event, the sequence and the bank it comes from, its schedule and its timeline, or for a stream the cartouche of the time left; the right-click offers to go back to its start, to restart the sequence or the event, and to copy its location.
7. **Card of the current sound** (`open_ongoing_sound`) : opens its card; the buttons next to it open those of its event, its sequence and its bank.
8. **VU meter** (`vu_meter`) : under the indicator of the window, ⛶, 🟩 or 🟥, the real level on air, channel by channel, with its **Clipping** and **Dead air** lights; a click opens the on-air monitor.
9. **Next sound** (`next_frame`) : the one that will play next, even drawn at random, 🟥 if it has started fading in, and **Healthy** if it is ready; its last seconds, a cartouche counts them down; a double-click on its timeline opens its pre-listen; the right-click also offers its pre-listen, to jump to it at once, or to bring the next event forward.
10. **Pre-listen of the next sound** (`preview_next`) : listening on headphones, without touching the air.
11. **Sounds** (`sounds_frame`) : a single table, in the order of time, the oldest at the bottom: the next 5 sounds, the furthest at the top, those on air, **Start**, **End**, **Duration** and **Incident** in white on red, then the last 10 played; the **Broadcast public name** column says what the listeners read ([#858](https://github.com/dascritch/machincast/issues/858)); double-click towards the cards, right-click for the pre-listen and the location; a click on the title folds the box.

A radio without a sequence, or with fewer than two events or two banks, has nothing to tell apart there: the columns, the lines of the current and next sounds, and the entries of the **Broadcast** and right-click menus that relate to them are hidden, in this table as in those of the Airplay tab, the Incidents and the Simulation.
They come back as soon as there is a sequence, two events or two banks ([#898](https://github.com/dascritch/machincast/issues/898)).

For the stream of an audio input, on air or next, **Input** shows the VU meter of the input, instead of the buffer; an input not found says so ([#625](https://github.com/dascritch/machincast/issues/625)).

To go further: [On air](../prise-en-main.md#on-air), [Controlling the broadcast](../antenne.md#controlling-the-broadcast) and [Interrupting the air](../antenne.md#interrupting-the-air).
