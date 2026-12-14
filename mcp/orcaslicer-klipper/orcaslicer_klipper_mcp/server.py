import json
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("orcaslicer-klipper")

DEFAULT_ORCA_EXE = os.environ.get(
    "ORCASLICER_EXE",
    r"C:\Program Files\OrcaSlicer\orca-slicer.exe",
)
DEFAULT_ORCA_DATADIR = os.environ.get(
    "ORCASLICER_DATADIR",
    os.path.expandvars(r"%APPDATA%\OrcaSlicer"),
)
DEFAULT_MOONRAKER_URL = os.environ.get("MOONRAKER_URL", "").strip()
MOONRAKER_API_KEY = os.environ.get("MOONRAKER_API_KEY", "").strip()


def _find_user_profile_dirs() -> list[Path]:
    user_root = Path(DEFAULT_ORCA_DATADIR) / "user"
    if not user_root.is_dir():
        return []
    dirs = [p for p in user_root.iterdir() if p.is_dir() and p.name != "default"]
    if (user_root / "default").is_dir():
        dirs.append(user_root / "default")
    return dirs


def _scan_profiles() -> dict[str, list[dict[str, Any]]]:
    result: dict[str, list[dict[str, Any]]] = {
        "machine": [],
        "process": [],
        "filament": [],
    }
    seen: set[tuple[str, str]] = set()
    for user_dir in _find_user_profile_dirs():
        for category in ("machine", "process", "filament"):
            cat_dir = user_dir / category
            if not cat_dir.is_dir():
                continue
            for json_file in sorted(cat_dir.glob("*.json")):
                try:
                    data = json.loads(json_file.read_text(encoding="utf-8"))
                except Exception:
                    continue
                name = data.get("name") or json_file.stem
                key = (category, name)
                if key in seen:
                    continue
                seen.add(key)
                entry: dict[str, Any] = {
                    "name": name,
                    "path": str(json_file),
                    "inherits": data.get("inherits", ""),
                }
                if category == "machine":
                    entry["print_host"] = data.get("print_host", "")
                    entry["gcode_flavor"] = data.get("gcode_flavor", "")
                elif category == "process":
                    entry["sparse_infill_density"] = data.get("sparse_infill_density", "")
                    entry["enable_support"] = data.get("enable_support", "")
                    entry["support_type"] = data.get("support_type", "")
                elif category == "filament":
                    entry["nozzle_temperature"] = data.get("nozzle_temperature", "")
                    entry["hot_plate_temp"] = data.get("hot_plate_temp", "")
                    entry["filament_vendor"] = data.get("filament_vendor", "")
                result[category].append(entry)
    return result


def _resolve_profile_path(category: str, name_or_path: str) -> Path:
    p = Path(name_or_path)
    if p.is_file():
        return p
    profiles = _scan_profiles().get(category, [])
    needle = name_or_path.strip().lower()
    for item in profiles:
        if item["name"].lower() == needle or Path(item["path"]).stem.lower() == needle:
            return Path(item["path"])
    for item in profiles:
        if needle in item["name"].lower():
            return Path(item["path"])
    available = [item["name"] for item in profiles]
    raise FileNotFoundError(
        f"No se encontró el perfil '{name_or_path}' en '{category}'. Disponibles: {available}"
    )


def _get_moonraker_url(explicit_url: str = "") -> str:
    url = (explicit_url or DEFAULT_MOONRAKER_URL).strip()
    if not url:
        for m in _scan_profiles().get("machine", []):
            host = (m.get("print_host") or "").strip()
            if host:
                url = host
                break
    if not url:
        raise ValueError(
            "No se encontró URL de Moonraker. Pasa moonraker_url o configura print_host en tu máquina de OrcaSlicer."
        )
    if not url.startswith(("http://", "https://")):
        url = "http://" + url
    return url.rstrip("/")


def _moonraker_headers() -> dict[str, str]:
    headers: dict[str, str] = {}
    if MOONRAKER_API_KEY:
        headers["X-Api-Key"] = MOONRAKER_API_KEY
    return headers


def _parse_gcode_stats(gcode_path: Path) -> dict[str, Any]:
    stats: dict[str, Any] = {}
    try:
        text = gcode_path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return stats
    patterns = {
        "estimated_time": r";\s*estimated printing time \(normal mode\)\s*=\s*(.+)",
        "filament_used_g": r";\s*total filament weight \[g\]\s*=\s*([0-9.]+)",
        "filament_used_mm": r";\s*total filament length \[mm\]\s*=\s*([0-9.]+)",
        "total_layers": r";\s*total layer number:\s*(\d+)",
    }
    for key, pat in patterns.items():
        m = re.search(pat, text)
        if m:
            stats[key] = m.group(1).strip()
    return stats


@mcp.tool()
def list_orcaslicer_profiles() -> dict[str, Any]:
    """List all user machine, process, and filament presets configured in OrcaSlicer."""
    return {
        "orca_exe": DEFAULT_ORCA_EXE,
        "orca_exists": Path(DEFAULT_ORCA_EXE).is_file(),
        "datadir": DEFAULT_ORCA_DATADIR,
        "profiles": _scan_profiles(),
    }


