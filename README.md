# blender-constructor

**Skill para agentes de IA (Antigravity / MCP)** especializada en diseñar, crear desde cero, editar, unir y modificar objetos 3D en **Blender** con precisión geométrica (`bpy` / `bmesh`), exportar de forma organizada en **`Documentos/3D`** y conectar directamente con **OrcaSlicer** y **Klipper/Mainsail (Moonraker)** para laminar y mandar a imprimir.

---

## Flujo completo (End-to-End)

```text
1. Blender (MCP blender)
   • Crear, modificar, editar o unir piezas (malla 100% manifold)
        │
        ▼
2. Recomendaciones de impresión + Exportación en Documentos/3D (solo .stl)
   • Sugiere orientación, material, paredes, relleno y soportes
   • 1 archivo .stl → suelto en la raíz Documentos/3D/
   • Varios .stl (multiparte) → subcarpeta Documentos/3D/<Proyecto>/
        │
        ▼
3. Apertura en OrcaSlicer (MCP orcaslicer-klipper)
   • Abre el .stl en OrcaSlicer sin ensuciar Documentos/3D con .gcode/.3mf
   • Tú decides si lo laminas y mandas desde OrcaSlicer o si lo sube el agente
        │
        ▼
4. Laminado y envío por el agente (solo si tú lo indicas)
   • Lamina en directorio temporal (%TEMP%) con los parámetros aprobados
   • Verifica estado de Klipper/Mainsail y sube/inicia solo tras tu confirmación
```

---

## Características principales

- **Tres modos de operación en Blender:**
  - **Modo A — Diseño desde cero:** modelado paramétrico/procedimental con unidades reales (mm), medidas exactas, tolerancias y flujo no destructivo (`Mirror`, `Solidify`, `Bevel`, `Subdivision`, `bmesh`, `from_pydata()`).
  - **Modo B — Edición de archivo único:** modificación, ajuste o reparación a partir de la ruta de un archivo 3D existente.
  - **Modo C — Unión o ensamblaje múltiple:** combinación de varias piezas eligiendo la técnica adecuada (`Boolean > Union`, reconstrucción paramétrica limpia cuando una malla externa tiene defectos *non-manifold*, `Join`, `Merge by Distance` o `Parent`).
- **Saneamiento geométrico obligatorio:** escala aplicada (`1.0`), normales hacia afuera (`Shift+N`), limpieza *manifold* (`0` bordes abiertos) y verificación visual con capturas del viewport.
- **Organización automática en `Documentos/3D`:**
  - **1 solo modelo:** se guarda suelto directamente en `Documentos/3D/` (ej. `Documentos/3D/MiPieza.stl`).
  - **Más de 1 modelo / proyecto en varias partes** (o múltiples archivos `.stl`/`.3mf`/`.gcode`): crea automáticamente una carpeta con el nombre del proyecto (`Documentos/3D/<NombreDelProyecto>/`).
- **Pipeline directo a OrcaSlicer y Klipper/Mainsail:** incluye el servidor MCP `orcaslicer-klipper` listo para laminar con tus perfiles reales de OrcaSlicer, abrir el `.3mf` en la GUI o subir el `.gcode` directo a Moonraker/Mainsail.

---

## Estructura del repositorio

```text
blender-constructor/
├── SKILL.md                                           # Definición principal de la skill
├── README.md                                          # Documentación completa (Skill + Blender MCP + OrcaSlicer MCP)
├── CHANGELOG.md                                       # Historial de cambios (Keep a Changelog)
├── VERSION                                            # Versión actual (SemVer)
├── LICENSE                                            # Licencia MIT
├── scripts/
│   └── setup.ps1                                      # Instalador automático Windows (crea Documentos/3D, instala skill y MCP Orca)
└── mcp/
    └── orcaslicer-klipper/                            # Servidor MCP local OrcaSlicer CLI + Klipper/Moonraker
        ├── pyproject.toml
        └── orcaslicer_klipper_mcp/
            ├── __init__.py
            └── server.py
```

---

## Requisitos previos

- **Blender 5.1+** (probado en Blender 5.3) para usar el servidor oficial **Blender Lab MCP Server**.
- **`uv` / `uvx`** instalado en el sistema (gestor de entornos Python).
- *(Opcional, para laminado e impresión directa)* **OrcaSlicer** instalado (en Windows: `C:\Program Files\OrcaSlicer\orca-slicer.exe`) y una impresora con **Klipper + Moonraker (Mainsail / Fluidd)**.

---

## Instalación rápida (Windows — Recomendada)

Ejecuta el script incluido desde la raíz del repositorio en PowerShell:

```powershell
.\scripts\setup.ps1
```

