# TyX application icons

Original TyX wordmark artwork, typeset for this application with a lowered y
between serif capitals. The neutral paper and blue-gray palette accompanies the
compact LyX-inspired TyX theme. No LyX or Typst logo artwork is included.

The 16, 32 and 128 pixel PNGs are used by Tk and the Linux/Windows installers.

The fixed menu, toolbar, dialog-button and workspace-control artwork is bundled
in `chrome_icons.json` as transparent PNGs keyed by their visual identifiers.
Regenerate this catalog after editing the drawing routines with
`python tools/generate_chrome_icons.py` from the source directory. Dynamic menu
badges or missing catalog entries are still rendered on demand.