@mcp.tool()
def slice_model(
    input_path: str,
    machine_profile: str = "",
    process_profile: str = "",
    filament_profile: str = "",
    output_dir: str = "",
    output_name: str = "",
    overrides: dict[str, Any] | None = None,
    export_3mf: bool = True,
) -> dict[str, Any]:
    """
    Slice an STL or 3MF model using OrcaSlicer CLI with saved user presets.

    Args:
        input_path: Absolute path to the .stl or .3mf file to slice.
        machine_profile: User machine preset name or path (defaults to first detected user machine).
        process_profile: User process preset name or path (defaults to first detected user process).
        filament_profile: User filament preset name or path (defaults to first detected user filament).
        output_dir: Directory for output .gcode/.3mf (defaults to input file's directory).
        output_name: Base filename without extension (defaults to input filename stem).
        overrides: Optional dict of OrcaSlicer process overrides (e.g. {"wall_loops": "4", "sparse_infill_density": "30%", "sparse_infill_pattern": "gyroid"}).
        export_3mf: Also save a sliced .3mf project file ready to inspect in OrcaSlicer.
    """
    src = Path(input_path)
    if not src.is_file():
        return {"status": "error", "error": f"Archivo no encontrado: {input_path}"}

    scanned = _scan_profiles()
    if not machine_profile:
        if not scanned["machine"]:
            return {"status": "error", "error": "No se encontraron perfiles de máquina en OrcaSlicer."}
        machine_profile = scanned["machine"][0]["name"]
    if not process_profile:
        if not scanned["process"]:
            return {"status": "error", "error": "No se encontraron perfiles de proceso en OrcaSlicer."}
        process_profile = scanned["process"][0]["name"]
    if not filament_profile:
        if not scanned["filament"]:
            return {"status": "error", "error": "No se encontraron perfiles de filamento en OrcaSlicer."}
        filament_profile = scanned["filament"][0]["name"]

    machine_path = _resolve_profile_path("machine", machine_profile)
    process_path = _resolve_profile_path("process", process_profile)
    filament_path = _resolve_profile_path("filament", filament_profile)

    out_dir = Path(output_dir) if output_dir else src.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = output_name or src.stem

    tmp_dir = Path(tempfile.mkdtemp(prefix="orca_mcp_"))
    tmp_override_file: Path | None = None
    try:
        effective_process = process_path
        if overrides:
            proc_data = json.loads(process_path.read_text(encoding="utf-8"))
            for k, v in overrides.items():
                proc_data[k] = str(v) if not isinstance(v, (list, dict)) else v
            override_name = f"{process_path.stem}_mcp_{tmp_dir.name}"
            proc_data["name"] = override_name
            proc_data["print_settings_id"] = override_name
            # Place temporarily inside OrcaSlicer's user/process dir so CLI loads it in the preset bundle
            tmp_override_file = process_path.parent / f"{override_name}.json"
            tmp_override_file.write_text(json.dumps(proc_data, indent=2), encoding="utf-8")
            effective_process = tmp_override_file

        tmp_3mf_name = f"{stem}.3mf"
        tmp_3mf = tmp_dir / tmp_3mf_name
        cmd = [
            DEFAULT_ORCA_EXE,
            "--datadir",
            DEFAULT_ORCA_DATADIR,
            "--slice",
            "0",
            "--load-settings",
            f"{machine_path};{effective_process}",
            "--load-filaments",
            str(filament_path),
            "--outputdir",
            str(tmp_dir),
        ]
        if export_3mf:
            cmd.extend(["--export-3mf", tmp_3mf_name])
        cmd.append(str(src))

        proc = subprocess.run(
            cmd,
            cwd=DEFAULT_ORCA_DATADIR,
            capture_output=True,
            text=True,
            timeout=300,
        )

        gcode_out = out_dir / f"{stem}.gcode"
        gcode_found = False

        direct_gcodes = list(tmp_dir.glob("*.gcode"))
        if direct_gcodes:
            shutil.copy2(direct_gcodes[0], gcode_out)
            gcode_found = True
        elif tmp_3mf.is_file():
            with zipfile.ZipFile(tmp_3mf, "r") as zf:
                plate_gcodes = [n for n in zf.namelist() if n.endswith(".gcode")]
                if plate_gcodes:
                    gcode_out.write_bytes(zf.read(plate_gcodes[0]))
                    gcode_found = True

        threemf_out: Path | None = None
        if export_3mf and tmp_3mf.is_file():
            threemf_out = out_dir / f"{stem}.3mf"
            shutil.copy2(tmp_3mf, threemf_out)

        if not gcode_found:
            return {
                "status": "error",
                "returncode": proc.returncode,
                "stdout": proc.stdout[-1500:],
                "stderr": proc.stderr[-1500:],
                "error": "OrcaSlicer no generó un archivo .gcode.",
            }

        stats = _parse_gcode_stats(gcode_out)
        return {
            "status": "ok",
            "returncode": proc.returncode,
            "gcode_path": str(gcode_out),
            "gcode_size_bytes": gcode_out.stat().st_size,
            "threemf_path": str(threemf_out) if threemf_out else None,
            "profiles_used": {
                "machine": machine_path.stem,
                "process": process_path.stem,
                "filament": filament_path.stem,
                "overrides": overrides or {},
            },
            "stats": stats,
        }
    finally:
        if tmp_override_file and tmp_override_file.exists():
            try:
                tmp_override_file.unlink()
            except Exception:
                pass
        shutil.rmtree(tmp_dir, ignore_errors=True)


