"""
Motor de piezas para tablero cuadrado clásico (8x8).

Incluye clases: Piece, King, Queen, Rook, Bishop, Knight, Pawn.
Cada clase implementa movimientos_legales(board) devolviendo posiciones (fila, col).

Reglas simplificadas:
- Sin enroque, sin jaque al generar movimientos (eso se filtra aparte),
  sin en passant, sin promoción automática.
"""

from __future__ import annotations

from typing import List, Tuple, Optional


Pos = Tuple[int, int]


class Piece:
    def __init__(self, tipo: str, jugador: str, pos: Optional[Pos] = None) -> None:
        self.tipo = tipo
        self.jugador = jugador  # "white", "black", "green"
        self.pos = pos

    def movimientos_legales(self, board) -> List[Pos]:  # pragma: no cover - override
        return []

    # Helpers comunes
    def _within(self, board, r: int, c: int) -> bool:
        return 0 <= r < board.rows and 0 <= c < board.cols

    def _empty_or_enemy(self, board, r: int, c: int) -> bool:
        p = board.get_piece((r, c))
        return p is None or p.jugador != self.jugador


class King(Piece):
    def __init__(self, jugador: str, pos: Optional[Pos] = None) -> None:
        super().__init__("king", jugador, pos)

    def movimientos_legales(self, board) -> List[Pos]:
        r0, c0 = self.pos  # type: ignore
        moves: List[Pos] = []
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                r, c = r0 + dr, c0 + dc
                if self._within(board, r, c) and self._empty_or_enemy(board, r, c):
                    moves.append((r, c))
        return moves


class Queen(Piece):
    def __init__(self, jugador: str, pos: Optional[Pos] = None) -> None:
        super().__init__("queen", jugador, pos)

    def movimientos_legales(self, board) -> List[Pos]:
        r0, c0 = self.pos  # type: ignore
        moves: List[Pos] = []
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]:
            r, c = r0 + dr, c0 + dc
            while self._within(board, r, c):
                piece = board.get_piece((r, c))
                if piece is None:
                    moves.append((r, c))
                else:
                    if piece.jugador != self.jugador:
                        moves.append((r, c))
                    break
                r += dr
                c += dc
        return moves


class Rook(Piece):
    def __init__(self, jugador: str, pos: Optional[Pos] = None) -> None:
        super().__init__("rook", jugador, pos)

    def movimientos_legales(self, board) -> List[Pos]:
        r0, c0 = self.pos  # type: ignore
        moves: List[Pos] = []
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            r, c = r0 + dr, c0 + dc
            while self._within(board, r, c):
                piece = board.get_piece((r, c))
                if piece is None:
                    moves.append((r, c))
                else:
                    if piece.jugador != self.jugador:
                        moves.append((r, c))
                    break
                r += dr
                c += dc
        return moves


class Bishop(Piece):
    def __init__(self, jugador: str, pos: Optional[Pos] = None) -> None:
        super().__init__("bishop", jugador, pos)

    def movimientos_legales(self, board) -> List[Pos]:
        r0, c0 = self.pos  # type: ignore
        moves: List[Pos] = []
        for dr, dc in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
            r, c = r0 + dr, c0 + dc
            while self._within(board, r, c):
                piece = board.get_piece((r, c))
                if piece is None:
                    moves.append((r, c))
                else:
                    if piece.jugador != self.jugador:
                        moves.append((r, c))
                    break
                r += dr
                c += dc
        return moves


class Knight(Piece):
    def __init__(self, jugador: str, pos: Optional[Pos] = None) -> None:
        super().__init__("knight", jugador, pos)

    def movimientos_legales(self, board) -> List[Pos]:
        r0, c0 = self.pos  # type: ignore
        moves: List[Pos] = []
        for dr, dc in [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]:
            r, c = r0 + dr, c0 + dc
            if self._within(board, r, c) and self._empty_or_enemy(board, r, c):
                moves.append((r, c))
        return moves


class Pawn(Piece):
    def __init__(self, jugador: str, pos: Optional[Pos] = None) -> None:
        super().__init__("pawn", jugador, pos)

    def movimientos_legales(self, board) -> List[Pos]:
        r0, c0 = self.pos  # type: ignore
        moves: List[Pos] = []

        # Definir dirección por color (white: arriba, black: abajo, green: derecha)
        dir_map = {"white": (-1, 0), "black": (1, 0), "green": (0, 1)}
        cap_map = {"white": [(-1, -1), (-1, 1)], "black": [(1, -1), (1, 1)], "green": [(-1, 1), (1, 1)]}
        dr, dc = dir_map.get(self.jugador, (-1, 0))

        # Paso simple
        r1, c1 = r0 + dr, c0 + dc
        if self._within(board, r1, c1) and board.get_piece((r1, c1)) is None:
            moves.append((r1, c1))
            # Paso doble desde fila inicial clásica (aproximado); para green usa col inicial 1
            if self.jugador == "white" and r0 == 6:
                r2 = r0 + 2 * dr
                if board.get_piece((r2, c1)) is None:
                    moves.append((r2, c1))
            elif self.jugador == "black" and r0 == 1:
                r2 = r0 + 2 * dr
                if board.get_piece((r2, c1)) is None:
                    moves.append((r2, c1))
            elif self.jugador == "green" and c0 == 1:
                c2 = c0 + 2 * dc
                if self._within(board, r0, c2) and board.get_piece((r0, c2)) is None:
                    moves.append((r0, c2))

        # Capturas diagonales
        for dcr, dcc in cap_map.get(self.jugador, []):
            r, c = r0 + dcr, c0 + dcc
            if self._within(board, r, c):
                target = board.get_piece((r, c))
                if target is not None and target.jugador != self.jugador:
                    moves.append((r, c))

        return moves

