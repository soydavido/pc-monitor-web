import re
import platform
import psutil
import requests
from datetime import datetime
from typing import Optional, Dict, Any

LHM_URL = "http://localhost:8085/data.json"

# Warm up psutil so first reading is not 0.0
psutil.cpu_percent(interval=None)
psutil.cpu_percent(percpu=True)


def _parse_value(value_str: str) -> Optional[float]:
    """Parse LHM value strings like '65,3 °C' or '45.2 %' to float."""
    if not value_str or value_str.strip() in ("-", ""):
        return None
    try:
        token = value_str.strip().split()[0]
        return float(token.replace(",", "."))
    except (ValueError, IndexError):
        return None


def _traverse(node: dict, hw_type: str, result: dict) -> None:
    """Recursively walk LHM JSON tree and extract sensor values."""
    text: str = node.get("Text", "")
    value_str: str = node.get("Value", "-")
    image: str = node.get("ImageURL", "").lower()
    children: list = node.get("Children", [])

    if "cpu" in image:
        if hw_type != "cpu":
            result.setdefault("cpu_name", text)
        hw_type = "cpu"
    elif any(k in image for k in ("gpu", "nvidia", "amd-r")):
        if hw_type != "gpu":
            result.setdefault("gpu_name", text)
        hw_type = "gpu"

    val = _parse_value(value_str)
    if val is not None:
        t = text.lower()
        v = value_str.lower()

        if hw_type == "cpu":
            if "°c" in v or "temperature" in t:
                if "package" in t or t == "cpu":
                    result.setdefault("cpu_temp", val)

                # Hybrid Intel: "P-Core #N" and "E-Core #N" — check BEFORE generic "core #N"
                elif re.search(r'\bp.?core\s*#\d+', t):
                    m = re.search(r'#(\d+)', t)
                    if m:
                        result.setdefault("p_core_temps", {})[int(m.group(1))] = val

                elif re.search(r'\be.?core\s*#\d+', t):
                    m = re.search(r'#(\d+)', t)
                    if m:
                        result.setdefault("e_core_temps", {})[int(m.group(1))] = val

                # Generic non-hybrid: "Core #N" or "CPU Core #N"
                elif re.search(r'core\s*#\d+', t):
                    m = re.search(r'#(\d+)', t)
                    if m:
                        result.setdefault("cpu_core_temps", {})[int(m.group(1))] = val

            elif "%" in v and "total" in t:
                result.setdefault("cpu_load", val)
            elif " w" in v and "package" in t:
                result.setdefault("cpu_power", val)

        elif hw_type == "gpu":
            if "°c" in v or "temperature" in t:
                result.setdefault("gpu_temp", val)
            elif "%" in v and "core" in t:
                result.setdefault("gpu_load", val)
            elif " w" in v:
                result.setdefault("gpu_power", val)
            elif ("gb" in v or "mb" in v) and "used" in t:
                result.setdefault("gpu_mem_used", val if "gb" in v else val / 1024)
            elif ("gb" in v or "mb" in v) and ("total" in t or "size" in t):
                result.setdefault("gpu_mem_total", val if "gb" in v else val / 1024)

    for child in children:
        _traverse(child, hw_type, result)


def get_lhm_data() -> Optional[Dict]:
    try:
        resp = requests.get(LHM_URL, timeout=1.0)
        tree = resp.json()
    except Exception:
        return None

    result: Dict = {}
    for child in tree.get("Children", []):
        _traverse(child, "", result)

    return result if result else None