Este script realiza automáticamente:
1. Detecta tu carpeta real de **Documentos** (incluyendo OneDrive, p. ej. `C:\Users\<Usuario>\OneDrive\Documents`) y crea **`Documentos\3D`** si no existe.
2. Instala la skill globalmente en `%USERPROFILE%\.gemini\config\skills\blender-constructor\`.
3. Copia el servidor MCP `orcaslicer-klipper` a `%USERPROFILE%\orcaslicer_klipper_mcp\` y prepara su entorno virtual con `uv sync`.

### Instalación manual (macOS / Linux / por workspace)

- **Global:**
  ```bash
  mkdir -p ~/Documents/3D ~/.gemini/config/skills/blender-constructor
  cp SKILL.md README.md CHANGELOG.md VERSION LICENSE ~/.gemini/config/skills/blender-constructor/
  ```
- **Por proyecto (workspace):** copia la carpeta de la skill a `.agents/skills/blender-constructor/` en la raíz de tu proyecto.

---

## Parte 1: Conexión con Blender Lab MCP Server (Guía verificada)

Proceso completo probado en Windows (Blender 5.3 + `uv`) para descargar, compilar y conectar el **Blender Lab MCP Server** oficial con Antigravity:

### 1. Instalar y activar la extensión oficial en Blender
1. Abre **Blender 5.1+**.
2. Abre https://www.blender.org/lab/mcp-server/ en tu navegador (o agrega el repositorio de extensiones `https://lab.blender.org/` en **Edit → Preferences → Get Extensions**).
   - **Arrastrar y soltar:** arrastra el enlace de la extensión sobre Blender *(primera vez agrega el repositorio, segunda instala la extensión)*, o instálala desde disco con **Install from Disk...**.
3. En **Edit → Preferences → Add-ons**, busca `mcp` y activa **MCP** (*Maintainer: Blender Lab*, versión `1.0.3`+).
4. Expande sus preferencias y verifica:
   - **Host:** `localhost` · **Port:** `9876` · **Auto Start:** activado · Estado: **Server is running**.

### 2. Clonar el servidor MCP oficial (`v1.0.3`)
```powershell
git -c http.sslBackend=openssl clone --branch v1.0.3 --depth 1 https://projects.blender.org/lab/blender_mcp.git "$env:USERPROFILE\blender_mcp"
```
> **Nota para Windows:** `-c http.sslBackend=openssl` evita el error `SEC_E_UNTRUSTED_ROOT` del backend Schannel de Git en Windows manteniendo la verificación TLS completa.

### 3. Preparar y verificar el entorno virtual con `uv`
```powershell
uv --directory "$env:USERPROFILE\blender_mcp\mcp" run blender-mcp --help
```

---

## Parte 2: Servidor MCP de OrcaSlicer + Klipper/Mainsail (`orcaslicer-klipper`)

Este repositorio incluye el servidor MCP personalizado en [mcp/orcaslicer-klipper/](./mcp/orcaslicer-klipper/) que integra el **CLI oficial de OrcaSlicer** con la **API REST de Moonraker (Klipper/Mainsail)** sin necesidad de builds experimentales de OrcaSlicer.

### Cómo funciona y detalles clave resueltos
- **Descubrimiento dinámico de perfiles:** escanea en vivo `%APPDATA%\OrcaSlicer\user\*` en cada llamada, por lo que cualquier máquina, proceso o filamento nuevo que guardes en OrcaSlicer aparece al instante.
- **Resolución de perfiles heredados en Windows CLI:** ejecuta `orca-slicer.exe` pasando `--datadir "%APPDATA%\OrcaSlicer"` y `cwd` en ese directorio para que resuelva correctamente las herencias de perfiles de sistema (`inherits`).
- **Sobreescritura de parámetros (`overrides`):** cuando se pasan ajustes temporales (p. ej. `wall_loops: "4"`, `sparse_infill_density: "30%"`, `sparse_infill_pattern: "gyroid"`), crea un preset JSON temporal dentro de `user/<id>/process/` para que OrcaSlicer CLI lo cargue en su bundle de presets y lo elimina automáticamente al terminar.
- **Exportación `.3mf` y `.gcode`:** pasa `--export-3mf` como nombre relativo (ya que OrcaSlicer antepone `--outputdir`), extrae el `.gcode` generado y parsea tiempo estimado, capas y gramos de filamento.
- **Integración Moonraker/Mainsail:** lee automáticamente el `print_host` de tu perfil de máquina en OrcaSlicer (o la variable de entorno `MOONRAKER_URL`, y opcionalmente `MOONRAKER_API_KEY`).

### Herramientas MCP expuestas por `orcaslicer-klipper`

| Herramienta | Descripción |
| :--- | :--- |
| `list_orcaslicer_profiles` | Lista perfiles de usuario (`machine`, `process`, `filament`), temperaturas y `print_host`. |
| `slice_model` | Lamina un `.stl`/`.3mf` con tus perfiles y `overrides` opcionales; genera `.gcode` + `.3mf` con estadísticas. |
| `open_in_orcaslicer` | Abre un `.stl`, `.3mf` o `.gcode` directamente en la ventana GUI de OrcaSlicer. |
| `printer_status` | Consulta en vivo Klipper/Moonraker: estado (`ready`/`printing`/`standby`), temperaturas de boquilla/cama y progreso. |
| `list_printer_files` | Lista los archivos `.gcode` almacenados en Mainsail (`gcodes/`). |
| `upload_gcode` | Sube un `.gcode` a Mainsail (`start_print=False` por defecto por seguridad). |
| `printer_job_control` | Controla trabajos en Klipper (`start`, `pause`, `resume`, `cancel`). |

