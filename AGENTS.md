# 3D printing workspace

Read print-guide.txt before acting. Use it for general custom design, edits, checks and packaging. Keep inputs unchanged and write revisions to a new jobs folder. Deliver files only and never start a printer.

For any colour design, follow FILAMENT COLOURS FOR ANY DESIGN in print-guide.txt. Read filaments.js as a Bambu Lab reference table. Use the public FilamentColors.xyz API for other swatches.

For lampshades, follow LAMPSHADES AND LIT ARTWORK in print-guide.txt. For any multicolour 3MF, follow MORE THAN ONE COLOUR IN A 3MF. Add numbered marks to quick fit-check prototypes as described in HOW TO RUN A JOB.

On the first 3D print prompt, start the FIRST REQUEST workflow in print-guide.txt automatically. Read START-HERE.txt, inspect wizard.py and check_tools.py and run wizard.py --first-run with Python 3.12. Reuse existing tools. If the core toolkit is missing, get approval for the setup described in the guide and run check_tools.py --install. Verify a real test export before the first build. If you cannot complete setup, use GUIDED SETUP in print-guide.txt one step at a time. Wait for the result before proceeding. Never pipe automatic answers into the interactive wizard.

For every job, choose tools and read the applicable local skill files yourself. Use .print-env/bin/python or .print-env/Scripts/python.exe. Only set up extra desktop applications or live connections as needed with permission. After registration, verify the connection in a new session. Resume the original design after the required checks pass.
- tools/print-studio/skills/print-studio/SKILL.md for modelling and mesh edits
- tools/partproof/SKILL.md for SolidCraft assemblies
- tools/bambu-3mf/SKILL.md for project packaging and review
- tools/gridfinity-rebuilt-openscad/README.md for custom bins

If OpenSCAD is needed and missing, help install it with approval and run check_tools.py to verify export. Check partproof --help from the environment, build a small solid with build123d and inspect the exported file. If requested, check Blender rendering or FreeCAD export using scratch files. For Bambu Studio ask for the printer, nozzle and material, match the real profile names, and follow tools/print-studio/SETUP.md. Preserve existing configuration. Verify a test slice before claiming slicing works. If a required tool fails, diagnose it and verify a working route before starting the design.

For print-studio, read tools/print-studio/SETUP.md. If there is no configured printer, use tools/print-studio/skills/print-studio/config/printer.example.json only as a template for a new local printer.json. Set the workspace, paths and verified printer details. Point PRINT_STUDIO_CONFIG at that file when running the scripts. Do not assume example profile names apply to the user. Use scripts/check_mesh.py on a test STL before relying on the workflow.
