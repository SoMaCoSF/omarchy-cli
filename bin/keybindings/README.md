# Keybinding data — a snapshot of SOM-DOC-11058

These JSON files are a byte copy of the keybinding data
authored for the container's shortcuts popup
(~/workspace/omarchy-plugin/keybindings/, SOM-DOC-11058),
shipped inside the CLI plugin so the TUI's KEYS view (and a
panel's DETAIL view) can render the same maps on the box:

- `global.json` — the container's own map (13 entries).
- `somacomarchy.<panel>.json` — one file per panel surface
  (85 entries across the fleet at the snapshot).

The TUI reads them as data and changes nothing in them.
Refresh by re-copying from the 11058 source when that data
moves; the TUI states the snapshot's stamp (SOM-DOC-11058)
on the KEYS view.
