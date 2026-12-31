"""Profiles for installed games and source checkouts."""
from pathlib import Path

GAMES = {
    "infinite": ("The Cube Infinite", "addons",
                 ("The Cube Infinite.exe", "The Cube Infinite Christmas Beta.exe",
                  "The Cube Infinite C++ Edition.exe", "app.py", "infinite/app.py")),
    "sandbox": ("Nutty Sandbox", "Mods", ("NuttySandbox.exe", "Nutty Sandbox.exe")),
    "beta": ("The Cube Beta", "addons", ("the_cube_beta_summer.py",)),
    "generic": ("Game workspace", "", ()),
}
BEHAVIORS = ("Static", "Powder", "Liquid", "Gas", "Fire")


def profile(workspace, game="auto", entry=None):
    def exists(name):
        try:
            return workspace.path(name).is_file()
        except ValueError:
            return False

    def matches(key):
        for name in GAMES[key][2]:
            if name.endswith("app.py") and not exists(str(Path(name).with_name("spring.json"))):
                continue
            if exists(name):
                yield name

    if game == "auto":
        options = [key for key in GAMES if next(matches(key), None)]
        if entry:
            options = [key for key in options if entry in GAMES[key][2]]
        game = options[0] if len(options) == 1 else "generic"
        # The upstream Cube checkout also includes the old Beta game.
        if options == ["infinite", "beta"] and exists("infinite/app.py"):
            game = "infinite"
    title, folder, _ = GAMES[game]
    entry = entry or next(matches(game), None)
    if entry:
        file = workspace.path(entry)
        if not file.is_file() or file.suffix.lower() not in (".exe", ".py"):
            raise ValueError("Select a game .exe or .py inside the workspace")
        entry = file.relative_to(workspace.root).as_posix()
    if game == "infinite" and entry == "infinite/app.py":
        folder = "infinite/addons"
    return dict(id=game, title=title, entry=entry, mod_folder=folder,
                behaviors=BEHAVIORS if game == "sandbox" else ())


def validate_mod(workspace, target, name, text):
    import json
    folder = target["mod_folder"]
    path = workspace.path(name).relative_to(workspace.root)
    if (target["id"] not in ("sandbox", "infinite") or path.suffix.lower() != ".json"
            or path.parent.as_posix().casefold() != folder.casefold()):
        return
    def invalid(value):
        raise ValueError(f"Invalid JSON number: {value}")

    if not isinstance(text, str):
        raise ValueError("Expected JSON text")
    data = json.loads(text.lstrip("\ufeff"), parse_constant=invalid)
    if target["id"] == "sandbox" and isinstance(data, dict):
        for key, value in data.items():
            if key.casefold() == "behavior" and value not in BEHAVIORS:
                raise ValueError("Choose a behavior: " + ", ".join(BEHAVIORS))
