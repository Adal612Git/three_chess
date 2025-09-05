"""
Servidor y utilidades de red para juego en línea (3 jugadores) usando
asyncio + websockets.

Protocolo (JSON):
- Cliente → servidor:
  - {"action":"join"}
  - {"action":"move","from":pos,"to":pos}
- Servidor → clientes:
  - {"action":"start","color":"white|black|green","board":<state>,"turn":<color>}
  - {"action":"state","board":<state>,"turn":<color>}
  - {"action":"end","reason":str}
  - {"action":"error","message":str}
"""

from __future__ import annotations

import asyncio
import json
from typing import Dict, List, Optional, Tuple

import websockets

try:
    from .board import HexBoard
    from .game_manager import GameManager
except Exception:
    from board import HexBoard
    from game_manager import GameManager


def _serialize_board(board) -> Dict:
    return {
        "mode": getattr(board, "mode", "unknown"),
        "pieces": [
            {"tipo": getattr(p, "tipo", ""), "jugador": getattr(p, "jugador", ""), "pos": list(p.pos) if p.pos is not None else None}
            for p in board.get_all_pieces()
        ],
    }


class GameRoom:
    def __init__(self) -> None:
        self.players: Dict[str, websockets.WebSocketServerProtocol] = {}
        self.order = ["white", "black", "green"]
        self.board = HexBoard(radius=8)
        self.board.setup_initial_armies()
        self.gm = GameManager()
        self.gm.active_players = ["white", "black", "green"]
        self.gm.turn_index = 0
        self.started = False

    def next_free_color(self) -> Optional[str]:
        for c in self.order:
            if c not in self.players:
                return c
        return None

    def all_connected(self) -> bool:
        return len(self.players) == 3

    def as_state(self) -> Dict:
        return {"board": _serialize_board(self.board), "turn": self.gm.current_player}

    async def broadcast(self, msg: Dict):
        data = json.dumps(msg)
        await asyncio.gather(*[ws.send(data) for ws in self.players.values()])


ROOM = GameRoom()


async def handler(websocket: websockets.WebSocketServerProtocol):
    color: Optional[str] = None
    try:
        async for raw in websocket:
            try:
                msg = json.loads(raw)
            except Exception:
                await websocket.send(json.dumps({"action": "error", "message": "json inválido"}))
                continue

            action = msg.get("action")
            if action == "join":
                if color is not None:
                    await websocket.send(json.dumps({"action": "error", "message": "ya unido"}))
                    continue
                c = ROOM.next_free_color()
                if c is None:
                    await websocket.send(json.dumps({"action": "error", "message": "sala llena"}))
                    continue
                ROOM.players[c] = websocket
                color = c
                if ROOM.all_connected() and not ROOM.started:
                    ROOM.started = True
                    # Enviar inicio a todos
                    for col, ws in ROOM.players.items():
                        await ws.send(json.dumps({
                            "action": "start",
                            "color": col,
                            "started": True,
                            **ROOM.as_state(),
                        }))
                else:
                    # Notificar color asignado pero aún esperando
                    await websocket.send(json.dumps({
                        "action": "start",
                        "color": color,
                        "started": False,
                        **ROOM.as_state(),
                    }))

            elif action == "move":
                if color is None:
                    await websocket.send(json.dumps({"action": "error", "message": "no unido"}))
                    continue
                if color != ROOM.gm.current_player:
                    await websocket.send(json.dumps({"action": "error", "message": "no es tu turno"}))
                    continue
                src = msg.get("from")
                dst = msg.get("to")
                if not isinstance(src, list) or not isinstance(dst, list):
                    await websocket.send(json.dumps({"action": "error", "message": "coordenadas inválidas"}))
                    continue
                src_t = tuple(int(x) for x in src)
                dst_t = tuple(int(x) for x in dst)
                piece = ROOM.board.get_piece(src_t)
                if piece is None or getattr(piece, "jugador", None) != color:
                    await websocket.send(json.dumps({"action": "error", "message": "pieza inválida"}))
                    continue
                # Validar movimiento
                legal = ROOM.board.legal_moves(piece)
                if dst_t not in legal:
                    await websocket.send(json.dumps({"action": "error", "message": "movimiento ilegal"}))
                    continue
                captured = ROOM.board.get_piece(dst_t)
                ROOM.board.move_piece(piece, dst_t)
                if captured is not None and getattr(captured, "tipo", None) == "king":
                    ROOM.gm.eliminate_player(captured.jugador)
                if not ROOM.gm.is_game_over():
                    ROOM.gm.next_turn()
                # Enviar estado a todos
                await ROOM.broadcast({"action": "state", **ROOM.as_state()})

            else:
                await websocket.send(json.dumps({"action": "error", "message": "acción desconocida"}))
    except websockets.ConnectionClosed:
        pass
    finally:
        # Limpiar y terminar sala si alguien se va
        if color in ROOM.players:
            ROOM.players.pop(color, None)
        if ROOM.players:
            try:
                await ROOM.broadcast({"action": "end", "reason": "disconnect"})
            except Exception:
                pass
        # Reset room para próxima partida
        ROOM.__init__()


async def run_server(host: str = "0.0.0.0", port: int = 8765):
    async with websockets.serve(handler, host, port):
        print(f"Servidor Three Chess online en ws://{host}:{port}")
        await asyncio.Future()  # run forever


if __name__ == "__main__":
    asyncio.run(run_server())