def _build_core_temps(lhm: Optional[Dict], logical_count: int,
                      physical_count: int, is_hybrid: bool,
                      p_core_count: int) -> list:
    """Map LHM per-core temperatures to logical core indices."""
    if lhm is None:
        return [None] * logical_count

    p_raw: dict = lhm.get("p_core_temps", {})
    e_raw: dict = lhm.get("e_core_temps", {})
    generic_raw: dict = lhm.get("cpu_core_temps", {})

    if is_hybrid and (p_raw or e_raw):
        # Intel hybrid topology (Alder/Raptor/Meteor Lake):
        #   LP 0..2*p-1  → P-core pairs (LP2k = physical, LP2k+1 = HT)
        #   LP 2*p..end  → E-cores (all physical, no HT)
        p_min = min(p_raw.keys(), default=1)
        e_min = min(e_raw.keys(), default=1)
        p_logical = p_core_count * 2
        temps = []

        for i in range(p_logical):
            temps.append(p_raw.get(i // 2 + p_min))   # HT pair shares same temp

        for i in range(logical_count - p_logical):
            temps.append(e_raw.get(i + e_min))

        return temps

    if generic_raw:
        # Non-hybrid CPU with standard SMT (all cores same type)
        min_idx = min(generic_raw.keys())
        temps = [generic_raw.get(i + min_idx) for i in range(logical_count)]
        # Sequential SMT: [0..physical-1] physical, [physical..] virtual copies
        if logical_count > physical_count:
            for i in range(physical_count, logical_count):
                if temps[i] is None:
                    sibling = i - physical_count
                    temps[i] = temps[sibling] if sibling < len(temps) else None
        return temps

    return [None] * logical_count


def get_metrics() -> Dict[str, Any]:
    cpu_pct  = psutil.cpu_percent(interval=None)
    per_core = psutil.cpu_percent(percpu=True)
    freq     = psutil.cpu_freq()
    mem      = psutil.virtual_memory()

    lhm = get_lhm_data()

    logical_count  = psutil.cpu_count(logical=True)  or len(per_core)
    physical_count = psutil.cpu_count(logical=False) or logical_count

    # Hybrid detection: P/E core temps present → Intel hybrid architecture
    p_raw = lhm.get("p_core_temps", {}) if lhm else {}
    e_raw = lhm.get("e_core_temps", {}) if lhm else {}
    is_hybrid = bool(p_raw or e_raw)

    if is_hybrid:
        # Extra logical cores = number of P-cores (each contributes one HT thread)
        p_core_count = logical_count - physical_count
        e_core_count = physical_count - p_core_count
        has_smt = p_core_count > 0
    else:
        p_core_count = 0
        e_core_count = 0
        has_smt = logical_count > physical_count

    per_core_temps = _build_core_temps(
        lhm, logical_count, physical_count, is_hybrid, p_core_count
    )

    cpu_power   = lhm.get("cpu_power") if lhm else None
    gpu_power   = lhm.get("gpu_power") if lhm else None
    total_power = None
    if cpu_power is not None or gpu_power is not None:
        total_power = round((cpu_power or 0) + (gpu_power or 0), 1)

    cpu_name = (lhm.get("cpu_name") if lhm else None) or platform.processor()
    gpu_name = lhm.get("gpu_name") if lhm else None

    return {
        "timestamp": datetime.now().isoformat(),
        "cpu": {
            "name":           cpu_name,
            "usage":          cpu_pct,
            "temperature":    lhm.get("cpu_temp") if lhm else None,
            "per_core":       per_core,
            "per_core_temps": per_core_temps,
            "physical_count": physical_count,
            "logical_count":  logical_count,
            "has_smt":        has_smt,
            "is_hybrid":      is_hybrid,
            "p_core_count":   p_core_count,
            "e_core_count":   e_core_count,
            "frequency":      round(freq.current) if freq else None,
            "power":          cpu_power,
        },
        "gpu": {
            "name":         gpu_name,
            "usage":        lhm.get("gpu_load") if lhm else None,
            "temperature":  lhm.get("gpu_temp") if lhm else None,
            "memory_used":  lhm.get("gpu_mem_used") if lhm else None,
            "memory_total": lhm.get("gpu_mem_total") if lhm else None,
            "power":        gpu_power,
        },
        "memory": {
            "used":    round(mem.used / 1024 ** 3, 1),
            "total":   round(mem.total / 1024 ** 3, 1),
            "percent": mem.percent,
        },
        "power": {
            "cpu":   cpu_power,
            "gpu":   gpu_power,
            "total": total_power,
        },
        "lhm_connected": lhm is not None,
    }
