# Following the air from another computer

[On-air guide](README.md) › Following the air from another computer

- [Before starting](#before-starting)
- [Connecting](#connecting)
- [The home page](#the-home-page)
- [The calendar](#the-calendar)
- [The documentation](#the-documentation)

The **intranet** shows the air and the calendar in a browser, on a computer, a tablet or a phone of the radio's network. It changes neither the schedule nor the sounds: only the [cartwall](../../../plugins/cartwall/doc/cartouchier.en.md), a plugin, adds buttons to it that act on the air.

## Before starting

The intranet is **off by default**. The administrator of the machine:

1. enables the **API** and **Web space** plugins, in **File → Broadcast service settings…**, **Plugins** page;
2. switches it on, **Intranet** page, which also gives the address to open on the other computers ([Intranet server](../administration/commandes.md#intranet-server-machin-webserver));
3. creates one account per person, in the [API tab](aide/api.md).

Outside the radio, go through its VPN first: the intranet must never be opened to the Internet.

## Connecting

1. Open the address given by the administrator. At the first visit, the browser may warn that the connection is not recognised: check with the administrator that it is indeed the radio's computer, then accept it.
2. Type your user name and your password. A forgotten password cannot be recovered: the administrator gives a new one.
3. **At the first connection of a browser**, someone validates it at the studio, in the [orange banner](prise-en-main.md#remote-connections) of the interface, and gives if need be a 6-digit code, to type within the delay set, 30 minutes by default.
4. If the radio asks for a **second factor**, type the code of your authentication app, or wait for the validation of the studio.

A session lasts 12 hours by default; **Disconnect**, at the top of each page, closes it earlier. After five wrong passwords or five wrong codes, you must wait a quarter of an hour.

## The home page

Under a banner with the name of the radio, which says whether the broadcast is running, the home page shows the air live, like the [On air tab](prise-en-main.md#on-air):

- the time and the **public text** of the current sound;
- the **current event** and the **next** one, with their start, their end and the time left;
- the **current sound** and the **next** one, with their duration and their countdown;
- the **last sounds on air**.

The page updates by itself. With the [Cartwall](../../../plugins/cartwall/doc/cartouchier.en.md) plugin, the buttons of the account are below.

## The calendar

The **Calendar** page shows a week of the schedule, like the [calendar](grille.md#calendar) of the interface: each block bears the internal name of the show, in its colour; a show covered by a special is faded and struck through.

- **Previous week**, **This week** and **Next week** change the week.
- **Show the hours and the priorities** adds them in each block.
- On a narrow screen, such as a phone, a single day is shown: **Previous day** and **Next day** go to the neighbouring one, **Whole week** puts the days one under the other. On a large screen, a click on the name of a day shows it alone.

## The documentation

The **Documentation** page leads to this guide, in the version installed at the studio, and to the technical documents of the intranet and its API.
