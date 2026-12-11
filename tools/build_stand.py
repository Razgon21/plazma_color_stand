#!/usr/bin/env python3
"""Собирает стенд плазмы из src/stand.src.html в два варианта.

1. index.html — самодостаточный файл: three.js r160 и OrbitControls встроены как
   обычные скрипты, поэтому файл открывается без сети и с file:// (его можно переслать).
2. Фрагмент для публикации как Artifact (необязательный пятый путь): без doctype, html,
   head и body (их добавляет публикация); three.js r147 грузится с cdn.jsdelivr.net
   обычными скриптами, как требуют правила страниц, сам файл — только код стенда.

Запуск:
  python3 -I build_stand.py <stand.src.html> <three.module.min.js> <OrbitControls.js> <index.html> [<фрагмент.html>]

Файлы three.js r160 (та же версия, что в продукте) скачиваются в отдельную пустую папку:
  curl -fsSL -o three.module.min.js https://cdn.jsdelivr.net/npm/three@0.160.1/build/three.module.min.js
  curl -fsSL -o OrbitControls.js https://cdn.jsdelivr.net/npm/three@0.160.1/examples/jsm/controls/OrbitControls.js
"""
import re
import sys
from pathlib import Path

CDN_SCRIPTS = (
    '<script src="https://cdn.jsdelivr.net/npm/three@0.147.0/build/three.min.js"></script>\n'
    '<script src="https://cdn.jsdelivr.net/npm/three@0.147.0/examples/js/controls/OrbitControls.js"></script>\n'
)
GUARD = (
    "if (!THREE || !OrbitControls) {\n"
    "  document.getElementById('meta').textContent = 'Не загрузилась библиотека three.js: проверьте соединение и обновите страницу.';\n"
    "  return;\n"
    "}\n"
)

src_html, three_js, orbit_js, out_html = map(Path, sys.argv[1:5])
fragment_out = Path(sys.argv[5]) if len(sys.argv) > 5 else None
source = src_html.read_text(encoding="utf-8")


def inline_vendor() -> str:
    """three.module.min.js и OrbitControls.js → два обычных скрипта (window.THREE, window.THREE_OrbitControls)."""
    three = three_js.read_text(encoding="utf-8")
    orbit = orbit_js.read_text(encoding="utf-8")
    idx = three.rfind(";export{")
    tail = three[idx + len(";export{"):].rstrip()
    assert idx > 0 and tail.endswith("};"), "неожиданный конец three.module.min.js"
    assert three.count("export{") == 1, "в three.module.min.js больше одного export"
    pairs = []
    for item in tail[:-2].split(","):
        item = item.strip()
        if item:
            local, _, name = item.partition(" as ")
            pairs.append((local.strip(), (name or local).strip()))
    three_classic = (
        "(function(){'use strict';\n" + three[: idx + 1]
        + "\nwindow.THREE={" + ",".join(f"{n}:{l}" for l, n in pairs) + "};\n})();"
    )
    m = re.match(r"\s*import\s*\{([^}]*)\}\s*from\s*'three';", orbit)
    assert m, "не найден import в OrbitControls.js"
    names = [s.strip() for s in m.group(1).split(",") if s.strip()]
    body = orbit[m.end():]
    assert body.count("export { OrbitControls };") == 1
    body = body.replace("export { OrbitControls };", "window.THREE_OrbitControls = OrbitControls;")
    assert re.search(r"^\s*(import|export)\s", body, re.M) is None
    orbit_classic = "(function(){'use strict';\nconst { " + ", ".join(names) + " } = window.THREE;\n" + body + "\n})();"
    script = lambda code: "<script>\n" + code.replace("</script", "<\\/script") + "\n</script>"
    return script(three_classic) + "\n" + script(orbit_classic)


def build(mode: str) -> str:
    html = source
    importmap = re.compile(r'<script type="importmap">.*?</script>\s*', re.S)
    assert len(importmap.findall(html)) == 1, "importmap не найден"
    if mode == "inline":
        # Без сети: шрифт системный, three.js встроен вместо importmap
        html = re.sub(r'\s*<link rel="preconnect"[^>]*>', "", html)
        html = re.sub(r'\s*<link href="https://fonts\.googleapis\.com[^>]*>', "", html)
        vendor = inline_vendor()
        html = importmap.sub(lambda _m: vendor + "\n", html)
        imports = "const THREE = window.THREE;\nconst OrbitControls = window.THREE_OrbitControls;"
    else:
        # Публикация: библиотеки с CDN обычными скриптами, после разметки и перед кодом стенда
        html = importmap.sub("", html)
        imports = "const THREE = window.THREE;\nconst OrbitControls = THREE && THREE.OrbitControls;"
    mod_open = '<script type="module">'
    assert html.count(mod_open) == 1
    html = html.replace(mod_open, (CDN_SCRIPTS if mode == "cdn" else "") + "<script>\n(function () {\n'use strict';")
    head = "import * as THREE from 'three';\nimport { OrbitControls } from 'three/addons/controls/OrbitControls.js';"
    assert html.count(head) == 1, "импорты в исходнике изменились"
    html = html.replace(head, imports + "\n" + GUARD)
    last = html.rfind("</script>")
    return html[:last] + "})();\n" + html[last:]


full = build("inline")
out_html.write_text(full, encoding="utf-8")
print(f"{out_html}: {len(full.encode('utf-8')):,} байт (самодостаточный)")

if fragment_out:
    frag = build("cdn")
    for pattern in [r"<!doctype html>\s*", r'<html lang="ru">\s*', r"\s*</html>\s*", r"<head>\s*", r"\s*</head>",
                    r"<body>\s*", r"\s*</body>", r'<meta charset="utf-8">\s*', r'<meta name="viewport"[^>]*>\s*']:
        # Тег должен встречаться ровно один раз во всём файле, иначе можно задеть код
        assert len(re.findall(pattern, frag, flags=re.I)) == 1, pattern
        frag = re.sub(pattern, "\n" if "/" in pattern else "", frag, count=1, flags=re.I)
    fragment_out.parent.mkdir(parents=True, exist_ok=True)
    fragment_out.write_text(frag.strip() + "\n", encoding="utf-8")
    print(f"{fragment_out}: {len(frag.encode('utf-8')):,} байт (фрагмент для публикации, three.js с CDN)")
