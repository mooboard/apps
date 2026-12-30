# Flight Glance

The planes over your board. Each one shows its airline's logo, name, and flight number, the route in large letters, and what kind of plane it is.

Up to three planes take turns, rare ones first, then the closest. An A380, a 747, and other planes you seldom see get a short hello before their card. When the sky is quiet, the board shows the time and date.

A plane whose route isn't known shows its call sign instead. Routes are matched by call sign and can be wrong now and then.

Turn on Lock on its page to keep it on your board, or let it take turns with your other apps.

## Settings

- How far, in miles is 5, 15, or 30 around your board.
- Altitude and speed adds both, taking turns with the plane's type.
- Planes over the clock shows a plane for a few seconds when it's right overhead, then the clock is back. Each plane shows once, never at night, and never over music, a message, or a game.
- At most every, in minutes is the least time between two of those.

Your place is your board's, the one you picked at setup. Set it there if Flight Glance asks where you are.

## Data

Positions come from [adsb.lol](https://www.adsb.lol/) under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), and routes from its copy of the [VRS standing data](https://github.com/vradarserver/standing-data). The board asks mooboard's server every 15 seconds while Flight Glance is on screen, and sends its place to two decimals and the distance you picked. Airline names and logos belong to the airlines. With Planes over the clock on, the board also asks about once a minute while its clock is up, with only its place to two decimals. Needs mooboard 0.5.1 or later.
