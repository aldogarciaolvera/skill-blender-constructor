# Changelog

Todos los cambios relevantes de este proyecto se documentarán en este archivo.

El formato está basado en Keep a Changelog y el proyecto utiliza Semantic Versioning.

## [0.1.0] - 2026-12-13

### Added

- Servidor MCP local `orcaslicer-klipper` en `mcp/orcaslicer-klipper/` (OrcaSlicer CLI con detección dinámica de perfiles + API REST de Klipper/Moonraker/Mainsail).
- Script de instalación automática `scripts/setup.ps1` para Windows: crea `Documentos/3D` (compatible con OneDrive), instala la skill globalmente y prepara el entorno `uv` de `orcaslicer-klipper`.
- Paso 6 en `SKILL.md` para el pipeline directo **Blender → OrcaSlicer → Impresión (Klipper/Mainsail)** con regla de confirmación de seguridad antes de iniciar impresiones.
- Convención estándar de exportación en `Documentos/3D` (archivo suelto para 1 modelo; subcarpeta con nombre del proyecto para múltiples piezas/archivos).
- Documentación completa en `README.md` de ambos servidores MCP (`blender` y `orcaslicer-klipper`) y de los detalles de CLI de OrcaSlicer en Windows.

## [0.0.1] - 2026-12-13

### Added

- Inicialización del proyecto.
- Creación de `SKILL.md` (`blender-constructor` / Blender Precision Architect) con flujos de diseño desde cero, edición, unión de piezas, saneamiento geométrico, ejecución directa vía MCP de Blender y exportación guiada.
- Documentación inicial en `README.md` y guía de conexión con Blender Lab MCP Server `v1.0.3`.
