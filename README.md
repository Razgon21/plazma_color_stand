# Стенд цвета плазмы

Черновой стенд: светящаяся сфера на Three.js и палитра ИРК (индекса развития).
Сферу можно вращать и приближать, ползунок ИРК меняет её цвет по шкале
уголь → графит → серебро → бордовый → медь → янтарь → холодный белый.

Открыть: https://razgon21.github.io/plazma_color_stand/

Сфера — «импостор»: шейдер рисует её на полноэкранном треугольнике, пуская луч
из камеры в каждый пиксель. Узор поверхности берётся в координатах мира,
поэтому при вращении камеры (OrbitControls) видна другая сторона шара.

## Файлы

- `index.html` — самодостаточная страница: Three.js r160 встроен, работает без сети.
- `src/stand.src.html` — исходник, Three.js в нём подключается с CDN.
- `tools/build_stand.py` — сборка `index.html` из исходника.

## Как пересобрать

```bash
mkdir -p vendor
curl -fsSL -o vendor/three.module.min.js https://cdn.jsdelivr.net/npm/three@0.160.1/build/three.module.min.js
curl -fsSL -o vendor/OrbitControls.js https://cdn.jsdelivr.net/npm/three@0.160.1/examples/jsm/controls/OrbitControls.js
python3 -I tools/build_stand.py src/stand.src.html vendor/three.module.min.js vendor/OrbitControls.js index.html
```

Палитра задаётся таблицей опорных точек `PALETTE` в `src/stand.src.html`
(ИРК, цвет в OKLCH и сила свечения), подписи полос — в `BANDS`.

Three.js — © Three.js Authors, лицензия MIT.
