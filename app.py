#!/usr/bin/env python3
"""UK Field Manual Builder — local-only, standard-library Python app."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import json, webbrowser, threading, mimetypes, re, urllib.parse

HERE = Path(__file__).resolve().parent
DATA = HERE / "manual.json"
IMAGES = HERE / "images"
HOST, PORT = "127.0.0.1", 8765

def load():
    return json.loads(DATA.read_text(encoding="utf-8"))
def save(obj):
    DATA.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
def words(s):
    return len(re.findall(r"\b[\w’'-]+\b", s, flags=re.UNICODE))

PAGE = r"""<!doctype html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>UK Field Manual Builder</title><style>
:root{--navy:#173447;--paper:#f4f2eb;--panel:#fffefa;--line:#d9dfdc;--teal:#2d6875}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:#1b303c;font:15px/1.6 system-ui, sans-serif}
header{background:var(--navy);color:white;padding:16px 20px;position:sticky;top:0;z-index:2}
.top{display:flex;gap:12px;align-items:center;flex-wrap:wrap}.brand{font-weight:800;min-width:210px}.brand small{display:block;font-weight:400;opacity:.75}
input,textarea{font:inherit}#search{flex:1;min-width:180px;padding:10px;border:1px solid #80939d;border-radius:7px;background:#25475a;color:white}
button{border:1px solid var(--line);background:white;color:#183445;padding:8px 12px;border-radius:7px;font:inherit;cursor:pointer}
button.primary{background:var(--teal);border-color:var(--teal);color:white}
.wrap{max-width:1400px;margin:auto;display:grid;grid-template-columns:290px 1fr;gap:18px;padding:18px}
aside,.editor,.intro{background:var(--panel);border:1px solid var(--line);border-radius:11px}
aside{padding:12px;align-self:start;position:sticky;top:88px;max-height:calc(100vh - 105px);overflow:auto}
aside h3{font-size:12px;text-transform:uppercase;letter-spacing:.1em;color:#60727d}
.ch{display:block;width:100%;text-align:left;margin:4px 0;white-space:normal}
.ch.active{background:#e7f0ef;border-color:#9bbab8}
main{min-width:0}.intro{padding:18px;margin-bottom:14px}.intro h1{font:700 30px Georgia,serif;margin:0 0 5px}
.stats{display:flex;gap:14px;flex-wrap:wrap;color:#536975;font-size:13px}
.editor{padding:18px}.editor input{width:100%;font:700 24px Georgia,serif;padding:8px;border:1px solid var(--line);border-radius:6px;margin-bottom:10px}
textarea{width:100%;min-height:58vh;padding:15px;border:1px solid var(--line);border-radius:7px;resize:vertical;font:15px/1.65 ui-monospace,SFMono-Regular,Menlo,monospace}
.toolbar{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0}.hint{font-size:12px;color:#61737c}.status{font-size:13px;color:#32644d}
#preview{background:white;border:1px solid var(--line);border-radius:8px;padding:20px;margin-top:14px;display:none}
#preview h1,#preview h2{font-family:Georgia,serif}#preview table{border-collapse:collapse;width:100%}#preview td,#preview th{border:1px solid #ccd4d3;padding:7px}
#preview img,.book-img{max-width:100%;height:auto;display:block;margin:12px 0;border:1px solid #d9dfdc;background:#fff}
a{color:#145c70}
@media(max-width:800px){.wrap{display:block;padding:10px}aside{position:static;max-height:240px;margin-bottom:12px}.editor{padding:12px}header{position:static}}
@media print{header,aside,.intro,.toolbar,.hint{display:none!important}.wrap{display:block;padding:0}.editor{border:0;padding:0}textarea{display:none}#preview{display:block!important;border:0}}
</style></head><body>
<header><div class="top"><div class="brand">FIELD MANUAL BUILDER<small>Local-only · UK offline reference</small></div>
<input id="search" placeholder="Search chapters or text…"><button onclick="saveAll()" class="primary">Save changes</button><button onclick="exportHtml()">Export offline book</button></div></header>
<div class="wrap"><aside><h3>Chapters</h3><div id="chapters"></div><hr><button onclick="addChapter()">+ Add chapter</button><p class="hint">Your data is stored in manual.json on this Mac. Keep a backup copy.</p></aside>
<main><div class="intro"><h1>Build your own 20,000-word manual</h1><p>Expand each chapter with practical explanations, procedures, diagrams, checklists and offline references. This editor runs on your Mac without cloud services or paid APIs.</p>
<div class="stats"><span id="wc">Words: —</span><span id="target">Target: 20,000</span><span id="progress">Progress: —</span><span id="saveStatus" class="status">Ready</span></div></div>
<div class="editor"><input id="title"><div class="toolbar"><button onclick="insertText('## New subsection\\n\\n')">Add subsection</button><button onclick="insertText('### Equipment and materials\\n\\n')">Equipment template</button><button onclick="insertText('### Step-by-step procedure\\n\\n1. Prepare…\\n2. Check…\\n3. Carry out…\\n4. Verify…\\n')">Procedure template</button><button onclick="insertText('> SAFETY: Describe the hazard, safe boundary and stop-work condition.\\n\\n')">Safety note</button><button onclick="insertText('![Diagram](images/fire-triangle.svg)\\n\\n')">Insert image</button><button onclick="showPreview()">Preview</button><button onclick="window.print()">Print / PDF</button></div>
<textarea id="body" spellcheck="true"></textarea><div class="toolbar"><button class="primary" onclick="saveAll()">Save chapter</button><button onclick="deleteChapter()">Delete chapter</button><button onclick="exportJson()">Backup JSON</button><button onclick="importJson()">Import JSON</button></div>
<div class="hint">Formatting: Markdown headings (# / ## / ###), bullets (-), numbered steps (1.), bold (**text**), images (![alt](images/file.svg)), links ([label](https://…)), and tables. Keep critical telephone numbers in plain text as well as tap-to-call links in the exported book.</div><div id="preview"></div></div></main></div>
<script>
let doc=null, selected=0, dirty=false, imgCache={};
const $=id=>document.getElementById(id);
async function api(path,opts={}){let r=await fetch(path,opts);if(!r.ok)throw new Error(await r.text());return r.json()}
function count(s){return (s.match(/[\\p{L}\\p{N}][\\p{L}\\p{N}’'-]*/gu)||[]).length}
function total(){return doc.chapters.reduce((n,c)=>n+count(c.title+' '+c.text),0)}
function renderNav(filter=''){let box=$('chapters');box.innerHTML='';doc.chapters.forEach((c,i)=>{if(filter&&!((c.title+' '+c.text).toLowerCase().includes(filter)))return;let b=document.createElement('button');b.className='ch '+(i===selected?'active':'');b.textContent=(i+1)+'. '+c.title;b.onclick=()=>select(i);box.appendChild(b)})}
function stats(){let n=total();$('wc').textContent='Words: '+n.toLocaleString();$('progress').textContent='Progress: '+Math.min(100,Math.round(n/20000*100))+'%';$('saveStatus').textContent=dirty?'Unsaved changes':'Saved'}
function select(i){if(dirty&&!confirm('Discard unsaved edits?'))return;selected=i;let c=doc.chapters[i];$('title').value=c.title;$('body').value=c.text;dirty=false;renderNav($('search').value.toLowerCase());stats();$('preview').style.display='none'}
function changed(){dirty=true;stats()}
$('title').oninput=changed;$('body').oninput=changed;
$('search').oninput=()=>renderNav($('search').value.toLowerCase());
function saveCurrent(){if(!doc)return;doc.chapters[selected].title=$('title').value;doc.chapters[selected].text=$('body').value}
async function saveAll(){saveCurrent();try{doc=await api('/save',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(doc)});dirty=false;renderNav($('search').value.toLowerCase());stats()}catch(e){alert('Could not save: '+e.message)}}
function insertText(s){let t=$('body'),a=t.selectionStart,b=t.selectionEnd;t.setRangeText(s,a,b,'end');t.focus();changed()}
function addChapter(){saveCurrent();doc.chapters.push({title:'New chapter',text:'# New chapter\\n\\n## Purpose\\n\\n## Principles\\n\\n## Equipment\\n\\n## Procedure\\n\\n## Fault finding\\n\\n## Safety limits\\n\\n## Offline references\\n'});selected=doc.chapters.length-1;select(selected);renderNav()}
async function deleteChapter(){if(doc.chapters.length<2)return alert('Keep at least one chapter.');if(!confirm('Delete this chapter?'))return;doc.chapters.splice(selected,1);selected=Math.max(0,selected-1);await saveAll();select(selected)}
function esc(s){return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;')}
function md(s, imgMap){
  let x=esc(s);
  x=x.replace(/!\\[([^\\]]*)\\]\\(([^)]+)\\)/g,function(_,alt,src){
    let u=src.trim();
    if(imgMap&&imgMap[u])u=imgMap[u];
    return '<img class="book-img" alt="'+esc(alt)+'" src="'+u.replace(/"/g,'&quot;')+'">';
  });
  x=x.replace(/\\[([^\\]]+)\\]\\(([^)]+)\\)/g,'<a href="$2">$1</a>');
  x=x.replace(/^### (.*)$/gm,'<h3>$1</h3>').replace(/^## (.*)$/gm,'<h2>$1</h2>').replace(/^# (.*)$/gm,'<h1>$1</h1>');
  x=x.replace(/\\*\\*(.*?)\\*\\*/g,'<b>$1</b>');
  x=x.replace(/^> (.*)$/gm,'<blockquote>$1</blockquote>');
  x=x.replace(/^- (.*)$/gm,'<li>$1</li>').replace(/^(\\d+)\\. (.*)$/gm,'<li>$2</li>');
  x=x.replace(/\\n\\n/g,'</p><p>');
  return '<p>'+x+'</p>';
}
function showPreview(){saveCurrent();$('preview').innerHTML=md(doc.chapters[selected].text);$('preview').style.display='block'}
function collectImagePaths(text){
  let out=[],re=/!\\[[^\\]]*\\]\\(([^)]+)\\)/g,m;
  while((m=re.exec(text))){let p=m[1].trim();if(out.indexOf(p)<0)out.push(p)}
  return out;
}
async function toDataUri(path){
  if(imgCache[path])return imgCache[path];
  if(/^https?:/i.test(path)||path.indexOf('data:')===0)return path;
  let r=await fetch('/'+path.replace(/^\\.\\//,''));
  if(!r.ok)throw new Error('Missing image '+path);
  let blob=await r.blob();
  let data=await new Promise(function(res,rej){let fr=new FileReader();fr.onload=function(){res(fr.result)};fr.onerror=rej;fr.readAsDataURL(blob)});
  imgCache[path]=data;return data;
}
async function exportHtml(){
  await saveAll();
  let d=doc, paths=[];
  d.chapters.forEach(function(c){collectImagePaths(c.text).forEach(function(p){if(paths.indexOf(p)<0)paths.push(p)})});
  let map={};
  for(let i=0;i<paths.length;i++){
    try{map[paths[i]]=await toDataUri(paths[i])}catch(e){console.warn(e);map[paths[i]]=paths[i]}
  }
  let content=d.chapters.map(function(c){return '<article>'+md('# '+c.title+'\\n\\n'+c.text,map)+'</article>'}).join('');
  let h='<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>'+esc(d.title)+'</title><style>body{max-width:900px;margin:30px auto;padding:0 18px;font:17px/1.65 system-ui;color:#20313b}h1,h2{font-family:Georgia}article{page-break-before:always}blockquote{border-left:4px solid #387;padding:10px;background:#eef4f2}li{margin:5px 0}img{max-width:100%;height:auto;display:block;margin:12px 0}@media print{body{font-size:11pt}}</style><h1>'+esc(d.title)+'</h1><p>Offline edition. Verify emergency numbers and technical instructions before use.</p>'+content;
  let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([h],{type:'text/html'}));a.download='UK-Survival-Manual-Offline.html';a.click();URL.revokeObjectURL(a.href)
}
function exportJson(){let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(doc,null,2)],{type:'application/json'}));a.download='manual-backup.json';a.click();URL.revokeObjectURL(a.href)}
function importJson(){let i=document.createElement('input');i.type='file';i.accept='.json,application/json';i.onchange=async()=>{let f=i.files[0];if(!f)return;try{let d=JSON.parse(await f.text());if(!Array.isArray(d.chapters))throw Error('Missing chapters');doc=d;selected=0;await saveAll();select(0)}catch(e){alert('Invalid backup: '+e.message)}};i.click()}
(async()=>{doc=await api('/data');renderNav();select(0)})().catch(e=>alert('Could not load manual: '+e.message));
</script></body></html>"""

def safe_image_path(url_path: str):
    """Map /images/... to a file under IMAGES only."""
    raw = urllib.parse.unquote(url_path.split("?", 1)[0])
    if not raw.startswith("/images/"):
        return None
    rel = raw[len("/images/"):]
    if not rel or ".." in rel.split("/") or rel.startswith("/"):
        return None
    path = (IMAGES / rel).resolve()
    try:
        path.relative_to(IMAGES.resolve())
    except ValueError:
        return None
    return path if path.is_file() else None

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/data" or self.path.startswith("/data?"):
            b = json.dumps(load(), ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
        elif self.path == "/" or self.path.startswith("/?"):
            b = PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
        else:
            img = safe_image_path(self.path)
            if img is None:
                self.send_error(404)
                return
            data = img.read_bytes()
            ctype = mimetypes.guess_type(str(img))[0] or "application/octet-stream"
            if img.suffix.lower() == ".svg":
                ctype = "image/svg+xml"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "public, max-age=3600")
            self.end_headers()
            self.wfile.write(data)

    def do_POST(self):
        if self.path != "/save":
            self.send_error(404)
            return
        n = int(self.headers.get("Content-Length", "0"))
        obj = json.loads(self.rfile.read(n))
        if not isinstance(obj.get("chapters"), list):
            self.send_error(400)
            return
        save(obj)
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *args):
        pass

if __name__ == "__main__":
    srv = ThreadingHTTPServer((HOST, PORT), Handler)
    print("UK Field Manual Builder is running locally at http://127.0.0.1:8765")
    print("Keep this Terminal window open. Press Control-C to stop.")
    threading.Timer(0.8, lambda: webbrowser.open(f"http://{HOST}:{PORT}")).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
