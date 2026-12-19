<p align="center"><img src="launcher/emucore/assets/icon.png" width="260" alt="EmuCore"></p>

# EmuCore

🇬🇧 English · 🇪🇸 [Español](README.es.md)

One frontend to play everything from the **NES to the Nintendo Switch**, with a separate settings
page for each emulator (Cemu graphic packs, custom textures and mods for Dolphin / Azahar / Eden, and more).
The interface is available in **English and Spanish** (Settings > General > Language).

| System | Emulator | EmuCore extras |
|---|---|---|
| NES | `emulators/nes` | — |
| SNES | `emulators/snes9x` | — |
| Nintendo 64 | `emulators/project64` | — |
| GameCube / Wii | `emulators/dolphin` | custom textures, graphics mods, Riivolution, patches |
| Nintendo DS | `emulators/melonds` | — |
| Nintendo 3DS | `emulators/azahar` | custom textures, mods, texture dumping |
| Wii U | `emulators/cemu` | graphic pack manager and downloader |
| Switch | `emulators/eden` (+ `yuzu` as an alternative) | romfs / exefs / cheat mods |

## Architecture

Each emulator keeps its own source code and license (GPL, MIT, …) under `emulators/<id>/`.
They are built separately, and the launcher (`launcher/`, Python + Qt) starts them with the
settings you choose for each one. Merging every core into a single binary is not feasible
(different build systems, Qt/wx/SDL versions and licenses), so EmuCore ships **one `EmuCore.exe`**
plus the emulators side by side in one package.

Layout of an installation:

```
EmuCore/
├── EmuCore.exe
└── emulators/
    ├── dolphin/Dolphin.exe
    ├── cemu/Cemu.exe
    └── ...
```

The launcher looks for executables in `emulators/<id>/` (up to 3 levels deep) or uses the path
you set in *Settings*. User data (mods, textures, graphic packs) lives in `<emulator>/portable`
(Cemu), `<emulator>/user` (Azahar, Eden, Yuzu) or `%APPDATA%/EmuCore/data/<id>` (Dolphin, via `-u`).

## Build and package

`.github/workflows/build.yml` is the only workflow. It builds the launcher (a single `EmuCore.exe`)
and every emulator its own way (MSBuild, CMake, vcpkg, MSYS2…) in parallel jobs, and the final job
merges everything into **`EmuCore-Windows-x64.zip`**, published in the `nightly` release:

```
EmuCore.exe            <- unified interface
emulators/<id>/...     <- each emulator, separate but inside the same package
licenses/  BUILD-REPORT.txt
```

If an emulator fails to build, the ZIP is still produced and `BUILD-REPORT.txt` marks it as `FALTA` (missing).
GitHub's source ZIPs do not include submodules, so CI downloads them from the upstream repositories
(`scripts/ci/fetch-submodules.sh`). To publish a versioned release, push a `vX.Y.Z` tag.
Yuzu is kept as source only (its upstream repository was removed); Switch uses Eden.

## Development

```
cd launcher
pip install -r requirements.txt pytest
PYTHONPATH=. python -m emucore        # run
PYTHONPATH=. python -m pytest -q      # tests
```

## Licenses and games

Each emulator's code keeps its original license (see its folder). EmuCore ships no BIOS files, keys,
firmware or games; you must provide your own, obtained legally.
Azahar (the maintained successor of Citra) replaces Citra: Citra's `citra-emu` submodules no longer exist on GitHub.
