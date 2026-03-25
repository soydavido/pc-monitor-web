# 🖥️ PC Monitor Dashboard

Dashboard web en tiempo real para monitorear los recursos del sistema: CPU, GPU, RAM y consumo energético. Construido con FastAPI y Chart.js, con soporte para CPUs híbridos Intel (P-Core / E-Core).

---

## 📸 Capturas de pantalla

### Vista completa
![Vista completa](public/VistaCompleta.png)

### Vista compacta
![Vista compacta](public/VistaCompacta.png)

---

## ✨ Características

- 🔵 **CPU** — uso total, frecuencia, temperatura, consumo en vatios y potencia por nucleo
- 🟣 **GPU** — uso, temperatura, VRAM usada/total y consumo en vatios
- 🟢 **RAM** — uso en GB, porcentaje y visualización segmentada
- 🔴 **Consumo energético** — gráfica de linea con historial de 60 segundos, picos y pico máximo de sesión
- ⚙️ **Núcleos individuales** — barra de uso + temperatura por cada nucleo lógico
- 🧠 **Detección de topología híbrida** — diferencia automáticamente P-Core, HyperThread (HT) y E-Core en CPUs Intel de 12a gen en adelante
- ⚡ **Actualización en tiempo real** — WebSocket a 1 segundo, sin recargar página
- 🌙 **Modo oscuro** — diseño pensado para monitores de escritorio
- 📱 **Responsive** — adaptado a escritorio, tablet y móvil

---

## 🛠️ Stack tecnológico

| Capa | Tecnología |
|------|-----------|
| Backend | Python 3.10+ · FastAPI · uvicorn |
| Sensores básicos | psutil |
| Sensores avanzados | LibreHardwareMonitor (HTTP API) |
| Frontend | HTML5 · CSS3 · Chart.js 4 |
| Distribución | PyInstaller |

---

## 📋 Requisitos previos

- **Python 3.10** o superior
- **LibreHardwareMonitor** — necesario para temperaturas, datos de GPU y consumo energético
  - Descarga: https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases

> ⚠️ Sin LHM el dashboard funciona igualmente, pero solo muestra uso de CPU y RAM.

---

## ⚙️ Configurar LibreHardwareMonitor

LHM debe estar corriendo **antes** de abrir el dashboard para que los sensores de temperatura, GPU y consumo estén disponibles.

1. 📥 Descargar desde la [página de releases](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases)
2. 🛡️ Ejecutar `LibreHardwareMonitor.exe` como **Administrador**
3. 🌐 En el menú: `Options → Remote Web Server → Run`
4. ✅ Verificar que el servidor esté activo en el puerto **8085**

El dashboard mostrará el indicador **LHM: conectado** en el header cuando la conexión sea exitosa. Si LHM no está corriendo, el dashboard igual funciona pero sin temperaturas ni datos de GPU.

---

## 🚀 Instalación — Modo desarrollo

```bash
# 1. Clona el repositorio
git clone https://github.com/soydavido/pc-monitor-web
cd pc-monitor-dashboard

# 2. Instala las dependencias
pip install -r requirements.txt

# 3. Abre LibreHardwareMonitor como Administrador y activa su servidor web
#    (ver sección "Configurar LibreHardwareMonitor")

# 4. Arranca el servidor
uvicorn main:app --reload

# 5. Abre el dashboard
# http://localhost:8000
```

---

## 📦 Instalación — Generar ejecutable (.exe)

```bash
# Ejecuta el script de compilación (solo Windows)
build.bat
```

El script instala PyInstaller si no está presente, compila todo en un único `.exe` y abre la carpeta `dist\` al terminar.

```
dist/
└── PCMonitor.exe     ← ejecutable final
```

Antes de ejecutar `PCMonitor.exe`, abre LibreHardwareMonitor como Administrador y activa su servidor web (ver sección "⚙️ Configurar LibreHardwareMonitor"). Luego al ejecutar `PCMonitor.exe`:

1. Arranca el servidor FastAPI en el puerto 8000
2. Abre el navegador automáticamente

---

## 📁 Estructura del proyecto

```
pc-monitor-dashboard/
│
├── static/
│   └── index.html          # Dashboard completo (HTML + CSS + Chart.js)
│
├── main.py                 # Servidor FastAPI para modo desarrollo
├── sensors.py              # Lectura de sensores (psutil + LHM HTTP API)
├── launcher.py             # Punto de entrada del .exe
├── build.bat               # Script de compilación con PyInstaller
├── requirements.txt        # Dependencias Python
├── .gitignore
└── README.md
```

---

## 🔬 Cómo funciona la lectura de sensores

```
psutil
└── CPU uso total y por núcleo, frecuencia, RAM

LibreHardwareMonitor (HTTP :8085/data.json)
├── CPU — temperatura por núcleo (P-Core / E-Core), consumo en W
└── GPU — uso, temperatura, VRAM, consumo en W

sensors.py
└── Unifica ambas fuentes → JSON enviado por WebSocket cada 1s
```

### 🧩 Detección de topología CPU

| Condición | Resultado |
|-----------|-----------|
| `logical == physical` | Todos físicos, sin SMT |
| `logical == physical × 2` | SMT estándar (AMD / Intel clásico) |
| `logical > physical` y LHM reporta P-Core/E-Core | CPU híbrido Intel |

En CPUs híbridos, los núcleos lógicos se mapean así:

```
LP 0, 2, 4 ...       → P-Core (físico)
LP 1, 3, 5 ...       → HyperThread (virtual del P-Core)
LP 2×P ... final     → E-Core (físico, sin HT)
```

---

## ⚠️ Notas y limitaciones

- La lectura de temperaturas y GPU **requiere LHM corriendo con su servidor web habilitado**
- LHM necesita **permisos de Administrador** para acceder a los sensores de hardware
- En CPUs no Intel o con topologías no estándar, la detección P-Core/E-Core puede no aplicar
- El `.exe` generado incluye Python embebido; **no requiere Python instalado** en el equipo destino
- El tiempo de inicio del `.exe` puede ser de 5-10 segundos por la extracción del bundle

---

## 📦 Dependencias

```
fastapi
uvicorn[standard]
psutil
requests
```

---

## 📄 Licencia

MIT — libre para usar, modificar y distribuir.
