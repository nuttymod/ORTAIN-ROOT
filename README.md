# ORTAIN ROOT

Game-directory development tools for The Cube Beta: a local code editor, file backups, debug audit log, read-cache invalidation, Python API and Python/Node.js/Go clients.

## Flash on Windows with CPE Flasher 1.2.9

Download **`Custom-Cube-Beta-ORTAIN-ROOT-0.1.1.tar`** from the ORTAIN ROOT website or release. Leave the TAR intact. In CPE Flasher 1.2.9, open **05 Custom Cube**, browse to the TAR in a slot, and check that slot. Choose your matching portable ZIP and game installation, configure the usual Python and userdata inputs, and keep **Full rewrite** enabled. With the game's loader ready for flashing, use **Flash ZIP + Recompile** and install the staged build.

Start the flashed game. The ORTAIN ROOT splash follows the normal loading screens. Press **F8** to start the authenticated local editor in your browser. It uses Windows' `py` or `python` command. If neither points to your game build Python, set `ORTAIN_ROOT_PYTHON` to the full path of that `python.exe` and relaunch the game. The editor service stops when the game closes.

`ortain-root-0.1.0.tar` is the original standalone toolkit. CPE Flasher reports it as invalid because it lacks the `CubeBeta/1` manifest. Use the new `Custom-Cube-Beta` TAR on tab 05.

## Use the standalone toolkit

Download `ortain-root-0.1.0.tar` from the website or GitHub release and extract it. Requires Python 3.10+. Install Cube Beta's own requirements separately. From the extracted directory:

```sh
python -m ortain.server /path/to/the-cube
```

Open the printed local URL and enter the printed session token. The editor lists the selected game's files, opens UTF-8 source/config files, creates files, saves with automatic backups, and restores the latest backup. A save rejects stale hashes if another process changed a file. Audit records and backups live in the game's `.ortain` folder. Clear cache clears ORTAIN's read cache, not engine caches.

For a custom loading screen and F8 editor shortcut while running the supported Python source entry:

```sh
python -m ortain.launch /path/to/the-cube --entry the_cube_beta_summer.py
```

The launcher imports the selected source entry and calls `main()`. F8 opens the local browser editor while the game runs. This is a browser-based companion editor, not a native pygame text pane. Requires a source checkout with pygame and the game's dependencies. Frozen executables cannot be rewritten as Python source. Integration with a full installed game has not been end-to-end verified.

## Scope

Unlike the existing NuttyMod `userdata`-only helper, ORTAIN exposes editable text files throughout the selected game directory, including game source and configuration. It runs with your existing filesystem permissions. It does not obtain OS root, bypass loader checks, rewrite compiled executables, or override the game's integrity policy. Editing checked files may require a normal rebuild/reflash. Restart to apply source edits. No remote arbitrary-code execution endpoint is provided.

The local API binds only to `127.0.0.1`, requires a random session token and rejects foreign browser origins. Keep tokens private. Avoid concurrent external replacement of game directories while editing.

## API

All `/api/` requests need `Authorization: Bearer SESSION_TOKEN`.

| Method | Route | Body / result |
| --- | --- | --- |
| GET | `/api/status` | Version and scope |
| GET | `/api/files` | Relative file paths |
| GET | `/api/file?path=settings.json` | `path`, `text`, `sha256` |
| POST | `/api/file` | `path`, `text`, `sha256` (null for a new file) |
| POST | `/api/restore` | `backup` UUID |
| POST | `/api/cache/clear` | `{}` |

SDKs live in `sdk/python`, `sdk/node` (Node 18+) and `sdk/go` (Go 1.20+). Read a file and pass its returned hash when writing. The Python `ortain.core.Workspace` class also offers direct file access without HTTP.

```python
from ortain.core import Workspace
workspace = Workspace('/path/to/the-cube')
file = workspace.read('settings.json')
workspace.write(file['path'], file['text'], file['sha256'])
```

## Development

Run `python -m unittest discover -s tests`. Build the standalone TAR with `python tools/package.py` or the flasher overlay with `python tools/package_flash.py`. Website files are in `docs/`. Neither package redistributes game assets or game source.
