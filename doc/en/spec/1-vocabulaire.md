# 1. Vocabulary

| Term | Meaning |
| --- | --- |
| **Sound** | An audio file or a stream. Basic unit of broadcasting. |
| **Bank** | An ordered set of sounds, fed by one or several indexed directories and/or by hand. When a bank is played, a single one of its sounds is drawn. |
| **Event** | A time slot, possibly recurring, with a priority and a playlist of banks, sounds and/or sequences. |
| **Sequence** | An ordered series of sounds and/or banks, reusable in one or several events, for example an advertising break ([#99](https://github.com/dascritch/machincast/issues/99)). It plays in full, in order, like a single sound. |
| **Background programming** | Lowest priority. The background programming runs when no event of higher priority is active. |
| **Airplay** | The history of what was actually broadcast. |
| **Playlist** | Only the list generated on the fly by the playing binary and exported as .pls, .csv or .html. **The playlist does not exist in the database.** In the screens and the menus, one speaks of « bank », never of « playlist ». |
| **Feed** | A stream URL recorded to be reused by several sounds. Called « marque-page de stream » until [#252](https://github.com/dascritch/machincast/issues/252) (`marques_pages_streams` table). |
| **Silence** | A passage of a file below the silence threshold, at its start or at its end: the full audit measures it, the broadcasting can remove it, and the fades are placed around it ([#146](https://github.com/dascritch/machincast/issues/146)). Called « blanc » until [#291](https://github.com/dascritch/machincast/issues/291) (`[blancs]` section, `detection_blancs` column). |
| **Dead air** | The absence of any sound on air: nothing to broadcast (`dead air` alert, `dead_air` state of the socket), a sound that no longer gives sound while it plays (`dead air in a sound` incident, `[dead_air]` section, [#122](https://github.com/dascritch/machincast/issues/122)), or the « Dead air » light lit by a sound too low for too long. Called « silence » until [#291](https://github.com/dascritch/machincast/issues/291). |
