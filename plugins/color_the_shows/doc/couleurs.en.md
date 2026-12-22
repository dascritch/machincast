# The colours of the shows

The « Show colours » plugin colours each show according to its genre, talk, jazz, metal, reggae…, in the calendar of the interface, in that of the intranet, and in the airplay tables, with a thick line on the left of the cell of the event.
An event without a genre takes the colour of its priority: red for the specials, green for the shows, grey for the background programmings.
The name of a block turns from black to white when its colour is dark, to stay readable.

## Giving a genre to a show

1. Open the card of the event.
2. Choose its **Genre**, under **Fallback of a dropped stream**: « no genre », or one of the genres, each with a square of its colour.
3. Save: the calendar takes the colour at once.

An event has one genre at most.
In the **Events** tab, the last column, **Genre**, gives it for each show, empty without a genre: a click on its title sorts the shows by genre, and the filter finds them by their genre.

## Setting the genres and the colours

**Plugins** menu, **Show colours**:

- the **Genres** table: each name, to write in its cell, and its colour, to choose in the colour picker, which a click on its cell, or Enter or Space, opens;
- **➕ Add a genre** creates the « new genre » row, to rename; **➖ Remove the genre** takes away the chosen row;
- **Colours of the events without genre**: **Special**, **Show** and **Background programming**, like the boxes of the calendar;
- **Save** writes it all.

An empty name or one already taken, even with other capitals, is refused: the message says so, and nothing is written.
A removed genre leaves the events that had it: they take the colour of their priority again.

Machin webserver reads the colours again at most every 30 seconds.
So does Machin player, for the grid that the « Push » plugin publishes, as a calendar or as an HTML table: each row of the table takes the colour of its show.
