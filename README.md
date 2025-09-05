# Three Chess — Prototipo (Pygame)

Prototipo jugable de ajedrez a tres con Pygame. Incluye 3 tableros (Hex, Circular, Triangular), IA simple (minimax), sprites, música/sonidos, animaciones, marcador y registro de partidas.

## Requisitos
- Python 3.10+ recomendado
- `pip` actualizado

## Configuración del entorno

Linux / macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Ejecutar el juego

Con el entorno virtual activo:

```bash
python -m src.main
```

También puedes ejecutar directamente:

```bash
python src/main.py
```

Si se abre la ventana “Three Chess - Prototipo” (800×800), la instalación fue exitosa.

## Estructura

```
three_chess/
├── assets/
│   ├── pieces/
│   └── boards/
├── Music/                  # pistas .ogg/.mp3 para fondo (playlist)
├── src/
│   ├── main.py
│   ├── board.py
│   ├── pieces.py
│   ├── game_manager.py
│   ├── ai.py
│   ├── network.py
│   ├── sound_manager.py
│   └── score_manager.py
├── data/
│   └── scores.json         # se crea al guardar resultados
├── README.md
└── requirements.txt
```

## Modos y controles

- Menú principal:
  - `1` HexBoard (jugable, 3 jugadores)
  - `2` CircularBoard (jugable, 3 jugadores)
  - `3` TriangularBoard (jugable, 3 jugadores)
- Selección de partida:
  - `1` Jugador vs IA (IA mueve para bandos no-blancos)
  - `2` Local (turnos en la misma PC)
  - `3` Online (deshabilitado en esta versión estable)
- En el juego (ratón):
  - Click 1: seleccionar pieza del turno actual
  - Click 2: mover a una casilla válida (círculos verdes)
  - Botones (arriba izq.):
    - Pausa / Reanudar
    - Atrás (volver al menú)
    - Rendirse (termina la partida y registra resultado)

## Audio (música y efectos)

- Música de fondo: coloca tus pistas `.ogg`/`.mp3` en `Music/` (en la raíz del proyecto). El juego las reproducirá en secuencia y volverá a empezar al llegar al final.
- Efectos (opcionales): coloca en `assets/music/` o en `Music/` los archivos `move.ogg`, `capture.ogg`, `check.ogg`, `victory.ogg`.

## Animaciones

- Movimiento de piezas: animación de ~10 frames entre origen y destino.
- Indicadores: círculos verdes para destinos legales; mensajes de “Jaque/Jaque Mate”.

## Marcador y registro de partidas

- Al finalizar una partida (jaque mate o rendición) se actualiza `data/scores.json` con:
  - Conteo de victorias por color (white, black, green)
  - Historial con fecha, ganador, tablero, modo, número de movimientos y duración
- En el menú se muestra un resumen de victorias totales y partidas registradas.

## IA (minimax)

- Profundidad 2 (alfa–beta), evaluación por material: P=1, N=3, B=3, R=5, Q=9, K=100.
- En “Jugador vs IA”, la IA juega con bandos no-blancos.

## Online (experimental)

El servidor WebSocket (`src/network.py`) está disponible, pero el modo Online está deshabilitado en `main.py` en esta versión estable. Si quieres probarlo:

1) Lanza el servidor (requiere `websockets`):

```bash
python -m src.network
```

2) En 3 clientes distintos, arranca el juego y elige el modo Online (si está habilitado en tu `main.py`). El servidor asigna colores (white/black/green) y la partida comienza cuando hay 3 conectados.

Mensajes (JSON): `join`, `move`, `start`, `state`, `end`.

## Preparar assets (recorte y recolor)

Coloca tu sprite sheet en `img/pieces.png`. Debe contener 2 filas (arriba blancas, abajo negras) y 6 columnas (izquierda a derecha: `pawn, rook, knight, bishop, queen, king`).

Con el entorno virtual activo, ejecuta:

```bash
python scripts/prepare_pieces.py
```

Esto generará piezas escaladas a `128x128` en `assets/pieces/` con nombres `white_*.png`, `black_*.png` y `green_*.png` (tinte verde aplicado sobre las blancas, manteniendo el sombreado y transparencia).

## Solución de problemas

- Ventana en negro / no actualiza:
  - Ejecuta en una terminal y revisa mensajes.
  - Asegura Pygame 2.6+ y drivers gráficos actualizados.
  - Prueba en ventana sin maximizar; evita forzar escalado del SO.
- Sin música: verifica que existan archivos en `Music/` o `assets/music/` y que `pygame.mixer` inicialice sin error.
- Efectos sin sonido: coloca `move.ogg`, `capture.ogg`, `check.ogg`, `victory.ogg` en `Music/` o en `assets/music/`.
