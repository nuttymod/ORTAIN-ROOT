import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from ortain.core import Workspace
from ortain.server import create_server

class FileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.workspace = Workspace(self.root)
    def test_write_conflict_restore(self):
        result = self.workspace.write("source.py","first",None)
        changed = self.workspace.write("source.py","second",result["sha256"])
        with self.assertRaises(ValueError): self.workspace.write("source.py","lost",result["sha256"])
        self.workspace.restore(changed["backup"])
        self.assertEqual(self.workspace.read("source.py")["text"],"first")
        self.assertEqual(self.workspace.files(),["source.py"])
    def test_traversal_and_symlink(self):
        for name in ("../outside",".git/config",".ortain/debug.jsonl","/etc/passwd"):
            with self.assertRaises(ValueError): self.workspace.path(name)
        try:
            (self.root/"link").symlink_to(self.root,target_is_directory=True)
        except OSError as exc:
            if getattr(exc, "winerror", None) != 1314:
                raise
            import _winapi
            _winapi.CreateJunction(str(self.root), str(self.root/"link"))
        with self.assertRaises(ValueError): self.workspace.path("link/file")
    def test_external_changes_visible(self):
        self.workspace.write("x","one",None)
        (self.root/"x").write_text("two")
        self.assertEqual(self.workspace.read("x")["text"],"two")
    def test_http_auth_origin_and_save(self):
        server,token = create_server(self.root,0)
        thread = threading.Thread(target=server.serve_forever,daemon=True); thread.start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        base = "http://127.0.0.1:"+str(server.server_port)
        with self.assertRaises(HTTPError) as context: urlopen(base+"/api/files")
        context.exception.close()
        self.assertEqual(context.exception.code,401)
        request = Request(base+"/api/files",headers={"Authorization":"Bearer "+token,"Origin":"https://other.test"})
        with self.assertRaises(HTTPError) as context: urlopen(request)
        context.exception.close()
        self.assertEqual(context.exception.code,403)
        request = Request(base+"/api/file",data=json.dumps({"path":"game.py","text":"hello","sha256":None}).encode(),headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"})
        with urlopen(request) as response: self.assertEqual(json.load(response)["text"],"hello")
if __name__ == "__main__": unittest.main()
