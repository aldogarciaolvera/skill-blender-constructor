# blender-constructor

**Skill para agentes de IA (Antigravity / MCP)** especializada en diseñar, crear desde cero, editar, unir y modificar objetos 3D en **Blender** con precisión geométrica mediante la API de Python (`bpy` y `bmesh`).

Garantiza unidades reales, escala aplicada (`1.0`), normales consistentes, geometría limpia (*manifold*) y ofrece exportación guiada al finalizar cada operación.

---

## Características principales

- **Tres modos de operación:**
  - **Modo A — Diseño desde cero:** modelado paramétrico/procedimental con unidades reales, medidas exactas, tolerancias y flujo no destructivo (`Mirror`, `Solidify`, `Bevel`, `Subdivision`, `bmesh`, `from_pydata()`).
  - **Modo B — Edición de archivo único:** modificación, ajuste o reparación a partir de la ruta de un archivo 3D existente.
  - **Modo C — Unión o ensamblaje múltiple:** combinación de varias piezas eligiendo la técnica adecuada según el uso final (`Boolean > Union`, `Join`, `Merge by Distance` o `Parent` con *Empty*).
- **Saneamiento geométrico obligatorio:**
  - Aplicación de transformaciones y escala (`Ctrl+A > Scale` / `bpy.ops.object.transform_apply()`).
  - Recálculo de normales hacia afuera (`Shift+N`).
  - Limpieza de vértices duplicados, caras internas y bordes *non-manifold*.
  - Manejo preventivo de fallos booleanos (desplazamiento mínimo para caras coplanares y selección de solucionador *Fast* / *Exact*).
- **Entrega dual:** script Python (`bpy` / `bmesh`) completo y comentado + resumen de pasos equivalentes en la interfaz gráfica de Blender.
- **Exportación guiada:** al terminar cada tarea ofrece exportar según el destino (impresión 3D, web/AR, motores de juego o proyecto editable).
- **Reglas de calidad estrictas:** bloquea y solicita datos faltantes (rutas, medidas o unidades), gestiona explícitamente los modos `OBJECT`/`EDIT`, llama a `ensure_lookup_table()` en `bmesh` y usa cadenas raw (`r"..."`) para rutas en Windows.

---

## Estructura del repositorio

```text
blender-constructor/
├── SKILL.md       # Definición principal de la skill (frontmatter YAML + flujo operativo)
├── README.md      # Documentación general, instalación, uso y conexión MCP
├── CHANGELOG.md   # Historial de cambios (Keep a Changelog)
├── VERSION        # Versión actual (SemVer)
├── LICENSE        # Licencia MIT
└── .gitignore
```

---

## Requisitos previos

