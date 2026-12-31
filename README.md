# ORTAIN-ROOT-INFINITE v4

[Download v4.0.0 for Windows](https://github.com/nuttymod/ORTAIN-ROOT/raw/main/docs/downloads/ORTAIN-ROOT-INFINITE-4.0.0.tar) · [SHA-256](docs/downloads/ORTAIN-ROOT-INFINITE-4.0.0.tar.sha256)

Launch **The Cube Infinite** or **Nutty Sandbox** alongside a local browser editor with game-specific mod folders, JSON checks, backups and a token-protected API.

## Get started

1. Install Python 3.10+ with Tk and extract the TAR with `tar -xf ORTAIN-ROOT-INFINITE-4.0.0.tar`. Install your game separately in a writable directory.
2. Run `python "Start ORTAIN.py"` from the extracted folder. Pick the trusted game executable and choose its profile. Avoid installers and launchers.
3. In the browser, choose **Browse addons/** or **Browse Mods/**. Open an existing mod or type a new relative path and paste your mod JSON. Press **Ctrl+S** to save. Restart the game to load changes. Save before closing the game, which stops the editor server.

| Game | Where to edit | Notes |
| --- | --- | --- |
| [The Cube Infinite](https://github.com/nuttyinc578/the-cube/tree/main/infinite) | `addons/*.json` | Supports Spring, Christmas Beta and C++ Edition executable names. Leave loader-checked files such as spring.json intact. |
| [Nutty Sandbox v5.1](https://github.com/nuttyinc065/nutty-sandbox/releases/tag/v5.1) | `Mods/*.json` beside the executable | Requires the .NET 10 Desktop Runtime. Material behaviors include Static, Powder, Liquid, Gas and Fire. |

The editor checks JSON syntax on API saves directly in these mod folders and checks top-level Sandbox behavior values. The game still checks the full mod format. Format JSON uses browser number precision. Backups are stored locally under `.ortain`.

## Command line

```powershell
python -m ortain.launch "C:/Games/The Cube Infinite" --open
python -m ortain.launch "C:/Games/Nutty Sandbox" --game sandbox --entry NuttySandbox.exe --open
python -m ortain.server "C:/Games/Nutty Sandbox" --game sandbox
```

Use `--entry` for renamed games and `--game infinite` or `--game sandbox` to override detection. Only launch trusted files. For a Cube source checkout, v4 recognizes `infinite/app.py` with `spring.json` and requires the game's dependencies and `infinite_native.dll` beside the script to launch. The editor alone works without game dependencies. Keep the local URL and session token private.

## Legacy Cube Beta only

The separate [Cube Beta overlay](docs/downloads/Custom-Cube-Beta-ORTAIN-ROOT-0.2.0.tar) retains native F3 controls, add-on permissions, CPE settings and optimization. These features and the flash instructions below apply only to Beta. Infinite and Nutty Sandbox use the v4 browser editor.

### Flash on Windows with CPE Flasher 1.2.9

Download **`Custom-Cube-Beta-ORTAIN-ROOT-0.2.0.tar`** from the ORTAIN ROOT website or release. Leave the TAR intact. In CPE Flasher 1.2.9, open **05 Custom Cube**, browse to the TAR in a slot, and check that slot. Replace the previous ORTAIN ROOT slot if upgrading. Choose your matching portable ZIP and game installation, configure the usual Python and userdata inputs, and keep **Full rewrite** enabled. With the game's loader ready for flashing, use **Flash ZIP + Recompile** and install the staged build.

Start the flashed game. The ORTAIN ROOT splash follows the normal loading screens. Press **F3** to open the native editor in the game window. Use **Ctrl+S** to save and **Esc** or **F3** to close. The editor creates backups in `.ortain`; changes to compiled game code take effect after a rebuild. F8 stays available to NuttyMod Client.

- **CPE Settings** sets the Aspire host, Node port and bridge status for the next Play session. Turn overrides off to use the existing game settings.
- **ORTAIN ROOT Settings** blocks new file access requests or revokes session grants.
- **Optimization** offers 30 or 45 FPS limits on the main, settings and add-on menus, and clears cached backgrounds and the editor index. It leaves simulation timing alone.

`ortain-root-0.1.0.tar` is the original standalone toolkit. CPE Flasher reports it as invalid because it lacks the `CubeBeta/1` manifest. Use the new `Custom-Cube-Beta` TAR on tab 05.

### Request access from an add-on or mod

An ORTAIN request first opens a permission prompt. Accepting opens a separate security warning. Confirming the warning delivers a game-file access object to the requester. Denying or canceling either step leaves access unavailable. Grants expire when the game closes and can be revoked from ORTAIN ROOT Settings. These controls apply to the ORTAIN API. The game's existing trusted Python and Ruby execution is outside this permission system.

A mod running after the ORTAIN startup hook can use `app.ortain_root.request_game_access(name, reason, callback)`. A Python add-on available after startup can import the same function from `ortain_root_api`. The callback only runs on approval and receives an object with `files()`, `read(path)`, `write(path, text, sha256)`, and `restore(backup)`. Pass the hash returned by `read` to update an existing file. Requests are asynchronous and shown on the game thread.

For an add-on that needs this access at startup, place `my-addon.ortain.json` and its `_my_addon.py` entry in the game's usual add-on directory. Cube Beta skips underscore-prefixed entries on its ordinary add-on path. ORTAIN reads the declaration on startup and on Add-ons Reload, then executes the captured entry only after both confirmations. The entry defines `on_grant(access)`.

```json
{
  "name": "My Add-on",
  "permission": "game-installation",
  "reason": "Read the game settings for an add-on compatibility check.",
  "entry": "_my_addon.py"
}
```

## Use the standalone toolkit

For editor-only mode, run this from the extracted v4 folder.

```sh
python -m ortain.server /path/to/the-cube
```

Open the printed local URL and enter the printed session token. The editor lists the selected game's files, opens UTF-8 source/config files, creates files, saves with automatic backups, and restores the latest backup. A save rejects stale hashes if another process changed a file. Audit records and backups live in the game's `.ortain` folder. Clear cache clears ORTAIN's read cache, not engine caches.

## Scope

Unlike the existing NuttyMod `userdata`-only helper, ORTAIN exposes editable text files throughout the selected game directory, including game source and configuration. It runs with your existing filesystem permissions. It does not obtain OS root, bypass loader checks, rewrite compiled executables, or override the game's integrity policy. Editing checked files may require a normal rebuild/reflash. Restart to apply source edits. No remote arbitrary-code execution endpoint is provided.

The local API binds only to `127.0.0.1`, requires a random session token and rejects foreign browser origins. Keep tokens private. Avoid concurrent external replacement of game directories while editing.

## API

All `/api/` requests need `Authorization: Bearer SESSION_TOKEN`.

| Method | Route | Body / result |
| --- | --- | --- |
| GET | `/api/status` | Version, scope and game profile |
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
