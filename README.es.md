# gazegrip

**Ojos y manos para agentes de IA.**

[![PyPI](https://img.shields.io/pypi/v/gazegrip.svg)](https://pypi.org/project/gazegrip/)
[![Python](https://img.shields.io/pypi/pyversions/gazegrip.svg)](https://pypi.org/project/gazegrip/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![MCP](https://img.shields.io/badge/protocol-MCP-6f42c1.svg)](https://modelcontextprotocol.io)
[![GitHub](https://img.shields.io/badge/GitHub-Moluva%2Fgazegrip-181717?logo=github)](https://github.com/Moluva/gazegrip)
[![Discord](https://img.shields.io/badge/Discord-join%20the%20server-5865F2?logo=discord&logoColor=white)](https://discord.gg/M4sP3ytmFk)

[English](README.md) · [Türkçe](README.tr.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · **Español** · [العربية](README.ar.md)

<p align="center">
  <a href="docs/images/gazegrip-demo.mp4"><img src="docs/images/gazegrip-demo.gif" width="900" alt="Un agente de IA abre Discord, elige el servidor Moluva, abre #general y marca 14 recuadros OCR"></a>
</p>

*Once segundos, un modelo solo de texto: abrir Discord, encontrar el servidor, leer el canal y verificar cada recuadro marcado. [MP4 en calidad completa](docs/images/gazegrip-demo.mp4).*

gazegrip es un servidor [MCP](https://modelcontextprotocol.io) local que le da a un
agente de IA tu pantalla, ratón, teclado y ventanas. Funciona en Windows, macOS y
Linux, en tu máquina, sin nube y sin cuenta.

El agente no necesita un modelo de visión. El OCR devuelve texto con coordenadas,
el árbol de accesibilidad de Windows devuelve controles por su nombre, y la
coincidencia de plantillas encuentra iconos. Un modelo solo de texto puede seguir
igual «haz clic en Guardar, espera el diálogo, lee el resultado».

```
[ Agente IA ] ──MCP──> [ gazegrip ] ──> pantalla · ratón · teclado · ventanas · portapapeles
                                        OCR · árbol de accesibilidad · plantillas · shell
```

![Captura anotada por gazegrip](docs/demo.png)

*Cada bloque de OCR lleva un número, para que el agente o una persona compruebe
las coordenadas antes del clic.*

## Lo que ve el agente

Un vestíbulo de juego es un objetivo normal. El agente pide los controles por su
nombre y recibe sus límites reales:

![Un vestíbulo de juego con cinco objetivos marcados](docs/images/game-lobby.png)

*Play, Invite friend, la plaza libre del grupo, el nombre del servidor y la caja de
chat. Cada caja se midió sobre el propio elemento.*

El mismo vestíbulo tiene dos botones **Join**, uno para una invitación de grupo y
otro para una partida abierta. Elegir el primero sería lanzar una moneda:

![Dos botones Join y una pregunta](docs/images/ambiguous-join.png)

*gazegrip devuelve las dos filas y pregunta cuál es. No se hace clic hasta que
llega la respuesta.*

Las páginas web funcionan igual. Aquí está este repositorio con todas las regiones
marcadas:

![La página del repositorio gazegrip con todas las regiones marcadas](docs/images/github-repo.png)

*Acciones de cabecera, pestañas, barra de rama, lista de archivos, README, About,
versiones e idiomas. El agente puede elegir por etiqueta o por índice.*

## Instalación

Python 3.10 o superior. [uv](https://docs.astral.sh/uv/) es el camino más corto:

```bash
# ejecutar sin instalar
uvx gazegrip serve

# o instalar un comando
pipx install gazegrip
gazegrip doctor
```

Antes de la primera versión en PyPI puedes ejecutar desde el repositorio:

```bash
uvx --from git+https://github.com/Moluva/gazegrip gazegrip serve
```

`doctor` escribe un informe JSON de pantallas, cursor, ventanas, portapapeles y el
motor OCR activo:

```json
{
  "version": "0.5.0",
  "platform": "win32",
  "checks": {
    "screen": { "ok": true, "value": [{ "index": 1, "width": 1920, "height": 1080 }] },
    "ocr": { "ok": true, "value": { "engine": "winrt", "languages": ["es"] } }
  }
}
```

`pip install gazegrip` funciona igual.

## Conectar el agente

El comando siempre es `uvx gazegrip serve` por stdio. `GAZEGRIP_SCOPES` en el
entorno elige los permisos.

**Claude Desktop** lee `claude_desktop_config.json` en
`~/Library/Application Support/Claude/` en macOS o `%APPDATA%\Claude\` en Windows:

```json
{
  "mcpServers": {
    "gazegrip": {
      "command": "uvx",
      "args": ["gazegrip", "serve"],
      "env": { "GAZEGRIP_SCOPES": "read,input" }
    }
  }
}
```

En Windows, si el cliente no encuentra `uvx`, dale la ruta completa a `uvx.exe`.

**Cline y Roo** leen `cline_mcp_settings.json` con la misma estructura
`mcpServers`.

**OpenCode** lee `~/.config/opencode/opencode.jsonc`:

```jsonc
{
  "mcp": {
    "servers": {
      "gazegrip": {
        "type": "local",
        "command": ["uvx", "gazegrip", "serve"],
        "environment": { "GAZEGRIP_SCOPES": "read,input" }
      }
    }
  }
}
```

**Cursor** lee `~/.cursor/mcp.json`, o `.cursor/mcp.json` dentro de un proyecto.

Para otro cliente: `uvx` con los argumentos `["gazegrip", "serve"]`, o
`gazegrip serve --http --port 8000` para exponer HTTP streamable (y SSE donde el
transporte no está soportado) en `127.0.0.1`.

## Primera ejecución

Un bucle pequeño que escribe en un editor y comprueba el resultado:

```
screen_info()                         # leer la disposición una vez
window_focus("Notepad")               # traer el editor al frente
type_text("Lista de la versión")      # escribir
key_press("ctrl+s")                   # abrir Guardar como
wait_for_window("Guardar como", state="visible")
click_text("Guardar")                 # el OCR encuentra el botón y hace clic
wait_for_text("Lista de la versión")
screenshot(mark="ocr", save="prueba.png")
```

Las instrucciones del agente en el saludo MCP enseñan este orden:

1. `window_focus` y `key_press`: los atajos de teclado son el camino más fiable.
2. `ui_tree`, `ui_click` y `ui_set_value`: apuntar a elementos por su nombre.
3. `find_text` y `click_text`: OCR cuando no hay nombre accesible.
4. `find_image` y `click_image`: iconos e interfaces canvas.
5. `mouse_click`: coordenadas crudas, último recurso.

## Herramientas

Hay 33 herramientas, todas por MCP. La tabla completa con todos los parámetros
está en el [README inglés](README.md#tools).

- **Ver:** `screenshot`, `ocr`, `find_text`, `pick_text`, `ui_tree`, `ui_find`,
  `find_image`
- **Actuar:** `mouse_click`, `mouse_drag`, `mouse_scroll`, `type_text`,
  `key_press`, `window_focus`, `ui_click`, `ui_set_value`, `click_text`,
  `click_image`
- **Esperar:** `wait_for_text`, `wait_for_change`, `wait_for_window`,
  `wait_for_image`, `wait_until_stable`
- **Preguntar:** `ask_user`

## Esperas que miran la pantalla

Las pausas fijas son la causa habitual de la automatización frágil. Estas
herramientas consultan el estado y vuelven en cuanto cambia:

```json
{ "action": "wait_for_text", "text": "Guardado", "timeout_s": 15 }
{ "action": "wait_for_text", "text": "Exportar", "context": "PDF", "timeout_s": 5 }
{ "action": "wait_until_stable", "region": "0,0,600,400", "quiet_s": 0.6 }
{ "action": "wait_for_change", "region": "0,0,600,200", "threshold": 0.02 }
{ "action": "wait_for_window", "query": "Notepad", "state": "focused" }
```

Al agotarse el tiempo devuelven `ok: false, kind: "timeout"` con `elapsed_s` y
`attempts`. El agente puede adaptarse en vez de adivinar.

`wait_until_stable` es para un panel o menú que aún se anima. Vuelve cuando la
imagen ha estado quieta `quiet_s` segundos. Una lista a medio dibujar produce
bloques OCR ausentes o fusionados. Las esperas toman una imagen nueva en cada
intervalo pero solo repiten el OCR si los píxeles cambiaron (`ocr_runs`), así que
`interval_s=0.2` sigue siendo barato.

## Cuando dos controles comparten nombre

Cualquier interfaz puede mostrar la misma etiqueta dos veces: un «Guardar» en el
diálogo y otro en la página de detrás, dos campos «Buscar», un icono de cerrar
repetido en cada tarjeta, dos botones «Join» en un vestíbulo. Elegir el primer
resultado es una apuesta.

Los localizadores devuelven los candidatos:

```python
pick_text("Exportar")                    # found=True, ambiguous=True, dos filas
pick_text("Exportar", context="PDF")     # una fila: la que también dice PDF
ui_find("Guardar")                       # dos candidatos: botón y elemento de menú
find_image("icons/cerrar.png")           # cada lugar donde aparece el icono
```

Luego actúa sobre uno concreto:

```python
click_text("Exportar", context="PDF")    # context debe estar en la misma fila
click_image("icons/cerrar.png", index=2)
ui_click("Guardar", index=0)             # nombre accesible e índice deliberado
```

- `click_text`, `click_image`, `ui_click` y `ui_set_value` usan
  `require_unique=true` por defecto. Si coinciden varias dianas distintas,
  rechazan, devuelven `candidates` y no cambian nada. `require_unique=false` solo
  vale cuando cualquier coincidencia es aceptable.
- `context` se busca en la misma fila visual, lo que separa dos entradas de menú
  con la misma etiqueta. `index=N` elige a propósito cuando no hay texto que
  distinga.
- `find_text` devuelve `rows`, `find_image` cada coincidencia, y `ui_find` cada
  elemento con rol y límites. Quien llama puede elegir antes de hacer clic.
- Un atajo de teclado, un campo de filtrado o un nombre accesible sigue siendo
  mejor objetivo cuando existe.

Si hay una persona, pregunta en vez de decidir por ella. Un rechazo lleva
`kind="needs_choice"` y una pregunta lista con una opción por candidato:

```python
click_text("Exportar")                     # rechaza, opciones: ambas filas
click_text("Exportar", on_ambiguous="ask") # pregunta y hace clic en la respuesta
ask_user("¿Qué cuenta?", ["trabajo", "personal"])
```

`on_ambiguous="ask"` y `ask_user` usan elicitación MCP si el cliente la soporta.
Si no, devuelven las opciones, el agente pregunta en su propio chat y reintenta
con `index=N`. Sin nadie a quien preguntar, el rechazo es el resultado correcto.

La receta completa está en
[`docs/AGENT_PLAYBOOK.md`](docs/AGENT_PLAYBOOK.md).

## Velocidad y tokens

Precisión y velocidad solo chocan cuando cada comprobación relee toda la pantalla.
gazegrip mantiene una captura y una pasada de OCR vivas durante
`GAZEGRIP_CACHE_MS` (1000 ms por defecto):

- `pick_text` → `click_text` → `find_text` en una pantalla sin cambios reutilizan
  el mismo OCR y devuelven `cached: true`. Cualquier entrada (clic, tecla,
  escritura, desplazamiento, foco) lo invalida al instante.
- Las esperas siempre toman una imagen nueva, pero saltan el OCR mientras los
  píxeles no cambian.
- Una espera vuelve en la primera comprobación satisfecha. No hay pausa mínima.

`GAZEGRIP_CACHE_MS=0` desactiva la reutilización.

### Gastar percepción, no turnos

Una captura es una imagen que el modelo paga en cada mensaje posterior. El texto
es casi gratis. En un escritorio 1080p, una captura de 1400 px cuesta unos 1.470
tokens, 800 px unos 480, un recorte del tamaño de una tarjeta unos 230, y la misma
región como texto OCR unos 200.

- Lee texto primero: `find_text`, `pick_text`, `ocr(region=...)`, `ui_find`.
- Toma una captura para disposición, aspecto o prueba, no antes y después de cada
  acción. Recorta con `region=` y limita con `max_width=800..1024`.
- `screenshot(save="prueba.png", include_image=false)` escribe una prueba para una
  persona sin enviar la imagen al modelo.
- `ocr(compact=true)` devuelve líneas `texto@x,y` en vez de bloques completos.
- `click_text(..., expect_text="Exportado")` localiza, hace clic y verifica en una
  llamada; `verified` es la prueba.
- `ask_user` y `on_ambiguous="ask"` convierten un empate en una pregunta.

Las medidas y los límites honestos del OCR están en
[`docs/SPEED.md`](docs/SPEED.md).

## Una prueba que puedes revisar

Pide cajas numeradas alrededor de todo lo que encontró el OCR o el árbol UI:

```python
screenshot(mark="ocr", save="prueba.png")
```

Cada caja lleva su índice, y `ocr` o `ui_tree` devuelven el mismo texto y las
mismas coordenadas. Una persona, o un modelo de visión, puede confirmar que el
agente va a hacer clic en lo correcto.

Desde la CLI:

```bash
gazegrip snapshot prueba.png --mark ocr
gazegrip snapshot ui.png --mark ui --window "Notepad"
```

## Escenarios

Un escenario es un archivo JSON de pasos con aserciones. Ejecútalo una vez,
guárdalo en el repositorio y vuelve a ejecutarlo tras cada cambio:

```json
{
  "name": "notepad escribir y verificar",
  "defaults": { "timeout_s": 10 },
  "steps": [
    { "action": "wait_for_window", "query": "Notepad", "state": "visible" },
    { "action": "focus", "query": "Notepad" },
    { "action": "type", "text": "hola desde gazegrip" },
    { "action": "assert_text", "text": "hola desde gazegrip" },
    { "action": "screenshot", "save": "snapshots/notepad.png", "mark": "ocr" }
  ]
}
```

```bash
gazegrip run examples/notepad.json
```

`--json` da un informe legible por máquina, `--continue-on-error` sigue tras un
fallo. Un paso puede ser `"optional": true`. Las acciones cubren foco, ratón,
teclado, OCR, esperas, aserciones, capturas, el árbol UI y shell; la lista está en
`ACTIONS` en [`src/gazegrip/core/scenario.py`](src/gazegrip/core/scenario.py).

## Seguridad

Los ámbitos de permiso se ajustan con `GAZEGRIP_SCOPES` (`read,input` por defecto):

| Ámbito | Permite |
| --- | --- |
| `read` | Capturas, lista de ventanas, lectura del portapapeles, OCR, árbol UI |
| `input` | Ratón, teclado, escritura del portapapeles, foco de ventanas |
| `system` | Comandos shell, siempre con aprobación |
| `files` | Operaciones de archivos (reservado) |

El comportamiento de aprobación se ajusta con `GAZEGRIP_APPROVAL`:

- `prompt` (por defecto): las acciones de riesgo muestran un diálogo Permitir/Denegar.
- `auto`: ejecutar sin preguntar, solo en máquinas de confianza.
- `deny`: rechazar siempre las acciones de riesgo.

Cada decisión se añade a `~/.gazegrip/audit.jsonl`. El texto escrito y el
portapapeles se ocultan por defecto; `GAZEGRIP_REDACT=0` lo desactiva.
`GAZEGRIP_SHELL_ALLOWLIST` limita `shell_exec` a prefijos de comando.

> El texto en pantalla es dato no confiable. Un agente que puede leer una página
> web y ejecutar comandos shell puede ser engañado. Mantén `system` desactivado
> mientras lees contenido no confiable, y lee el diálogo de aprobación. Ver
> [SECURITY.md](SECURITY.md).

## Plataformas

| Función | Windows | macOS | Linux (X11) |
| --- | --- | --- | --- |
| Captura de pantalla | ✅ | ✅ | ✅ |
| Ratón y teclado | ✅ | ✅ | ✅ |
| Lista y foco de ventanas | ✅ Win32 | ✅ con `pyobjc-framework-Quartz` | ✅ `wmctrl` o `xdotool` |
| Árbol de accesibilidad | ✅ UI Automation | - | - |
| OCR | ✅ Windows OCR + RapidOCR | ✅ RapidOCR | ✅ RapidOCR |
| Vista previa en vivo | ✅ | ✅ | ✅ |

Notas:

- **macOS** necesita permiso de Grabación de pantalla y Accesibilidad para la app
  que lanza gazegrip. Instala `pyobjc-framework-Quartz` para la lista de
  ventanas; `uvx` solo no lo incluye.
- **Linux** bajo Wayland limita la captura y la entrada globales a XWayland. Usa
  una sesión X11, o el portal del compositor, para cobertura completa.
- **Windows**: un agente sin elevación no puede escribir en ventanas elevadas
  (UIPI), y el escritorio seguro de UAC no se puede tocar por diseño.

## OCR e idiomas

gazegrip elige el motor automáticamente (`GAZEGRIP_OCR_ENGINE=auto`):

1. **Windows OCR** (`Windows.Media.Ocr`) lee cada paquete de idioma instalado con
   todo Unicode: turco, cirílico, griego, árabe, japonés, coreano, chino y más.
   Sin descarga de modelos. Añade idiomas en *Configuración → Hora e idioma*.
2. **RapidOCR** (PP-OCR ONNX incluido) funciona en macOS y Linux y como respaldo.
   Su diccionario es chino e inglés, así que puede perder acentos (`bağlılık` se
   convierte en `baglllik`). La coincidencia ignora acentos, así que las
   búsquedas siguen funcionando.

Comprueba lo que tienes:

```bash
gazegrip doctor | grep -A4 '"ocr"'
```

Para texto pequeño de interfaz en menús, insignias y tarjetas, amplía y sube el
contraste:

```
ocr(region="...", scale=2, enhance=True)
```

`scale` amplía antes del reconocimiento y reasigna las coordenadas. `enhance`
aplica normalización de contraste CLAHE. RapidOCR puede apuntar a modelos propios
con `GAZEGRIP_OCR_REC_MODEL`, `GAZEGRIP_OCR_KEYS` y `GAZEGRIP_OCR_DET_MODEL`.

## Configuración

Cada ajuste es una variable de entorno con un valor por defecto seguro.

| Variable | Por defecto | Significado |
| --- | --- | --- |
| `GAZEGRIP_HOME` | `~/.gazegrip` | Carpeta del registro de auditoría |
| `GAZEGRIP_SCOPES` | `read,input` | Ámbitos de permiso activos |
| `GAZEGRIP_APPROVAL` | `prompt` | `prompt`, `auto` o `deny` |
| `GAZEGRIP_APPROVAL_TIMEOUT` | `120` | Tiempo del diálogo, en segundos |
| `GAZEGRIP_AUDIT` | `1` | Escribir el registro JSONL |
| `GAZEGRIP_REDACT` | `1` | Ocultar texto y portapapeles |
| `GAZEGRIP_SHELL_ALLOWLIST` | vacío | Prefijos de comando separados por `;` |
| `GAZEGRIP_MAX_CAPTURE_WIDTH` | `1920` | Límite de reducción por defecto |
| `GAZEGRIP_MAX_OUTPUT_CHARS` | `20000` | Recorte de la salida de herramientas |
| `GAZEGRIP_OCR_ENGINE` | `auto` | `auto`, `winrt` o `rapidocr` |
| `GAZEGRIP_OCR_LANG` | sistema | Forzar un idioma de Windows OCR, por ejemplo `es` |

## CLI

```bash
gazegrip serve [--http] [--host H] [--port P] [--preview [PORT]]
gazegrip doctor
gazegrip snapshot shot.png [--monitor N] [--region x,y,w,h] [--max-width N]
                          [--mark ocr|ui|auto] [--window QUERY]
gazegrip windows
gazegrip focus "Notepad"
gazegrip ui [--window QUERY] [--depth N] [--max-nodes N] [--text]
gazegrip ocr [--monitor N] [--region x,y,w,h] [--min-score F]
             [--scale F] [--enhance] [--engine auto|winrt|rapidocr]
gazegrip run scenario.json [--json] [--continue-on-error]
gazegrip watch [--host H] [--port P] [--fps N] [--max-width N] [--no-browser]
gazegrip audit [-n N]
```

## Límites

- **Las apps Electron y Chromium** (VS Code, Slack, Teams) suelen exponer paneles
  UIA vacíos. El OCR es el camino fiable.
- **Los árboles de accesibilidad** son solo de Windows por ahora. macOS AX y Linux
  AT-SPI están en la hoja de ruta.
- **Windows OCR** necesita el paquete de idioma. Sin él se usa la cobertura latina
  de RapidOCR. La rueda `winsdk` llega hasta Python 3.12; en Python 3.13,
  gazegrip usa RapidOCR automáticamente.
- **Las ventanas elevadas** no se pueden automatizar desde un proceso sin
  elevación (UIPI), y el escritorio seguro de UAC no se puede controlar.
- **Wayland** limita la captura y la entrada globales. Usa X11 o un portal.
- **macOS** necesita permisos de Grabación de pantalla y Accesibilidad, y `pyobjc`
  para la lista de ventanas.
- Esto **no es una sandbox**. Es una herramienta de automatización local para
  alguien que ya controla la máquina.

## Solución de problemas

| Síntoma | Solución |
| --- | --- |
| `screenshot` sale negro | permiso de Grabación de pantalla en macOS, o Wayland |
| `window_focus` devuelve `focused: false` | mismo nivel de integridad; el arreglo del bloqueo de primer plano necesita la última versión |
| El OCR no encuentra nada | instala un paquete de idioma de Windows, o prueba `scale=2, enhance=True` |
| El OCR pierde acentos | normal con RapidOCR; instala Windows OCR o un modelo latino |
| `ui_tree` devuelve paneles vacíos | app Electron; usa `find_text` o `click_text` |
| `shell_exec` denegado | activa el ámbito `system` y aprueba el diálogo, o `GAZEGRIP_APPROVAL=auto` |
| El cliente MCP no muestra herramientas | ejecuta el comando a mano: `uvx gazegrip serve` |
| Tiempos agotados por todas partes | usa `wait_for_*` con un `timeout_s` realista y lee `elapsed_s` |

Ejecuta primero `gazegrip doctor`. Comprueba pantalla, cursor, ventanas,
portapapeles y OCR de una vez.

## Contribuir

Los informes de errores y las pull requests son bienvenidos. Empieza por
[CONTRIBUTING.md](CONTRIBUTING.md); los problemas de seguridad van por un aviso
privado ([SECURITY.md](SECURITY.md)). Los cambios están en
[CHANGELOG.md](CHANGELOG.md).

Las preguntas, capturas de lo que automatizas e ideas son bienvenidas en el
[servidor de Discord](https://discord.gg/M4sP3ytmFk).

## Licencia

MIT. Ver [LICENSE](LICENSE).

---

[English](README.md) · [Türkçe](README.tr.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · **Español** · [العربية](README.ar.md)
