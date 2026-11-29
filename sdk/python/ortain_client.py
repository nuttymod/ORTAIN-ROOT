import json
from urllib.request import Request, urlopen
class Ortain:
    def __init__(self, token, url="http://127.0.0.1:4318"):
        self.token, self.url = token, url
    def request(self, route, body=None):
        request = Request(self.url+"/api/"+route, data=json.dumps(body).encode() if body is not None else None, headers={"Authorization":"Bearer "+self.token,"Content-Type":"application/json"})
        with urlopen(request,timeout=10) as response: return json.load(response)
    def files(self): return self.request("files")
    def read(self, path):
        from urllib.parse import quote
        return self.request("file?path="+quote(path))
    def write(self, path, text, sha256=None): return self.request("file",dict(path=path,text=text,sha256=sha256))
    def clear_cache(self): return self.request("cache/clear",{})
