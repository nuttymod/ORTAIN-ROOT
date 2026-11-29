export class Ortain {
  constructor(token, url = 'http://127.0.0.1:4318') { this.token = token; this.url = url; }
  async request(route, body) {
    const response = await fetch(`${this.url}/api/${route}`, { method: body === undefined ? 'GET' : 'POST', headers: { Authorization: `Bearer ${this.token}`, 'Content-Type': 'application/json' }, body: body === undefined ? undefined : JSON.stringify(body) });
    const value = await response.json(); if (!response.ok) throw new Error(value.error); return value;
  }
  files() { return this.request('files'); }
  read(path) { return this.request('file?path=' + encodeURIComponent(path)); }
  write(path, text, sha256 = null) { return this.request('file', { path, text, sha256 }); }
  clearCache() { return this.request('cache/clear', {}); }
}
