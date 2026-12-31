import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from ortain.core import Workspace
from ortain.games import profile
from ortain.launch import command
from ortain.server import create_server


class Compatibility(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.ws = Workspace(self.root)

    def test_windows_entries(self):
        for name in ("The Cube Infinite.exe", "The Cube Infinite Christmas Beta.exe",
                     "The Cube Infinite C++ Edition.exe", "NuttySandbox.exe", "Nutty Sandbox.exe"):
            path = self.root / name
            path.touch()
            game = profile(self.ws)
            self.assertEqual(game["id"], "sandbox" if name.startswith("Nutty") else "infinite")
            self.assertEqual(command(self.ws, game), [str(path)])
            path.unlink()

    def test_source_checkout(self):
        self.ws.write("the_cube_beta_summer.py", "", None)
        self.assertEqual(profile(self.ws)["id"], "beta")
        self.ws.write("infinite/app.py", "", None)
        self.ws.write("infinite/spring.json", "{}", None)
        game = profile(self.ws)
        self.assertEqual(game["mod_folder"], "infinite/addons")
        with self.assertRaisesRegex(ValueError, "infinite_native"):
            command(self.ws, game)
        self.ws.write("infinite/infinite_native.dll", "", None)
        self.assertEqual(command(self.ws, game), [sys.executable, str(self.root/"infinite/app.py")])

    def test_entry_boundaries(self):
        self.ws.write("NuttySandbox-Installer.exe", "", None)
        with self.assertRaises(ValueError):
            command(self.ws, profile(self.ws))
        for name in ("../escape.py", "config.json", "missing.exe"):
            with self.assertRaises(ValueError):
                profile(self.ws, "sandbox", name)
        self.ws.write("NuttySandbox.exe", "", None)
        self.ws.write("The Cube Infinite.exe", "", None)
        with self.assertRaises(ValueError):
            command(self.ws, profile(self.ws))

    def start(self, game):
        server, token = create_server(self.root, 0, game=game)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.base = f"http://127.0.0.1:{server.server_port}/api/"
        self.headers = {"Authorization": "Bearer " + token}

    def api(self, route, **body):
        data = json.dumps(body).encode() if body else None
        with urlopen(Request(self.base + route, data=data, headers=self.headers)) as response:
            return json.load(response)

    def test_sandbox_mod(self):
        self.start("sandbox")
        status = self.api("status")
        self.assertEqual(status["version"], "4.0.0")
        self.assertEqual(status["game"]["mod_folder"], "Mods")
        path = "Mods/Snow.json"
        for invalid in ("{", "NaN", '{"Behavior":"Mist"}'):
            with self.assertRaises(HTTPError) as err:
                self.api("file", path=path, text=invalid, sha256=None)
            err.exception.close()
            self.assertEqual(err.exception.code, 400)
            self.assertFalse((self.root/path).exists())
        self.api("file", path=path, text='{"Behavior":"Powder"}', sha256=None)
        self.assertEqual(self.api("files"), [path])

    def test_infinite_addon(self):
        self.start("infinite")
        path = "addons/test.json"
        first = self.api("file", path=path, text='{"shapes":[]}', sha256=None)
        second = self.api("file", path=path, text='{"events":[]}', sha256=first["sha256"])
        self.assertEqual(self.api("restore", backup=second["backup"])["text"], first["text"])
