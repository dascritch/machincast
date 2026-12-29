# LibreOffice and Excel spreadsheets

With the « LibreOffice and Excel spreadsheets » plugin, an export opens in the spreadsheet with a double-click, without setting the import of a CSV: neither separator, encoding nor date format.

## Exporting

The plugin adds two formats, **LibreOffice spreadsheet** (`.ods`) and **Excel spreadsheet** (`.xlsx`), to the list of formats of the save window:

| Where | What the workbook contains |
| --- | --- |
| **Export this table…**, at the right click in a table, or **Export lines…** of the « Table » menu | The table as it is displayed: the columns shown, in their order, and the rows that the filter keeps. |
| **Export…** of the Airplay tab | The plays of the period, with the public text and the location. |
| **Export…** of the Simulation tab | The simulated plays, as the table shows them. |
| **Export…** of the schedule, in the format **CSV, for a spreadsheet**, with the « Calendar » plugin | One session per row. |

The name of the file gets the extension of the format if it lacks it.
Like the other exports, it never replaces a sound file, nor a file that MachinCast did not create.

## What the workbook contains

- The titles are in bold, and stay displayed when scrolling down the sheet.
- The columns of the other plugins are there, such as the « Genre » of the show colours.
- With the « Show colours » plugin, each show keeps its colour: in the Airplay tab, the simulation and the schedule.
- In the export of the Airplay tab, the start, the end and the duration are real dates and real durations: the spreadsheet sorts them, and adds them up.
	In the others, they are texts, written as on screen.
- A text stays a text: a title such as « =1+1 » is never computed, and a number keeps its zeros.

## Enabling it

Tick « LibreOffice and Excel spreadsheets » in the « Plugins » tab of the « Broadcast service settings… », validate, then restart the interface.
It has no setting, and installs nothing else.

## Good to know

- A very large table takes a few seconds to write, during which the interface waits: about 5 seconds for 100,000 rows of ten columns.
- A spreadsheet reads no more than 1,048,576 rows: beyond, export as CSV, or shorten the period.