@mcp.tool()
def open_in_orcaslicer(file_path: str) -> dict[str, Any]:
    """Open an STL, 3MF, or G-code file directly in the OrcaSlicer desktop GUI."""
    target = Path(file_path)
    if not target.is_file():
        return {"status": "error", "error": f"Archivo no encontrado: {file_path}"}
    subprocess.Popen([DEFAULT_ORCA_EXE, str(target)], cwd=DEFAULT_ORCA_DATADIR)
    return {"status": "ok", "opened": str(target)}


@mcp.tool()
def printer_status(moonraker_url: str = "") -> dict[str, Any]:
    """Query live Klipper/Moonraker (Mainsail) printer state, temperatures, and print progress."""
    base = _get_moonraker_url(moonraker_url)
    with httpx.Client(timeout=10.0, headers=_moonraker_headers()) as client:
        info = client.get(f"{base}/server/info").json().get("result", {})
        query = client.get(
            f"{base}/printer/objects/query",
            params={
                "print_stats": "",
                "extruder": "temperature,target",
                "heater_bed": "temperature,target",
                "display_status": "progress,message",
            },
        ).json().get("result", {}).get("status", {})
    return {
        "status": "ok",
        "moonraker_url": base,
        "klippy_connected": info.get("klippy_connected"),
        "klippy_state": info.get("klippy_state"),
        "print_stats": query.get("print_stats", {}),
        "extruder": query.get("extruder", {}),
        "heater_bed": query.get("heater_bed", {}),
        "display_status": query.get("display_status", {}),
    }


@mcp.tool()
def list_printer_files(moonraker_url: str = "", limit: int = 20) -> dict[str, Any]:
    """List G-code files stored on Klipper/Moonraker (Mainsail)."""
    base = _get_moonraker_url(moonraker_url)
    with httpx.Client(timeout=10.0, headers=_moonraker_headers()) as client:
        resp = client.get(f"{base}/server/files/list", params={"root": "gcodes"})
        resp.raise_for_status()
        files = resp.json().get("result", [])
    files_sorted = sorted(files, key=lambda x: x.get("modified", 0), reverse=True)[:limit]
    return {"status": "ok", "moonraker_url": base, "count": len(files_sorted), "files": files_sorted}


@mcp.tool()
def upload_gcode(
    gcode_path: str,
    remote_name: str = "",
    start_print: bool = False,
    moonraker_url: str = "",
) -> dict[str, Any]:
    """
    Upload a .gcode file to Klipper/Moonraker (Mainsail).

    Args:
        gcode_path: Local path to the .gcode file.
        remote_name: Optional filename on the printer (defaults to local filename).
        start_print: If True, immediately starts printing after upload (default: False for safety).
        moonraker_url: Optional override for Moonraker base URL.
    """
    src = Path(gcode_path)
    if not src.is_file():
        return {"status": "error", "error": f"Archivo no encontrado: {gcode_path}"}
    base = _get_moonraker_url(moonraker_url)
    filename = remote_name or src.name
    with httpx.Client(timeout=60.0, headers=_moonraker_headers()) as client:
        with src.open("rb") as fh:
            data = {"root": "gcodes"}
            if start_print:
                data["print"] = "true"
            resp = client.post(
                f"{base}/server/files/upload",
                data=data,
                files={"file": (filename, fh, "application/octet-stream")},
            )
            resp.raise_for_status()
            payload = resp.json()
    return {
        "status": "ok",
        "moonraker_url": base,
        "uploaded_as": filename,
        "started": start_print,
        "response": payload,
    }


@mcp.tool()
def printer_job_control(
    action: str,
    filename: str = "",
    moonraker_url: str = "",
) -> dict[str, Any]:
    """
    Control print jobs on Klipper/Moonraker: action must be one of 'start', 'pause', 'resume', 'cancel'.
    """
    act = action.strip().lower()
    if act not in ("start", "pause", "resume", "cancel"):
        return {"status": "error", "error": "action debe ser 'start', 'pause', 'resume' o 'cancel'."}
    base = _get_moonraker_url(moonraker_url)
    with httpx.Client(timeout=15.0, headers=_moonraker_headers()) as client:
        if act == "start":
            if not filename:
                return {"status": "error", "error": "Se requiere 'filename' para action='start'."}
            resp = client.post(f"{base}/printer/print/start", params={"filename": filename})
        else:
            resp = client.post(f"{base}/printer/print/{act}")
        resp.raise_for_status()
        payload = resp.json()
    return {"status": "ok", "action": act, "filename": filename or None, "response": payload}


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
