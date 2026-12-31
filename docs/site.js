const examples={'settings.json':'{\n  "title": "The Cube Infinite / ORTAIN",\n  "gravity": 900,\n  "music": true\n}','gameplay.py':'# Example source file\nGRAVITY = 900\n\ndef jump(velocity):\n    return velocity - 420\n','root_manifest.json':'{\n  "name": "ORTAIN-ROOT-INFINITE",\n  "scope": "game-directory",\n  "version": "4.0.0"\n}'};let selected='settings.json';const demo=document.getElementById('demo');demo.value=examples[selected];document.querySelectorAll('[data-file]').forEach(button=>button.onclick=()=>{selected=button.dataset.file;demo.value=examples[selected];document.getElementById('filename').textContent=selected;document.querySelectorAll('[data-file]').forEach(b=>b.classList.toggle('selected',b===button));document.getElementById('feedback').textContent='Example workspace'});document.getElementById('save').onclick=()=>{examples[selected]=demo.value;document.getElementById('feedback').textContent='Example saved for this visit'};document.getElementById('reset').onclick=()=>{demo.value=examples[selected];document.getElementById('feedback').textContent='Unsaved changes reset'};const snippets={python:`from ortain_client import Ortain

root = Ortain(token="SESSION_TOKEN")
file = root.read("settings.json")
print(file["text"])
root.clear_cache()`,node:`import { Ortain } from './ortain.mjs';

const root = new Ortain('SESSION_TOKEN');
const file = await root.read('settings.json');
console.log(file.text);
await root.clearCache();`,go:`client := ortain.Client{Token: "SESSION_TOKEN"}
file, err := client.Read("settings.json")
if err != nil { log.Fatal(err) }
fmt.Println(string(file))`};document.getElementById('snippet').textContent=snippets.python;document.querySelectorAll('[data-lang]').forEach(button=>button.onclick=()=>{document.getElementById('snippet').textContent=snippets[button.dataset.lang];document.querySelectorAll('[data-lang]').forEach(b=>b.classList.toggle('selected',b===button))});