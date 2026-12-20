"""Traducciones mínimas (español -> inglés). El texto fuente de la interfaz está en español.

El idioma se elige en Configuración > General (auto / Español / English) y se aplica al reiniciar.
"""
from __future__ import annotations

import locale

LANGUAGES = {"auto": "Auto", "es": "Español", "en": "English"}

EN = {
    # --- ventana principal ---
    "Todos los sistemas": "All systems",
    "Buscar juego…": "Search games…",
    "Actualizar biblioteca": "Refresh library",
    "Configuración": "Settings",
    "Jugar": "Play",
    "Abrir juego…": "Open game…",
    "Keys y firmware": "Keys & firmware",
    "Agregar keys (prod.keys / title.keys)…": "Add keys (prod.keys / title.keys)…",
    "Instalar firmware (carpeta o .zip)…": "Install firmware (folder or .zip)…",
    "Keys instaladas: {k}": "Installed keys: {k}",
    "Keys: no instaladas": "Keys: not installed",
    "Firmware: {n} archivos instalados": "Firmware: {n} files installed",
    "Firmware: no instalado": "Firmware: not installed",
    "Archivo de keys": "Keys file",
    "Todos los archivos": "All files",
    "Instalado: {n}": "Installed: {n}",
    "¿El firmware está en una carpeta o en un .zip?": "Is the firmware in a folder or a .zip?",
    "Firmware": "Firmware",
    "Carpeta del firmware": "Firmware folder",
    "Archivos de firmware copiados: {n}": "Firmware files copied: {n}",
    "Valor por defecto: {d}": "Default value: {d}",
    "Emulación (CPU / núcleo)": "Emulation (CPU / core)",
    "Interfaz": "Interface",
    "Pantalla": "Display",
    "Audio (DSP)": "Audio (DSP)",
    "Analíticas": "Analytics",
    "Red": "Network",
    "Grabación": "Movie recording",
    "Depuración": "Debugging",
    "Gráficos": "Graphics",
    "Mejoras gráficas": "Graphics enhancements",
    "Hacks gráficos": "Graphics hacks",
    "Hardware gráfico": "Graphics hardware",
    "Estereoscopía": "Stereoscopy",
    "Logros": "Achievements",
    "Actualizaciones": "Updates",
    "Disposición de pantallas": "Screen layout",
    "Texturas y utilidades": "Textures & utilities",
    "Renderizador 3D": "3D renderer",
    "Renderizador 3D (OpenGL)": "3D renderer (OpenGL)",
    "Emulación": "Emulation",
    "Pulsa una tecla…": "Press a key…",
    "Teclado. Para mandos físicos usa la ventana de controles del emulador.": "Keyboard. For physical gamepads use the emulator's own controls window.",
    "Controles": "Controls",
    "Dolphin: abre la ventana nativa y usa el botón «Controladores» (GameCube / Wii Remote). Los perfiles se guardan en Config/GCPadNew.ini y WiimoteNew.ini, que puedes editar aquí.": "Dolphin: open the native window and use the «Controllers» button (GameCube / Wii Remote). Profiles are saved in Config/GCPadNew.ini and WiimoteNew.ini, which you can edit here.",
    "Cemu: Opciones → Configuración de entrada (soporta XInput, DirectInput, SDL y Wiimote).": "Cemu: Options → Input settings (XInput, DirectInput, SDL and Wiimote).",
    "Eden: Emulación → Configurar… → Controles (perfiles, mandos, giroscopio, teclado).": "Eden: Emulation → Configure… → Controls (profiles, controllers, gyro, keyboard).",
    "Yuzu: Emulación → Configurar… → Controles.": "Yuzu: Emulation → Configure… → Controls.",
    "Azahar: Emulación → Configurar… → Controles (también hotkeys y cámara).": "Azahar: Emulation → Configure… → Controls (also hotkeys and camera).",
    "melonDS: Config → Ajustes de entrada y hotkeys.": "melonDS: Config → Input and hotkeys settings.",
    "Snes9x: Opciones → Configuración → pestaña Controles.": "Snes9x: Options → Settings → Controls tab.",
    "Project64: Opciones → Configurar plugin de entrada (plugin de controles).": "Project64: Options → Configure input plugin.",
    "NES: teclado (SDL). Se guarda en nes-controls.ini junto al ejecutable.": "NES: keyboard (SDL). Saved in nes-controls.ini next to the executable.",
    "Buscar también dentro de las subcarpetas": "Also search inside subfolders",
    "Propiedades — {title}": "Properties — {title}",
    "Update": "Update",
    "DLC": "DLC",
    "Quitar de la lista": "Remove from list",
    "Jugar": "Play",
    "Agregar update o DLC…": "Add update or DLC…",
    "Propiedades (updates y DLC)…": "Properties (updates & DLC)…",
    "¿Qué quieres agregar a {title}?": "What do you want to add to {title}?",
    "Archivo…": "File…",
    "Carpeta…": "Folder…",
    "Update o DLC": "Update or DLC",
    "Carpeta con updates/DLC": "Folder with updates/DLC",
    "Agregados: {n}": "Added: {n}",
    "No corresponden a este juego o no se pudieron leer:": "Not for this game or unreadable:",
    "Buscar ajuste…": "Search setting…",
    "Abrir ventana de ajustes nativa": "Open native settings window",
    "Recargar": "Reload",
    "Sección": "Section",
    "Ajuste": "Setting",
    "Valor": "Value",
    "Todos los ajustes": "All settings",
    "{n} ajustes. Los valores se escriben en los archivos de configuración del emulador al guardar.": "{n} settings. Values are written to the emulator's own config files on save.",
    "Aún no hay archivo de configuración: se creará al guardar (o abre el emulador una vez).": "No config file yet: it will be created on save (or open the emulator once).",
    "Todos los juegos compatibles": "All supported games",
    "Formato de archivo no compatible: {name}": "Unsupported file format: {name}",
    "Leyendo juegos… {done}/{total}": "Reading games… {done}/{total}",
    "Juego": "Game",
    "Sistema": "System",
    "Emulador": "Emulator",
    "Añade tus carpetas de juegos en Configuración > General.": "Add your game folders in Settings > General.",
    "{n} de {total} juegos": "{n} of {total} games",
    "Iniciando {title}…": "Starting {title}…",
    # --- configuración ---
    "Configuración — EmuCore": "Settings — EmuCore",
    "Guardar": "Save",
    "Cancelar": "Cancel",
    "General": "General",
    "Idioma (se aplica al reiniciar)": "Language (applies on restart)",
    "Carpetas de juegos": "Game folders",
    "Carpeta de juegos": "Game folder",
    "Añadir carpeta…": "Add folder…",
    "Quitar": "Remove",
    "Emulador para {system}:": "Emulator for {system}:",
    "Ejecutable:": "Executable:",
    "Ejecutable del emulador": "Emulator executable",
    "No encontrado — indica la ruta": "Not found — set the path",
    "Abrir carpeta de datos": "Open data folder",
    "Abrir carpeta": "Open folder",
    # --- mods / paquetes gráficos ---
    "Tipo:": "Type:",
    "Mods y texturas": "Mods & textures",
    "Añadir archivo/ZIP…": "Add file/ZIP…",
    "Eliminar": "Delete",
    "Carpeta del mod/textura": "Mod/texture folder",
    "Archivo o ZIP": "File or ZIP",
    "Escribe primero un identificador de juego válido.": "Enter a valid game ID first.",
    "¿Eliminar {name}?": "Delete {name}?",
    "Paquetes gráficos": "Graphic packs",
    "Filtrar por nombre, ruta o Title ID…": "Filter by name, path or Title ID…",
    "Descargar paquetes gráficos": "Download graphic packs",
    "{n} paquetes gráficos encontrados.": "{n} graphic packs found.",
    "No hay paquetes gráficos. Usa «Descargar paquetes gráficos».": "No graphic packs yet. Use “Download graphic packs”.",
    "Paquetes gráficos actualizados ({tag}).": "Graphic packs updated ({tag}).",
    "No se pudo descargar: {err}": "Download failed: {err}",
    # --- lanzamiento ---
    "No se encontró el ejecutable de {name}. Compílalo en emulators/{id}/ o indica la ruta en Configuración.":
        "Could not find the executable for {name}. Build it into emulators/{id}/ or set its path in Settings.",
    "No se pudo iniciar {exe}: {err}": "Could not start {exe}: {err}",
    # --- catálogo: ajustes ---
    "Pantalla completa": "Fullscreen",
    "Argumentos extra (línea de comandos)": "Extra arguments (command line)",
    "Backend de video": "Video backend",
    "Cargar texturas personalizadas": "Load custom textures",
    "Cachear texturas en memoria": "Cache textures in memory",
    "Activar mods gráficos": "Enable graphics mods",
    # --- catálogo: mods ---
    "Texturas personalizadas": "Custom textures",
    "Mods gráficos": "Graphics mods",
    "Parches Riivolution": "Riivolution patches",
    "Parches / cheats (GameSettings)": "Patches / cheats (GameSettings)",
    "Texturas volcadas": "Dumped textures",
    "Mods (romfs / exefs)": "Mods (romfs / exefs)",
    "Mods (romfs / exefs / cheats)": "Mods (romfs / exefs / cheats)",
    "Cada juego usa su propia carpeta con el Game ID de 6 caracteres.":
        "Each game uses its own folder named after its 6-character Game ID.",
    "Cada mod es una carpeta con su metadata.json.": "Each mod is a folder containing its metadata.json.",
    "Archivos <GameID>.ini con parches, Action Replay o Gecko.": "<GameID>.ini files with patches, Action Replay or Gecko codes.",
    "Activa «Usar texturas personalizadas» en Emulación > Configurar > Mejoras.":
        "Enable “Use custom textures” in Emulation > Configure > Enhancements.",
    "Cada mod es una subcarpeta: load/<TitleID>/<NombreMod>/{romfs,exefs,cheats}.":
        "Each mod is a subfolder: load/<TitleID>/<ModName>/{romfs,exefs,cheats}.",
    "Game ID (p. ej. GALE01)": "Game ID (e.g. GALE01)",
    "Title ID (16 hex)": "Title ID (16 hex)",
    # --- catálogo: notas ---
    "Emulador NES en C puro (SDL). Sin mods ni texturas.": "Pure C NES emulator (SDL). No mods or textures.",
    "Los trucos (cheats) se administran desde el propio Snes9x.": "Cheats are managed from within Snes9x itself.",
    "Las texturas HD dependen del plugin de video (GLideN64) configurado en Project64.":
        "HD textures depend on the video plugin (GLideN64) configured in Project64.",
    "Azahar es el sucesor mantenido de Citra.": "Azahar is the maintained successor of Citra.",
}

_lang = "es"


def resolve(pref: str) -> str:
    if pref in ("es", "en"):
        return pref
    try:
        loc = (locale.getlocale()[0] or "").lower()
    except (ValueError, TypeError):
        loc = ""
    return "es" if loc.startswith("es") else "en"


def set_language(pref: str) -> str:
    global _lang
    _lang = resolve(pref)
    return _lang


def current() -> str:
    return _lang


def tr(text: str, **kw) -> str:
    out = EN.get(text, text) if _lang == "en" else text
    return out.format(**kw) if kw else out
