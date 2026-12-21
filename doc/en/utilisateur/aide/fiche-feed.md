# Help on the card of a feed

![The card of a feed, its elements numbered as below](../../captures/aide/fiche-feed.png)

A feed is a reusable stream address, that several streams can follow.
The numbers refer to the picture; **Help → Contextual help**, or <kbd>F1</kbd>, gives each of these helps as a tooltip, on the element itself.

1. **Name** (`name`) : required.
2. **Address** (`url`) : required; a new address applies at once to all the streams that follow the feed.
3. **Buffer** (`buffer`) : from 2 to 10 seconds; short, the stream starts quickly, long, it holds an irregular network better.
4. **Authentication** (`authentication_group`) : none, an account and its password, or an HTTP header with a token; the secret is encrypted in the database, the empty field keeps it, and the eye reveals it, with the password of the session if the service is installed ([#804](https://github.com/dascritch/machincast/issues/804)).
5. **Fallback addresses** (`fallback_group`) : other addresses of the stream, tried in order when that of the feed gives no sound; « + » and « − » add and remove them, the arrows change the order ([#805](https://github.com/dascritch/machincast/issues/805)).
6. **Pre-listen…** (`preview`) : listens to the stream as set here, even unsaved, on the pre-listen output, never on air; the pre-listen shows how its buffer fills up, and says why a connection fails ([#803](https://github.com/dascritch/machincast/issues/803)).
7. **Streams that follow it** (`streams`) : a double-click opens their card.
8. **❌ Delete…** (`delete`) : a feed that a stream follows is not deleted; the card names these streams.
9. **Cancel** (`cancel`) : goes back to what is in the database; <kbd>Ctrl</kbd>+<kbd>Esc</kbd> cancels and closes the tab.
10. **Save** (`save`) : saves the card to the database, <kbd>Ctrl</kbd>+<kbd>S</kbd>; <kbd>Ctrl</kbd>+<kbd>Enter</kbd> saves and closes the tab. A green outline marks it while the card has changes to save.

The feed of an **audio input** of the broadcast service settings ([#623](https://github.com/dascritch/machincast/issues/623)) shows the input instead of the address, without buffer: its name changes in **File → Broadcast service settings…**, **Audio** page. An input removed from these settings keeps its feed, and the card says so at the top.

To go further: [Feeds](../sonores.md#feeds) and [Streams](../antenne.md#streams).
