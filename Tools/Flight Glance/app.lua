-- Flight Glance: the planes over your board. The server hands three at most, each with its route and airline's mark
-- made by handoff/v050/flight-glance/source/app/make.py, which adds the two letter tables
local SMALL = {[32]={3},[33]={1,0,0,1,1,0,1,2,0,1,3,0,1,4,0,1,6,0,1},[39]={2,0,0,2,1,1,1,2,0,1},[43]={5,1,2,1,2,2,1,3,0,5,4,2,1,5,2,1},[44]={2,4,0,2,5,1,1,6,0,1},[45]={5,3,0,5},[46]={2,5,0,2,6,0,2},[47]={5,1,4,1,2,3,1,3,2,1,4,1,1,5,0,1},[48]={5,0,1,3,1,0,1,1,4,1,2,0,1,2,4,1,3,0,1,3,4,1,4,0,1,4,4,1,5,0,1,5,4,1,6,1,3},[49]={3,0,1,1,1,0,2,2,1,1,3,1,1,4,1,1,5,1,1,6,0,3},[50]={5,0,1,3,1,0,1,1,4,1,2,4,1,3,3,1,4,2,1,5,1,1,6,0,5},[51]={5,0,0,5,1,3,1,2,2,1,3,3,1,4,4,1,5,0,1,5,4,1,6,1,3},[52]={5,0,3,1,1,2,2,2,1,1,2,3,1,3,0,1,3,3,1,4,0,5,5,3,1,6,3,1},[53]={5,0,0,5,1,0,1,2,0,4,3,4,1,4,4,1,5,0,1,5,4,1,6,1,3},[54]={5,0,2,2,1,1,1,2,0,1,3,0,4,4,0,1,4,4,1,5,0,1,5,4,1,6,1,3},[55]={5,0,0,5,1,4,1,2,3,1,3,2,1,4,1,1,5,1,1,6,1,1},[56]={5,0,1,3,1,0,1,1,4,1,2,0,1,2,4,1,3,1,3,4,0,1,4,4,1,5,0,1,5,4,1,6,1,3},[57]={5,0,1,3,1,0,1,1,4,1,2,0,1,2,4,1,3,1,4,4,4,1,5,3,1,6,1,2},[58]={2,1,0,2,2,0,2,4,0,2,5,0,2},[63]={5,0,1,3,1,0,1,1,4,1,2,4,1,3,3,1,4,2,1,6,2,1},[65]={5,0,1,3,1,0,1,1,4,1,2,0,1,2,4,1,3,0,1,3,4,1,4,0,5,5,0,1,5,4,1,6,0,1,6,4,1},[66]={5,0,0,4,1,0,1,1,4,1,2,0,1,2,4,1,3,0,4,4,0,1,4,4,1,5,0,1,5,4,1,6,0,4},[67]={5,0,1,3,1,0,1,1,4,1,2,0,1,3,0,1,4,0,1,5,0,1,5,4,1,6,1,3},[68]={5,0,0,3,1,0,1,1,3,1,2,0,1,2,4,1,3,0,1,3,4,1,4,0,1,4,4,1,5,0,1,5,3,1,6,0,3},[69]={5,0,0,5,1,0,1,2,0,1,3,0,4,4,0,1,5,0,1,6,0,5},[70]={5,0,0,5,1,0,1,2,0,1,3,0,4,4,0,1,5,0,1,6,0,1},[71]={5,0,1,3,1,0,1,1,4,1,2,0,1,3,0,1,3,2,3,4,0,1,4,4,1,5,0,1,5,4,1,6,1,4},[72]={5,0,0,1,0,4,1,1,0,1,1,4,1,2,0,1,2,4,1,3,0,5,4,0,1,4,4,1,5,0,1,5,4,1,6,0,1,6,4,1},[73]={3,0,0,3,1,1,1,2,1,1,3,1,1,4,1,1,5,1,1,6,0,3},[74]={5,0,2,3,1,3,1,2,3,1,3,3,1,4,3,1,5,0,1,5,3,1,6,1,2},[75]={5,0,0,1,0,4,1,1,0,1,1,3,1,2,0,1,2,2,1,3,0,2,4,0,1,4,2,1,5,0,1,5,3,1,6,0,1,6,4,1},[76]={5,0,0,1,1,0,1,2,0,1,3,0,1,4,0,1,5,0,1,6,0,5},[77]={5,0,0,1,0,4,1,1,0,2,1,3,2,2,0,1,2,2,1,2,4,1,3,0,1,3,2,1,3,4,1,4,0,1,4,4,1,5,0,1,5,4,1,6,0,1,6,4,1},[78]={5,0,0,1,0,4,1,1,0,1,1,4,1,2,0,2,2,4,1,3,0,1,3,2,1,3,4,1,4,0,1,4,3,2,5,0,1,5,4,1,6,0,1,6,4,1},[79]={5,0,1,3,1,0,1,1,4,1,2,0,1,2,4,1,3,0,1,3,4,1,4,0,1,4,4,1,5,0,1,5,4,1,6,1,3},[80]={5,0,0,4,1,0,1,1,4,1,2,0,1,2,4,1,3,0,4,4,0,1,5,0,1,6,0,1},[81]={5,0,1,3,1,0,1,1,4,1,2,0,1,2,4,1,3,0,1,3,4,1,4,0,1,4,2,1,4,4,1,5,0,1,5,3,1,6,1,2,6,4,1},[82]={5,0,0,4,1,0,1,1,4,1,2,0,1,2,4,1,3,0,4,4,0,1,4,2,1,5,0,1,5,3,1,6,0,1,6,4,1},[83]={5,0,1,4,1,0,1,2,0,1,3,1,3,4,4,1,5,4,1,6,0,4},[84]={5,0,0,5,1,2,1,2,2,1,3,2,1,4,2,1,5,2,1,6,2,1},[85]={5,0,0,1,0,4,1,1,0,1,1,4,1,2,0,1,2,4,1,3,0,1,3,4,1,4,0,1,4,4,1,5,0,1,5,4,1,6,1,3},[86]={5,0,0,1,0,4,1,1,0,1,1,4,1,2,0,1,2,4,1,3,0,1,3,4,1,4,0,1,4,4,1,5,1,1,5,3,1,6,2,1},[87]={5,0,0,1,0,4,1,1,0,1,1,4,1,2,0,1,2,4,1,3,0,1,3,2,1,3,4,1,4,0,1,4,2,1,4,4,1,5,0,1,5,2,1,5,4,1,6,1,1,6,3,1},[88]={5,0,0,1,0,4,1,1,0,1,1,4,1,2,1,1,2,3,1,3,2,1,4,1,1,4,3,1,5,0,1,5,4,1,6,0,1,6,4,1},[89]={5,0,0,1,0,4,1,1,0,1,1,4,1,2,0,1,2,4,1,3,1,1,3,3,1,4,2,1,5,2,1,6,2,1},[90]={5,0,0,5,1,4,1,2,3,1,3,2,1,4,1,1,5,0,1,6,0,5},[124]={1,3,0,1}}
local BIG = {[32]={5},[33]={2,0,0,2,1,0,2,2,0,2,3,0,2,4,0,2,5,0,2,6,0,2,7,0,2,8,0,2,9,0,2,12,0,2,13,0,2},[39]={4,0,0,3,1,0,4,2,2,2,3,2,2,4,0,3,5,0,2},[43]={10,2,4,2,3,4,2,4,4,2,5,3,4,6,0,10,7,0,10,8,3,4,9,4,2,10,4,2,11,4,2},[44]={4,8,0,3,9,0,4,10,2,2,11,2,2,12,0,3,13,0,2},[45]={10,6,0,10,7,0,10},[46]={4,10,1,2,11,0,4,12,0,4,13,1,2},[47]={10,2,8,2,3,7,3,4,6,3,5,5,3,6,4,3,7,3,3,8,2,3,9,1,3,10,0,3,11,0,2},[48]={10,0,2,6,1,1,8,2,0,3,2,7,3,3,0,2,3,8,2,4,0,2,4,8,2,5,0,2,5,8,2,6,0,2,6,8,2,7,0,2,7,8,2,8,0,2,8,8,2,9,0,2,9,8,2,10,0,2,10,8,2,11,0,3,11,7,3,12,1,8,13,2,6},[49]={6,0,2,2,1,1,3,2,0,4,3,0,4,4,1,3,5,2,2,6,2,2,7,2,2,8,2,2,9,2,2,10,2,2,11,1,4,12,0,6,13,0,6},[50]={10,0,2,6,1,1,8,2,0,3,2,7,3,3,0,2,3,8,2,4,8,2,5,7,3,6,6,3,7,5,3,8,4,3,9,3,3,10,2,2,11,1,3,12,0,10,13,0,10},[51]={10,0,0,10,1,0,10,2,6,3,3,6,2,4,4,2,5,4,2,6,5,3,7,6,3,8,7,3,9,8,2,10,0,2,10,8,2,11,0,3,11,7,3,12,1,8,13,2,6},[52]={10,0,6,2,1,5,3,2,4,4,3,3,5,4,2,2,4,6,2,5,1,3,5,6,2,6,0,2,6,6,2,7,0,2,7,5,4,8,0,10,9,1,9,10,5,4,11,6,2,12,6,2,13,6,2},[53]={10,0,1,9,1,0,10,2,0,2,3,0,2,4,0,8,5,1,8,6,7,3,7,8,2,8,8,2,9,8,2,10,0,2,10,8,2,11,0,3,11,7,3,12,1,8,13,2,6},[54]={10,0,4,4,1,3,5,2,2,3,3,1,3,4,0,2,5,0,2,6,0,8,7,0,9,8,0,3,8,7,3,9,0,2,9,8,2,10,0,2,10,8,2,11,0,3,11,7,3,12,1,8,13,2,6},[55]={10,0,0,9,1,0,10,2,8,2,3,8,2,4,6,3,5,5,3,6,4,3,7,3,3,8,2,3,9,2,2,10,2,2,11,2,2,12,2,2,13,2,2},[56]={10,0,2,6,1,1,8,2,0,3,2,7,3,3,0,2,3,8,2,4,0,2,4,8,2,5,0,3,5,7,3,6,2,6,7,2,6,8,0,3,8,7,3,9,0,2,9,8,2,10,0,2,10,8,2,11,0,3,11,7,3,12,1,8,13,2,6},[57]={10,0,2,6,1,1,8,2,0,3,2,7,3,3,0,2,3,8,2,4,0,2,4,8,2,5,0,3,5,7,3,6,1,9,7,2,8,8,8,2,9,8,2,10,6,3,11,5,3,12,2,5,13,2,4},[58]={4,2,1,2,3,0,4,4,0,4,5,1,2,8,1,2,9,0,4,10,0,4,11,1,2},[63]={10,0,2,6,1,1,8,2,0,3,2,7,3,3,0,2,3,8,2,4,8,2,5,7,3,6,6,3,7,5,3,8,4,3,9,4,2,12,4,2,13,4,2},[65]={10,0,2,6,1,1,8,2,0,3,2,7,3,3,0,2,3,8,2,4,0,2,4,8,2,5,0,2,5,8,2,6,0,2,6,8,2,7,0,3,7,7,3,8,0,10,9,0,10,10,0,3,10,7,3,11,0,2,11,8,2,12,0,2,12,8,2,13,0,2,13,8,2},[66]={10,0,1,7,1,0,9,2,0,3,2,7,3,3,0,2,3,8,2,4,0,2,4,8,2,5,0,3,5,7,3,6,0,8,7,0,8,8,0,3,8,7,3,9,0,2,9,8,2,10,0,2,10,8,2,11,0,3,11,7,3,12,0,9,13,1,7},[67]={10,0,2,6,1,1,8,2,0,3,2,7,3,3,0,2,3,8,2,4,0,2,5,0,2,6,0,2,7,0,2,8,0,2,9,0,2,10,0,2,10,8,2,11,0,3,11,7,3,12,1,8,13,2,6},[68]={10,0,1,5,1,0,7,2,0,3,2,5,3,3,0,2,3,6,3,4,0,2,4,7,3,5,0,2,5,8,2,6,0,2,6,8,2,7,0,2,7,8,2,8,0,2,8,8,2,9,0,2,9,7,3,10,0,2,10,6,3,11,0,3,11,5,3,12,0,7,13,1,5},[69]={10,0,1,9,1,0,10,2,0,3,3,0,2,4,0,2,5,0,3,6,0,8,7,0,8,8,0,3,9,0,2,10,0,2,11,0,3,12,0,10,13,1,9},[70]={10,0,1,9,1,0,10,2,0,3,3,0,2,4,0,2,5,0,3,6,0,8,7,0,8,8,0,3,9,0,2,10,0,2,11,0,2,12,0,2,13,0,2},[71]={10,0,2,6,1,1,8,2,0,3,2,7,3,3,0,2,3,8,2,4,0,2,5,0,2,6,0,2,6,4,5,7,0,2,7,4,6,8,0,2,8,7,3,9,0,2,9,8,2,10,0,2,10,8,2,11,0,3,11,7,3,12,1,9,13,2,7},[72]={10,0,0,2,0,8,2,1,0,2,1,8,2,2,0,2,2,8,2,3,0,2,3,8,2,4,0,2,4,8,2,5,0,3,5,7,3,6,0,10,7,0,10,8,0,3,8,7,3,9,0,2,9,8,2,10,0,2,10,8,2,11,0,2,11,8,2,12,0,2,12,8,2,13,0,2,13,8,2},[73]={6,0,0,6,1,0,6,2,1,4,3,2,2,4,2,2,5,2,2,6,2,2,7,2,2,8,2,2,9,2,2,10,2,2,11,1,4,12,0,6,13,0,6},[74]={10,0,4,6,1,4,6,2,5,4,3,6,2,4,6,2,5,6,2,6,6,2,7,6,2,8,6,2,9,6,2,10,0,2,10,6,2,11,0,3,11,5,3,12,1,6,13,2,4},[75]={10,0,0,2,0,8,2,1,0,2,1,7,3,2,0,2,2,6,3,3,0,2,3,5,3,4,0,2,4,4,3,5,0,2,5,4,2,6,0,4,7,0,4,8,0,2,8,4,2,9,0,2,9,4,3,10,0,2,10,5,3,11,0,2,11,6,3,12,0,2,12,7,3,13,0,2,13,8,2},[76]={10,0,0,2,1,0,2,2,0,2,3,0,2,4,0,2,5,0,2,6,0,2,7,0,2,8,0,2,9,0,2,10,0,2,11,0,3,12,0,10,13,1,9},[77]={10,0,0,2,0,8,2,1,0,3,1,7,3,2,0,4,2,6,4,3,0,4,3,6,4,4,0,2,4,4,2,4,8,2,5,0,2,5,4,2,5,8,2,6,0,2,6,4,2,6,8,2,7,0,2,7,4,2,7,8,2,8,0,2,8,8,2,9,0,2,9,8,2,10,0,2,10,8,2,11,0,2,11,8,2,12,0,2,12,8,2,13,0,2,13,8,2},[78]={10,0,0,2,0,8,2,1,0,2,1,8,2,2,0,2,2,8,2,3,0,3,3,8,2,4,0,4,4,8,2,5,0,5,5,8,2,6,0,2,6,4,2,6,8,2,7,0,2,7,4,2,7,8,2,8,0,2,8,5,5,9,0,2,9,6,4,10,0,2,10,7,3,11,0,2,11,8,2,12,0,2,12,8,2,13,0,2,13,8,2},[79]={10,0,2,6,1,1,8,2,0,3,2,7,3,3,0,2,3,8,2,4,0,2,4,8,2,5,0,2,5,8,2,6,0,2,6,8,2,7,0,2,7,8,2,8,0,2,8,8,2,9,0,2,9,8,2,10,0,2,10,8,2,11,0,3,11,7,3,12,1,8,13,2,6},[80]={10,0,1,7,1,0,9,2,0,3,2,7,3,3,0,2,3,8,2,4,0,2,4,8,2,5,0,3,5,7,3,6,0,9,7,0,8,8,0,3,9,0,2,10,0,2,11,0,2,12,0,2,13,0,2},[81]={10,0,2,6,1,1,8,2,0,3,2,7,3,3,0,2,3,8,2,4,0,2,4,8,2,5,0,2,5,8,2,6,0,2,6,8,2,7,0,2,7,8,2,8,0,2,8,4,2,8,8,2,9,0,2,9,4,2,9,8,2,10,0,2,10,6,2,11,0,3,11,6,2,12,1,5,12,8,2,13,2,4,13,8,2},[82]={10,0,1,7,1,0,9,2,0,3,2,7,3,3,0,2,3,8,2,4,0,2,4,8,2,5,0,3,5,7,3,6,0,9,7,0,8,8,0,2,8,4,2,9,0,2,9,4,2,10,0,2,10,5,3,11,0,2,11,6,3,12,0,2,12,7,3,13,0,2,13,8,2},[83]={10,0,2,8,1,1,9,2,0,3,3,0,2,4,0,2,5,0,3,6,1,7,7,2,7,8,7,3,9,8,2,10,8,2,11,7,3,12,0,9,13,0,8},[84]={10,0,0,10,1,0,10,2,3,4,3,4,2,4,4,2,5,4,2,6,4,2,7,4,2,8,4,2,9,4,2,10,4,2,11,4,2,12,4,2,13,4,2},[85]={10,0,0,2,0,8,2,1,0,2,1,8,2,2,0,2,2,8,2,3,0,2,3,8,2,4,0,2,4,8,2,5,0,2,5,8,2,6,0,2,6,8,2,7,0,2,7,8,2,8,0,2,8,8,2,9,0,2,9,8,2,10,0,2,10,8,2,11,0,3,11,7,3,12,1,8,13,2,6},[86]={10,0,0,2,0,8,2,1,0,2,1,8,2,2,0,2,2,8,2,3,0,2,3,8,2,4,0,2,4,8,2,5,0,2,5,8,2,6,0,2,6,8,2,7,0,2,7,8,2,8,0,2,8,8,2,9,0,3,9,7,3,10,1,3,10,6,3,11,2,2,11,6,2,12,3,4,13,4,2},[87]={10,0,0,2,0,8,2,1,0,2,1,8,2,2,0,2,2,8,2,3,0,2,3,8,2,4,0,2,4,8,2,5,0,2,5,8,2,6,0,2,6,4,2,6,8,2,7,0,2,7,4,2,7,8,2,8,0,2,8,4,2,8,8,2,9,0,2,9,4,2,9,8,2,10,0,2,10,4,2,10,8,2,11,0,2,11,4,2,11,8,2,12,1,3,12,6,3,13,2,2,13,6,2},[88]={10,0,0,2,0,8,2,1,0,2,1,8,2,2,0,2,2,8,2,3,0,3,3,7,3,4,1,3,4,6,3,5,2,2,5,6,2,6,4,2,7,4,2,8,2,2,8,6,2,9,1,3,9,6,3,10,0,3,10,7,3,11,0,2,11,8,2,12,0,2,12,8,2,13,0,2,13,8,2},[89]={10,0,0,2,0,8,2,1,0,2,1,8,2,2,0,2,2,8,2,3,0,2,3,8,2,4,0,2,4,8,2,5,0,3,5,7,3,6,1,3,6,6,3,7,2,2,7,6,2,8,3,4,9,4,2,10,4,2,11,4,2,12,4,2,13,4,2},[90]={10,0,0,9,1,0,10,2,8,2,3,8,2,4,6,3,5,5,3,6,4,3,7,3,3,8,2,3,9,1,3,10,0,2,11,0,2,12,0,10,13,1,9},[124]={2,6,0,2,7,0,2}}
local PLANE = {0,4,2,1,0,1,1,5,2,2,0,2,2,5,4,3,0,12,4,0,12,5,0,2,5,5,4,6,0,1,6,5,2,7,4,2}
local WHITE, DIM, GREY, GOLD, SKY, AMBER = 0xffffff, 0x96a2ac, 0x8c9aa6, 0xffc440, 0x6eaaff, 0xff9628
local PAGE, FADE, IN = 4000, 350, 1100

