"""Gera a versão do site (index.html, assets/, manifest e service worker) a partir de entrada-bt.html.

entrada-bt.html é a fonte única do app: é o arquivo publicado no claude.ai e o
que se edita. Rode este script depois de cada alteração para atualizar o site
do GitHub Pages:

    python tools/build.py

O site sai instalável como app (PWA): manifest.webmanifest + sw.js, que guarda
os arquivos para o app abrir sem internet. A versão do cache muda sozinha a cada
build, então quem já instalou recebe a atualização na próxima vez que abrir com internet.
"""
import hashlib
import json
import pathlib
import re

RAIZ = pathlib.Path(__file__).resolve().parent.parent
FONTE = RAIZ / "entrada-bt.html"

src = FONTE.read_text(encoding="utf-8")

css = re.search(r"<style>\n?(.*?)</style>", src, re.S).group(1)
js = re.search(r"<script>\n?(.*?)</script>", src, re.S).group(1)
corpo = re.search(r'(<div class="wrap">.*?<div class="toast" id="toast" hidden></div>)', src, re.S).group(1)
titulo = re.search(r"<title>(.*?)</title>", src).group(1)

index = f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{titulo}</title>
<meta name="description" content="Dimensionamento de padrão de entrada de energia em baixa tensão – Enel SP (ET 0017/0018) e CPFL (GED 13/119).">
<meta name="theme-color" content="#13233B">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="assets/icons/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="assets/icons/apple-touch-icon.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Entrada BT">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@500;700;800&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap">
<link rel="stylesheet" href="assets/style.css">
</head>
<body>
{corpo}
<script src="assets/app.js"></script>
<script>if("serviceWorker" in navigator)window.addEventListener("load",()=>navigator.serviceWorker.register("sw.js").catch(()=>{{}}));</script>
</body>
</html>
"""

manifest = {
    "name": "Projetista Entrada BT",
    "short_name": "Entrada BT",
    "description": "Padrão de entrada em baixa tensão – Enel SP e CPFL",
    "lang": "pt-BR",
    "start_url": "./",
    "scope": "./",
    "display": "standalone",
    "background_color": "#EEF2F5",
    "theme_color": "#13233B",
    "icons": [
        {"src": "assets/icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "assets/icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
        {"src": "assets/icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
    ],
}

ARQUIVOS = ["./", "index.html", "assets/app.js", "assets/style.css", "manifest.webmanifest",
            "assets/icons/icon-192.png", "assets/icons/icon-512.png", "assets/icons/icon-maskable-512.png",
            "assets/icons/apple-touch-icon.png", "assets/icons/favicon-32.png"]
versao = hashlib.sha256((index + css + js).encode("utf-8")).hexdigest()[:10]

sw = f"""// Service worker do Projetista Entrada BT — gerado por tools/build.py, não edite à mão.
const CACHE = "entrada-bt-{versao}";
const FONTES = "entrada-bt-fontes";
const ARQUIVOS = {json.dumps(ARQUIVOS)};

self.addEventListener("install", e => {{
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ARQUIVOS)).then(() => self.skipWaiting()));
}});

self.addEventListener("activate", e => {{
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k !== CACHE && k !== FONTES).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
}});

self.addEventListener("fetch", e => {{
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  // fontes do Google: usa a cópia guardada e atualiza em segundo plano
  if (url.hostname === "fonts.googleapis.com" || url.hostname === "fonts.gstatic.com") {{
    e.respondWith(caches.open(FONTES).then(async c => {{
      const salvo = await c.match(req);
      const rede = fetch(req).then(r => {{ if (r.ok || r.type === "opaque") c.put(req, r.clone()); return r; }}).catch(() => salvo);
      return salvo || rede;
    }}));
    return;
  }}
  if (url.origin !== self.location.origin) return;
  // arquivos do app: tenta a internet (versão mais nova) e, sem conexão, usa a cópia guardada
  e.respondWith(fetch(req).then(r => {{
    if (r.ok) {{ const copia = r.clone(); caches.open(CACHE).then(c => c.put(req, copia)); }}
    return r;
  }}).catch(async () => (await caches.match(req, {{ ignoreSearch: true }})) ||
    (req.mode === "navigate" ? caches.match("index.html") : Response.error())));
}});
"""

(RAIZ / "assets").mkdir(exist_ok=True)
(RAIZ / "assets" / "style.css").write_text(css, encoding="utf-8", newline="\n")
(RAIZ / "assets" / "app.js").write_text(js, encoding="utf-8", newline="\n")
(RAIZ / "index.html").write_text(index, encoding="utf-8", newline="\n")
(RAIZ / "manifest.webmanifest").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
(RAIZ / "sw.js").write_text(sw, encoding="utf-8", newline="\n")
print(f"OK: index.html, assets/style.css, assets/app.js, manifest.webmanifest, sw.js (cache {versao})")