- **Blender** instalado (recomendado **Blender 5.1+** si vas a conectarlo mediante el servidor oficial **Blender Lab MCP Server**).
- *(Opcional, para ejecución directa vía MCP)* **`uv` / `uvx`** instalado en el sistema y la extensión oficial de [Blender Lab MCP Server](https://www.blender.org/lab/mcp-server/).

---

## Instalación de la Skill

### Opción 1: Instalación global en Antigravity (recomendada)

Copia esta carpeta dentro del directorio global de skills para que esté disponible en todos tus proyectos:

**Windows (PowerShell):**

```powershell
Copy-Item -Recurse -Force "." "$env:USERPROFILE\.gemini\config\skills\blender-constructor"
```

**macOS / Linux:**

```bash
mkdir -p ~/.gemini/config/skills
cp -r . ~/.gemini/config/skills/blender-constructor
```

### Opción 2: Instalación a nivel de proyecto (workspace)

Copia esta carpeta en `.agents/skills/blender-constructor/` dentro de la raíz del repositorio donde quieras usarla:

```powershell
Copy-Item -Recurse -Force "." "<ruta-de-tu-proyecto>\.agents\skills\blender-constructor"
```

---

## Conexión opcional con Blender Lab MCP Server

Si deseas que el agente se conecte directamente a una sesión abierta de Blender:

1. **Instala la extensión oficial en Blender (5.1+):**
   - Abre https://www.blender.org/lab/mcp-server/ en tu navegador (o agrega el repositorio de extensiones `https://lab.blender.org/` desde **Edit → Preferences → Get Extensions**).
   - Instala y activa la extensión **MCP** (Maintainer: *Blender Lab*, versión `1.0.3`+).
2. **Activa e inicia el servidor en Blender:**
   - Ve a **Edit → Preferences → Add-ons**, busca `mcp` y activa la extensión.
   - Verifica el **Host** (`localhost`) y el **Puerto** (`9876`), marca **Auto Start** si deseas que arranque automáticamente y confirma que muestre **Server is running**.
3. **Clona el repositorio oficial del servidor MCP:**
   ```powershell
   git clone --branch v1.0.3 --depth 1 https://projects.blender.org/lab/blender_mcp.git "$env:USERPROFILE\blender_mcp"
   ```
   *(Si en Windows aparece un error de certificado `SEC_E_UNTRUSTED_ROOT`, usa `git -c http.sslBackend=openssl clone ...`).*
4. **Registra el servidor en Antigravity (`~/.gemini/config/mcp_config.json`):**
   ```json
   {
     "mcpServers": {
       "blender": {
         "command": "uv",
         "args": [
           "--directory",
           "C:\\Users\\<Usuario>\\blender_mcp\\mcp",
           "run",
           "blender-mcp"
         ]
       }
     }
   }
   ```
   *(En Windows se recomienda usar la ruta completa a `uv.exe`, por ejemplo `C:\\Users\\<Usuario>\\.local\\bin\\uv.exe`).*
   - Recarga los servidores MCP desde **Opciones adicionales (`...`) → MCP Servers**.

> **Advertencia de seguridad:** El MCP de Blender ejecuta código Python (`bpy`) directamente dentro de tu instancia de Blender sin sandbox. Úsalo únicamente con archivos y entornos de confianza.

---

## Uso

### Gatillos de activación

La skill se activa automáticamente cuando pides modelado, edición o unión de archivos 3D en Blender, o de forma explícita invocando:

- `@blender-constructor` o `/blender-constructor`
- `@blender-precision-architect` o `/blender-precision-architect`

### Ejemplos de prompts

**Modo A — Diseño desde cero:**
```text
@blender-constructor Crea un soporte de pared para auriculares en milímetros:
base de 80x40x6 mm con 2 perforaciones de 4.2 mm para tornillos M4 separadas 50 mm,
brazo curvo de 60 mm de largo con borde frontal de 8 mm y radio de redondeo de 2 mm.
Uso final: impresión 3D FDM.
```

**Modo B — Edición de archivo único:**
```text
@blender-constructor Edita el archivo C:\modelos\carcasa.stl para agregar un chaflán
de 1.5 mm en la arista superior, verificar que sea manifold y mantener escala en mm.
```

**Modo C — Unión / ensamblaje múltiple:**
```text
@blender-constructor Une los archivos C:\piezas\base.stl y C:\piezas\tapa.stl
alineando la tapa centrada sobre la cara superior de la base con una fusión sólida
(Boolean Union) lista para impresión 3D.
```

---

## Formatos soportados

| Formato | Uso recomendado |
| :--- | :--- |
| `.stl` / `.ply` | Impresión 3D y prototipado físico (malla *manifold*) |
| `.glb` / `.gltf` | Web, Godot, Three.js y visualización AR |
| `.fbx` | Motores de juego (Unity, Unreal Engine) y herramientas DCC |
| `.obj` | Intercambio universal de geometría |
| `.blend` | Proyecto nativo editable con modificadores y escena intacta |

---

## Versionado y Changelog

Este proyecto utiliza [Semantic Versioning](https://semver.org/) y registra sus cambios en [CHANGELOG.md](./CHANGELOG.md). La versión actual se encuentra en [VERSION](./VERSION).

## Licencia

Distribuido bajo la licencia **MIT**. Consulta [LICENSE](./LICENSE) para más detalles.
