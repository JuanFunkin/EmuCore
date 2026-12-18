<p align="center"><img src="launcher/emucore/assets/icon.png" width="260" alt="EmuCore"></p>

# EmuCore

Un solo frontend para jugar desde **NES hasta Nintendo Switch**, con una sección de
configuración independiente por emulador (paquetes gráficos de Cemu, texturas y mods de
Dolphin / Citra / Eden, etc.).

| Sistema | Emulador | Extras en EmuCore |
|---|---|---|
| NES | `emulators/nes` | — |
| SNES | `emulators/snes9x` | — |
| Nintendo 64 | `emulators/project64` | — |
| GameCube / Wii | `emulators/dolphin` | texturas personalizadas, mods gráficos, Riivolution, parches |
| Nintendo DS | `emulators/melonds` | — |
| Nintendo 3DS | `emulators/citra` | texturas personalizadas, mods, volcado de texturas |
| Wii U | `emulators/cemu` | gestor y descargador de paquetes gráficos |
| Switch | `emulators/eden` (+ `yuzu` alterno) | mods romfs / exefs / cheats |

## Arquitectura

Cada emulador conserva su código fuente y su licencia (GPL, MIT, etc.) en `emulators/<id>/`.
Se compilan por separado y el launcher (`launcher/`, Python + Qt) los lanza con la
configuración de cada uno. Unir todos los núcleos en un único binario no es viable (distintos
build systems, versiones de Qt/wx/SDL y licencias).

Estructura de una instalación:

```
EmuCore/
├── EmuCore(.exe)
└── emulators/
    ├── dolphin/Dolphin.exe
    ├── cemu/Cemu.exe
    └── ...
```

El launcher busca los ejecutables en `emulators/<id>/` (hasta 3 niveles) o usa la ruta que
indiques en *Configuración*. Los datos de usuario (mods, texturas, paquetes gráficos) van en
`<emulador>/portable` (Cemu), `<emulador>/user` (Citra, Eden, Yuzu) o `%APPDATA%/EmuCore/data/<id>` (Dolphin, vía `-u`).

## Desarrollo

```
cd launcher
pip install -r requirements.txt pytest
PYTHONPATH=. python -m emucore        # ejecutar
PYTHONPATH=. python -m pytest -q      # pruebas
```

CI: `.github/workflows/launcher.yml` ejecuta las pruebas y empaqueta el launcher (Windows y Linux).

## Licencias y juegos

El código de cada emulador mantiene su licencia original (ver su carpeta). EmuCore no incluye
BIOS, claves, firmware ni juegos; debes aportar los tuyos, obtenidos legalmente.
Citra proviene del fork `weihuoya/citra`; el proyecto original fue retirado.
