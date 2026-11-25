# Claude Usage Tracker

Your Claude Code session and weekly limits as two bars.

The top bar is your 5-hour session with the time until it resets. The bottom bar is your week with the day it resets. They
turn amber at 70% and red at 90%. When Claude Code hasn't sent anything for 15 minutes, the bars dim and show how long
it's been idle.

## Setup

Claude Usage Tracker needs Claude Code on a Pro or Max plan, Python 3, and a mooboard account. Open the app's page in
your board's web app and follow its three steps.

1. Make a key.
2. Copy the command and run it in Terminal on your computer. Your key and your board's address are already in it.
3. Send any message in Claude Code.

The page says Connected once your board has your numbers. The command sets up a small script that Claude Code runs as
its status line, and any status line you had still shows. The script sends only the two percentages and their reset
times. It never reads or sends your Claude sign-in. At home it sends straight to your board, and away it sends through
mooboard. Both carry your key, so nobody else on your Wi-Fi can post numbers. Setup works on Mac and Linux.

Claude is a trademark of Anthropic. This app isn't made by or affiliated with Anthropic.