-- while the board's clock is red, everything is
local red = false
local function rect(x, y, w, h, c)
  if red then c = ((c >> 16 & 255) * 3 + (c >> 8 & 255) * 5 + (c & 255) * 2) // 10 << 16 end
  screen.rect(x, y, w, h, c)
end
local function shade(c, k)
  if k >= 1 then return c end
  if k <= 0 then return 0 end
  return ((c >> 16 & 255) * k // 1 << 16) | ((c >> 8 & 255) * k // 1 << 8) | ((c & 255) * k // 1)
end
local function smooth(t) t = math.max(0, math.min(1, t)) return t * t * (3 - 2 * t) end

-- letters: {width, y, x, length, ...}
local function width(s, font, gap)
  local w = 0
  for i = 1, #s do local g = font[string.byte(s, i)] or font[32] w = w + g[1] + gap end
  return w - gap
end
local function write(s, x, y, font, gap, c)
  if c == 0 then return end
  for i = 1, #s do
    local g = font[string.byte(s, i)] or font[32]
    for k = 2, #g, 3 do rect(x + g[k + 1], y + g[k], g[k + 2], 1, c) end
    x = x + g[1] + gap
  end
end
local function small(s, x, y, c) write(s, x, y, SMALL, 1, c) end
local function big(s, x, y, c) write(s, x, y, BIG, 2, c) end
local function mid(s, cx, y, c) small(s, cx - (width(s, SMALL, 1) + 1) // 2, y, c) end
local function midBig(s, cx, y, c) big(s, cx - (width(s, BIG, 2) + 1) // 2, y, c) end
local function plane(x, y, c, k)
  if k <= 0 then return end
  for i = 1, #PLANE, 3 do rect(x + PLANE[i + 1], y + PLANE[i], PLANE[i + 2], 1, shade(c, k)) end
end

-- only what these letters can draw
local function plain(s, most)
  s = string.upper(tostring(s or ""))
  local out = {}
  for i = 1, math.min(#s, most) do local b = string.byte(s, i) if SMALL[b] then out[#out + 1] = string.char(b) end end
  return table.concat(out)
end
local function rgb(s)
  if type(s) ~= "string" then return GREY end
  return tonumber(string.sub(s, #s - 5), 16) or GREY
end

-- a mark as runs of one color, worked out once
local function runs(mark)
  if type(mark) ~= "table" or type(mark.p) ~= "table" or type(mark.r) ~= "table" then return nil end
  local colors, out = {}, {}
  for i = 1, math.min(#mark.p, 35) do colors[(i <= 10 and 47 or 86) + i] = rgb(mark.p[i]) end
  for y = 1, math.min(#mark.r, 28) do
    local row = mark.r[y]
    local from, last = 1, nil
    for x = 1, math.min(#row, 30) + 1 do
      local b = x <= #row and x <= 30 and string.byte(row, x) or nil
      if b ~= last then
        if last and colors[last] then out[#out + 1] = y + 1 out[#out + 1] = from - 1 out[#out + 1] = x - from out[#out + 1] = colors[last] end
        from, last = x, b
      end
    end
  end
  return out
end

-- whole words only: all of it, else without its first word if that says least, else fewer words
local function cut(s, from, step)
  for i = from, step > 0 and #s or 2, step do
    local b = string.byte(s, i)
    if b == 32 or b == 45 and step < 0 then return i end
  end
end
local function fit(s, room, font, gap, first)
  font, gap = font or SMALL, gap or 1
  if width(s, font, gap) <= room then return s end
  local at = first and cut(s, 1, 1)
  if at then s = string.sub(s, at + 1) end
  while width(s, font, gap) > room do
    at = cut(s, #s, -1)
    s = string.sub(s, 1, (at or #s) - 1)
  end
  return s
end

local function pagesOf(p, c)
  local out = {}
  if c.kind ~= "" then out[#out + 1] = fit(c.kind, c.room, SMALL, 1, true) end
  if type(p.feet) == "number" and (settings.detail or p.kind ~= "airliner" or #out == 0) then
    local feet = tostring(math.floor(p.feet))
    if #feet > 3 then feet = string.sub(feet, 1, #feet - 3) .. "," .. string.sub(feet, #feet - 2) end
    feet = feet .. " FT"
    local mph = settings.detail and type(p.mph) == "number" and p.mph > 0 and math.floor(p.mph) .. " MPH"
    if mph and width(feet .. "  " .. mph, SMALL, 1) <= c.room then feet, mph = feet .. "  " .. mph, nil end
    out[#out + 1] = feet
    if mph then out[#out + 1] = mph end
  end
  if #out == 0 then out[1] = "OVERHEAD NOW" end
  return out
end

-- one plane, read once
local KINDS = {helicopter = "HELICOPTER", private = "PRIVATE PLANE"}
local function card(p, night)
  local c = {id = tostring(p.id), rare = p.rare == true, color = rgb(p.color), mark = runs(p.mark), kind = plain(p.type, 24)}
  c.room = c.mark and 92 or 120
  c.name = plain(p.airline or KINDS[p.kind] or "FLIGHT", 16)
  c.number = p.airline and p.number and plain(p.number, 5) or nil
  if p.from and p.to then c.from, c.to = plain(p.from, 4), plain(p.to, 4) end
  if c.from and (c.from == "" or c.to == "" or width(c.from, BIG, 2) + width(c.to, BIG, 2) + 21 > c.room) then c.from = nil end
  if not c.from then c.call, c.number = plain(p.call, 7), nil end
  if c.rare then c.color = GOLD end
  c.hello = c.rare and not night and 2600 or 0
  c.pages = pagesOf(p, c)
  return c
end

local shown, began, leaving, seen, order, last, swapped = nil, 0, nil, nil, {}, 0, false

-- gone is how far along a plane is in leaving, 0 to 1
local function draw(c, t, count, at, gone)
  -- after another plane it comes up from dim, so the board never goes black
  local k = (c.next and .3 + .7 * smooth(t / 500) or smooth(t / 500)) * (1 - smooth(gone * 1.6 - .6))
  local cx, room = c.mark and 80 or 64, c.room
  if c.mark then
    local up = smooth(t / 700)
    for i = 1, #c.mark, 4 do
      if c.mark[i] >= 30 - 28 * up then rect(c.mark[i + 1], c.mark[i], c.mark[i + 2], 1, shade(c.mark[i + 3], k)) end
    end
  else
    local h = math.floor(16 * smooth(t / 600) * (1 - smooth(gone)))
    if h > 0 then rect(0, 16 - h, 2, h * 2, c.color) rect(126, 16 - h, 2, h * 2, c.color) end
  end
  -- the airline and its number
  local name = c.name
  local extra = c.number and width(c.number, SMALL, 1) + 5 or 0
  if width(name, SMALL, 1) + extra > room then extra = 0 name = fit(name, room) end
  local x = cx - (width(name, SMALL, 1) + extra + 1) // 2
  small(name, x, 0, shade(c.color, k))
  if extra > 0 then small(c.number, x + width(name, SMALL, 1) + 5, 0, shade(WHITE, k)) end
  -- the route, its plane flying in, or the flight itself
  if c.from then
    local a, b = width(c.from, BIG, 2), width(c.to, BIG, 2)
    local left = cx - (a + b + 21) // 2
    big(c.from, left, 9, shade(WHITE, k))
    big(c.to, left + a + 20, 9, shade(WHITE, k))
    local go = smooth((t - 250) / IN)
    -- it stays between the codes, coming from the first and leaving for the second
    plane(left + a + 4 - math.floor(4 * (1 - go)) + math.floor(4 * smooth(gone)), 12, c.color, go * k)
  else
    midBig(c.call ~= "" and c.call or "PLANE", cx, 9, shade(WHITE, k))
  end
  -- one line that changes, never two at once
  if t // PAGE ~= c.turn then
    c.turn = t // PAGE
    if c.fresh then c.pages, c.fresh = c.fresh, nil end
  end
  local n = #c.pages
  local page, into = c.turn % n + 1, t % PAGE
  -- one line alone comes in once and stays
  local p = math.min((n > 1 or c.turn == 0) and smooth(into / FADE) or 1, n > 1 and smooth((PAGE - into) / FADE) or 1)
  mid(c.pages[page], cx, 25, shade(DIM, p * k))
  -- how many are up
  if count > 1 then for i = 1, count do rect(127 - (count - i) * 3 - 1, 31, 2, 1, i == at and WHITE or 0x3e464e) end end
end

-- a rare plane says so first
local function hello(c, t)
  for i = 0, 8 do rect((i * 29 + 7) % 124 + 2, (i * 11 + 4) % 28 + 2, 1, 1, shade(GOLD, .35 + .35 * math.sin(t / 220 + i * 1.7))) end
  local k = smooth(t / 400) * smooth((c.hello - t) / 300)
  mid("RARE PLANE", 64, 0, shade(GOLD, k))
  midBig(fit(c.kind ~= "" and c.kind or c.name, 124, BIG, 2, true), 64, 9, shade(WHITE, k))
  mid(c.name, 64, 25, shade(GOLD, k))
end

local DAYS, MONTHS = {"SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"}, {"JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"}
local function cloud(x, y, w, c) rect(x + 2, y, w - 5, 1, c) rect(x, y + 1, w, 1, c) end
local function quiet(ctx, note, color)
  local t = ctx.monoMs
  if ctx.night then
    for i = 0, 6 do rect((i * 37 + 11) % 124 + 2, (i * 13 + 5) % 26 + 2, 1, 1, shade(0xb4a078, .25 + .2 * math.sin(t / 900 + i * 2))) end
  else
    for i = 0, 3 do cloud((i * 41 + t // 700) % 150 - 20, i % 2 == 0 and 7 or 23, 14 + i * 2, 0x16283c) end
  end
  mid(note, 64, 0, color or (ctx.night and 0x78603c or 0x4a78c8))
  if ctx.timeValid then
    local h = ctx.hour
    if not ctx.clock24 then h = h % 12 if h == 0 then h = 12 end end
    midBig(h .. ":" .. string.format("%02d", ctx.minute), 64, 9, ctx.night and 0xc89050 or WHITE)
    local day = DAYS[ctx.weekday + 1]
    if day and MONTHS[ctx.month] then mid(day .. " " .. MONTHS[ctx.month] .. " " .. ctx.day, 64, 25, ctx.night and 0x78603c or 0x4a78c8) end
  end
end

-- the plane right overhead, over the board's clock for a moment: its card once, with its model on the bottom line
-- the board asks the source "over", raises this app for the answer's seconds, and shows each plane once
-- ctx.card says it has a real one: without it, someone tapped Show in the app, and a made up plane shows
local SAMPLE = {id = "MOO128", kind = "airliner", call = "MOO128", airline = "MOO AIR", number = "128", color = "2dc4b2",
  from = "JFK", to = "LAX", type = "AIRBUS A320", feet = 34000}
local over, before
local function overhead(ctx)
  local t = ctx.elapsedMs
  if not over or t == 0 or t < before then
    local value = ctx.card and type(data.over) == "table" and data.over.value
    local plane = type(value) == "table" and type(value.planes) == "table" and value.planes[1]
    if ctx.card and type(plane) ~= "table" then over = nil if popup then popup.done() end return end
    local seconds = type(value) == "table" and type(value.card) == "table" and value.card.seconds
    over = card(ctx.card and plane or SAMPLE, false)
    over.pages, over.last = {over.pages[1]}, (type(seconds) == "number" and seconds or 7) * 1000
    if over.hello > 0 then over.hello = 2000 end
    state.now = over.name .. " overhead"
  end
  before = t
  if t < over.hello then hello(over, t) else draw(over, t - over.hello, 1, 1, math.max(0, math.min(1, (t - over.last + 800) / 800))) end
end

return {
  frame = function(ctx)
    screen.clear(0)
    red = ctx.red == true
    if ctx.popup then return overhead(ctx) end
    over = nil
    if ctx.lat == nil then
      mid("FLIGHT GLANCE", 64, 0, SKY) midBig("WHERE?", 64, 9, WHITE) mid("SET IT IN THE APP", 64, 25, DIM)
      state.now = "Set your board's place"
      return
    end
    local feed = data.near or {}
    local value = feed.value
    local list = type(value) == "table" and type(value.planes) == "table" and value.planes or nil
    if list then last = feed.status == "ok" and ctx.monoMs or last end
    -- old planes go after a minute without news
    if list and feed.status ~= "ok" and ctx.monoMs - last > 60000 then list = nil end
    if value ~= seen then
      seen, order = value, {}
      for i = 1, list and math.min(#list, 3) or 0 do
        local p = list[i]
        if type(p) == "table" then
          order[#order + 1] = p
          -- its numbers wait for the next page
          if shown and tostring(p.id) == shown.id then shown.fresh = pagesOf(p, shown) end
        end
      end
    elseif not list then order = {} end
    local at = 0
    for i = 1, #order do if shown and tostring(order[i].id) == shown.id then at = i end end
    -- a plane keeps its full round, then the next one that's still up
    if shown and ctx.monoMs - began >= shown.hello + math.max(2, #shown.pages) * PAGE then
      if at == 0 then
        leaving = leaving or ctx.monoMs
        if ctx.monoMs - leaving >= 800 then shown = nil end
      elseif #order > 1 then shown, swapped = nil, true
      else leaving = nil end
    end
    if not shown and #order > 0 then
      at = at % #order + 1
      shown, began, leaving = card(order[at], ctx.night), ctx.monoMs, nil
      shown.next, swapped = swapped and shown.hello == 0, false
    end
    if shown then
      local t = ctx.monoMs - began
      if t < shown.hello then
        hello(shown, t)
      else draw(shown, t - shown.hello, #order, at, leaving and math.min(1, (ctx.monoMs - leaving) / 800) or 0) end
      state.now = shown.name .. (shown.number and " " .. shown.number or "") .. (shown.from and ", " .. shown.from .. " to " .. shown.to or shown.call ~= "" and " " .. shown.call or "")
      return
    end
    if feed.status == "error" or ctx.online == false then quiet(ctx, ctx.online == false and "NO INTERNET" or "TRYING AGAIN", AMBER) state.now = "No plane news right now"
    elseif value == nil then quiet(ctx, "LOOKING UP") state.now = "Looking up"
    else quiet(ctx, "QUIET SKY") state.now = "Quiet sky" end
  end
}
