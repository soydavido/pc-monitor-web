"""
PC Monitor — Launcher
Inicia el dashboard. LibreHardwareMonitor debe estar corriendo previamente.
"""
import sys
import time
import threading
import webbrowser
import asyncio
from pathlib import Path

# ── Rutas base (funciona tanto en .py como en .exe de PyInstaller) ────────────
if getattr(sys, "frozen", False):
    BASE_DIR   = Path(sys.executable).parent   # carpeta donde vive el .exe
    BUNDLE_DIR = Path(sys._MEIPASS)            # carpeta temporal con los recursos
else:
    BASE_DIR   = Path(__file__).parent
    BUNDLE_DIR = BASE_DIR

# Añadir al path para que sensors.py sea importable
sys.path.insert(0, str(BUNDLE_DIR))

# ── FastAPI app (auto-contenida, usa la ruta del bundle) ──────────────────────
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sensors import get_metrics

PORT = 8000
STATIC_DIR = str(BUNDLE_DIR / "static")

app = FastAPI(title="PC Monitor")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/")
async def root():
    return FileResponse(STATIC_DIR + "/index.html")

@app.get("/compact")
async def compact():
    return FileResponse(STATIC_DIR + "/compact.html")


@app.get("/api/metrics")
async def api_metrics():
    return await asyncio.to_thread(get_metrics)

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await asyncio.to_thread(get_metrics)
            await websocket.send_json(data)
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"[WS] {e}")

# ── Main ──────────────────────────────────────────────────────────────────────
def main() -> None:
    import uvicorn

    print()
    print("╔══════════════════════════════════╗")
    print("║         PC  MONITOR              ║")
    print("╚══════════════════════════════════╝")
    def _open_browser():
        time.sleep(2.5)
        webbrowser.open(f"http://localhost:{PORT}")

    threading.Thread(target=_open_browser, daemon=True).start()

    print(f"[APP] Dashboard → http://localhost:{PORT}")
    print("[APP] Cierra esta ventana o pulsa Ctrl+C para detener.\n")

    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")

if __name__ == "__main__":
    main()
