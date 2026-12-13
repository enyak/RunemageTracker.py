# RunemageTracker.py
## Python script for BatMUD's runemage chant research

This program generates chants from a set of predefined runes. Each chant can be copied to clipboard for pasting into the mudclient. After a chant you mark if the chant was successful or not (if you found a working spell). The program then advances to the next combination of runes...

This program is useful if you want to brute force your way through all combinations, but expect a lot of work when copy-pasting chants.

This program has been tested on Linux, and should in theory work on Windows and MacOS too. On Linux you need to install Python and Tk-inter. On Windows and MacOS Python should be enough.

This program stores results in a json file next to the program file itself.
In order for this program to be useful to you, you need to change the content of the BASES and RUNES on lines 20 and 21. Replace the existing runes with your runes and you're good to go.

Run 'python runemage_tracker.py' to start the program.
