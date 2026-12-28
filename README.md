# Pike 3D starter

Design custom 3D-printed parts by chatting with an AI assistant. This folder gives the assistant the design guide, the tool setup and the checks to run.

## Start

- **Assistant that can open a GitHub repository:** give it this repository and describe what you want to make. To save your projects on GitHub, fork it first and use your fork.
- **Assistant on your computer:** download this repository (Code, then Download ZIP), unzip it, open the folder in your assistant and describe what you want.
- **Regular chat:** paste in [print-guide.txt](print-guide.txt) and describe what you want.

The first request starts with a setup check. Your assistant asks before it downloads or installs anything. [START-HERE.txt](START-HERE.txt) covers manual setup and problems.

## Good first message

> Build a wall bracket for a 72 x 38 mm power supply. Leave both ends open for cables. Ask me about mounting and clearance, then make the CAD, a short fit sample and a 3MF. My printer is a Bambu P2S with a 0.4 mm nozzle.

## What's inside

| File | Purpose |
|---|---|
| `print-guide.txt` | The full design guide |
| `AGENTS.md`, `CLAUDE.md` | The same instructions, for different assistants |
| `wizard.py`, `check_tools.py`, `probe.py`, `plate.scad` | Setup, tool checks and a test part |
| `filaments.js` | Bambu Lab filament colours, from [FilamentColors.xyz](https://filamentcolors.xyz/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), and [Bambu Studio](https://github.com/bambulab/BambuStudio) |
| `lamp-tools/` | Optional lampshade tools for Linux |

Ready-made generators for bins, lightboxes, puzzles and more are at https://3dprinttools.apai.workers.dev. No account needed.

Files only: nothing here starts a printer. Always look through the sliced preview before printing.
