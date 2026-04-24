"""
devices.py — Lista todos los dispositivos conectados agrupados por tipo.

Uso:
    python devices.py
    from devices import list_devices, get_devices
"""

import sys
import os
import platform

# Force UTF-8 output on Windows so accented characters display correctly
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Suppress OpenCV DSHOW warning
os.environ.setdefault("OPENCV_VIDEOIO_PRIORITY_MSMF", "0")

# ── Helpers de detección ────────────────────────────────────────────────────

def _get_audio_devices():
    try:
        import sounddevice as sd
        devices = sd.query_devices()
        mics, speakers = [], []
        for i, d in enumerate(devices):
            entry = {"id": i, "name": d["name"], "channels": 0}
            if d["max_input_channels"] > 0:
                entry["channels"] = d["max_input_channels"]
                entry["default"] = i == sd.default.device[0]
                mics.append(entry)
            if d["max_output_channels"] > 0:
                entry2 = {**entry, "channels": d["max_output_channels"],
                          "default": i == sd.default.device[1]}
                speakers.append(entry2)
        return mics, speakers
    except ImportError:
        return [], []


def _get_hid_devices():
    """Retorna (mice, keyboards, gamepads, other_hid)."""
    mice, keyboards, gamepads, other = [], [], [], []
    try:
        import hid
        for d in hid.enumerate():
            name = (d.get("product_string") or d.get("manufacturer_string") or "Unknown").strip()
            usage_page = d.get("usage_page", 0)
            usage = d.get("usage", 0)
            entry = {"name": name or "HID device",
                     "vendor_id": f"0x{d.get('vendor_id', 0):04X}",
                     "product_id": f"0x{d.get('product_id', 0):04X}"}
            # HID usage pages: 0x01 = Generic Desktop
            if usage_page == 0x01 and usage == 0x02:
                mice.append(entry)
            elif usage_page == 0x01 and usage == 0x06:
                keyboards.append(entry)
            elif usage_page == 0x01 and usage in (0x04, 0x05):
                gamepads.append(entry)
            else:
                other.append(entry)
    except ImportError:
        pass
    # Deduplicate by name
    def dedup(lst):
        seen, result = set(), []
        for e in lst:
            if e["name"] not in seen:
                seen.add(e["name"])
                result.append(e)
        return result
    return dedup(mice), dedup(keyboards), dedup(gamepads), dedup(other)


def _get_cameras():
    cameras = []
    try:
        import cv2
        index = 0
        while True:
            cap = cv2.VideoCapture(index, cv2.CAP_DSHOW if platform.system() == "Windows" else cv2.CAP_ANY)
            if not cap.isOpened():
                break
            cameras.append({"id": index, "name": f"Camera {index}"})
            cap.release()
            index += 1
            if index > 8:
                break
    except ImportError:
        pass
    return cameras


def _get_serial_ports():
    ports = []
    try:
        import serial.tools.list_ports
        for p in serial.tools.list_ports.comports():
            ports.append({"port": p.device,
                          "description": p.description or "Unknown",
                          "hwid": p.hwid or ""})
    except ImportError:
        pass
    return ports


# ── API pública ─────────────────────────────────────────────────────────────

def get_devices() -> dict:
    """Devuelve un dict con todos los dispositivos agrupados por categoría."""
    mics, speakers = _get_audio_devices()
    mice, keyboards, gamepads, other_hid = _get_hid_devices()
    cameras = _get_cameras()
    serial_ports = _get_serial_ports()

    return {
        "microphones":  mics,
        "speakers":     speakers,
        "mice":         mice,
        "keyboards":    keyboards,
        "gamepads":     gamepads,
        "cameras":      cameras,
        "serial_ports": serial_ports,
        "other_hid":    other_hid,
    }


def list_devices(verbose: bool = False) -> None:
    """Imprime todos los dispositivos formateados en la consola."""
    groups = get_devices()

    labels = {
        "microphones":  ("Microfonos",         "mic"),
        "speakers":     ("Altavoces / Salida de Audio", "spk"),
        "mice":         ("Mouse / Ratones",     "mse"),
        "keyboards":    ("Teclados",            "kbd"),
        "gamepads":     ("Gamepads / Joysticks","gmd"),
        "cameras":      ("Camaras",             "cam"),
        "serial_ports": ("Puertos Serie / USB COM", "ser"),
        "other_hid":    ("Otros Dispositivos HID", "hid"),
    }

    width = 60
    print()
    print("=" * width)
    print(f"  DISPOSITIVOS CONECTADOS  -  {platform.node()}")
    print("=" * width)

    any_found = False
    for key, (label, _) in labels.items():
        items = groups.get(key, [])
        if not items:
            continue
        any_found = True
        print(f"\n  [{label.upper()}]  ({len(items)} encontrado{'s' if len(items) != 1 else ''})")
        sep = "-" * (width - 4)
        print(f"  {sep}")
        for item in items:
            if key == "microphones":
                star = " *" if item.get("default") else ""
                print(f"    [{item['id']}] {item['name']}{star}  ({item['channels']} ch)")
            elif key == "speakers":
                star = " *" if item.get("default") else ""
                print(f"    [{item['id']}] {item['name']}{star}  ({item['channels']} ch)")
            elif key in ("mice", "keyboards", "gamepads", "other_hid"):
                vid = item.get('vendor_id', '')
                pid = item.get('product_id', '')
                suffix = f"  {vid}:{pid}" if verbose else ""
                print(f"    • {item['name']}{suffix}")
            elif key == "cameras":
                print(f"    [{item['id']}] {item['name']}")
            elif key == "serial_ports":
                print(f"    {item['port']}  —  {item['description']}")

    if not any_found:
        print("\n  No se encontraron dispositivos detectables.")
        print("  Instala: sounddevice, hid, opencv-python, pyserial")

    print()
    print("=" * width)
    print("  * = dispositivo predeterminado  |  -v para ver VID:PID")
    print("=" * width)
    print()


# ── Entrypoint ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    verbose = "--verbose" in sys.argv or "-v" in sys.argv
    list_devices(verbose=verbose)