### Preparación manual (si no usaste `scripts/setup.ps1`)
```powershell
Copy-Item -Recurse -Force ".\mcp\orcaslicer-klipper" "$env:USERPROFILE\orcaslicer_klipper_mcp"
uv --directory "$env:USERPROFILE\orcaslicer_klipper_mcp" sync
```

---

## Configuración combinada en Antigravity (`mcp_config.json`)

Agrega ambos servidores en `~/.gemini/config/mcp_config.json` (Windows: `C:\Users\<Usuario>\.gemini\config\mcp_config.json`):

```json
{
  "mcpServers": {
    "blender": {
      "command": "C:\\Users\\<Usuario>\\.local\\bin\\uv.exe",
      "args": [
        "--directory",
        "C:\\Users\\<Usuario>\\blender_mcp\\mcp",
        "run",
        "blender-mcp"
      ]
    },
    "orcaslicer-klipper": {
      "command": "C:\\Users\\<Usuario>\\.local\\bin\\uv.exe",
      "args": [
        "--directory",
        "C:\\Users\\<Usuario>\\orcaslicer_klipper_mcp",
        "run",
        "orcaslicer-klipper-mcp"
      ]
    }
  }
}
```

> **Variables de entorno opcionales para `orcaslicer-klipper`** (dentro de `"env": { ... }` si usas rutas o puertos personalizados):
> - `ORCASLICER_EXE`: ruta al binario de OrcaSlicer (por defecto `C:\Program Files\OrcaSlicer\orca-slicer.exe`).
> - `ORCASLICER_DATADIR`: ruta de datos de OrcaSlicer (por defecto `%APPDATA%\OrcaSlicer`).
> - `MOONRAKER_URL`: URL de Mainsail/Moonraker (si no se define, se toma de `print_host` en tu máquina de OrcaSlicer).
> - `MOONRAKER_API_KEY`: API key si tu Moonraker requiere autenticación.

Luego recarga los servidores MCP en Antigravity desde **Opciones adicionales (`...`) → MCP Servers**.

> **Advertencia de seguridad:** El MCP de Blender ejecuta Python (`bpy`) sin sandbox dentro de Blender, y `orcaslicer-klipper` puede controlar tu impresora 3D. Úsalos solo en entornos de confianza y confirma siempre visualmente que la cama esté libre antes de iniciar una impresión remota.

---

## Convención de exportación (`Documentos/3D`)

`Documentos/3D` se mantiene limpia **únicamente con archivos `.stl`** (no se generan `.gcode` ni `.3mf` dentro de esta carpeta; cuando el agente sube un `.gcode` a Mainsail a petición tuya, usa un directorio temporal):

- **1 solo archivo `.stl`:** se guarda suelto en la raíz `Documentos/3D/`
  - Ejemplo: `C:\Users\<Usuario>\OneDrive\Documents\3D\Satsana_CRTouch_DirectDrive_PrintReady.stl`
- **Más de 1 archivo `.stl` (proyecto multiparte):** se crea una subcarpeta con el nombre del proyecto conteniendo solo sus `.stl`:
  - Ejemplo: `C:\Users\<Usuario>\OneDrive\Documents\3D\Soporte_Modular\`

---

## Uso y ejemplos de prompts

### Gatillos de activación
- `@blender-constructor` / `/blender-constructor`
- `@blender-precision-architect` / `/blender-precision-architect`
- O cualquier petición de modelado/edición/unión en Blender o flujo hacia OrcaSlicer.

### Ejemplos
- **Diseño desde cero:**
  > `@blender-constructor Crea un soporte de pared en mm (80x40x6 mm, 2 barrenos M4 de 4.2 mm separados 50 mm) para impresión 3D y expórtalo a STL.`
- **Unión de piezas + laminado directo:**
  > `@blender-constructor Une base.stl y adaptador.stl en una sola pieza manifold, oriéntala para la cama, expórtala y lamínala en OrcaSlicer con PETG_Negro_Sunlu, 4 paredes y 30% Gyroid.`

---

## Formatos soportados

| Formato | Uso recomendado |
| :--- | :--- |
| `.stl` / `.ply` | Impresión 3D y prototipado físico (malla *manifold*) |
| `.3mf` / `.gcode` | Proyecto y laminado para OrcaSlicer y Klipper/Mainsail |
| `.glb` / `.gltf` | Web, Godot, Three.js y visualización AR |
| `.fbx` | Motores de juego (Unity, Unreal Engine) y herramientas DCC |
| `.obj` | Intercambio universal de geometría |
| `.blend` | Proyecto nativo editable con modificadores y escena intacta |

---

## Versionado y Licencia

Este proyecto utiliza [Semantic Versioning](https://semver.org/) ([CHANGELOG.md](./CHANGELOG.md), [VERSION](./VERSION)) y está distribuido bajo licencia **MIT** ([LICENSE](./LICENSE)).
