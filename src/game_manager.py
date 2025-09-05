"""
Gestión de turnos y estado de juego para Three Chess (modo clásico simplificado).
"""

from __future__ import annotations

from typing import List, Optional


class GameManager:
    def __init__(self) -> None:
        self.active_players: List[str] = ["white", "black", "green"]
        self.turn_index: int = 0

    @property
    def current_player(self) -> str:
        return self.active_players[self.turn_index]

    def next_turn(self) -> None:
        if not self.active_players:
            return
        self.turn_index = (self.turn_index + 1) % len(self.active_players)

    def eliminate_player(self, player: str) -> None:
        if player in self.active_players:
            idx = self.active_players.index(player)
            self.active_players.remove(player)
            if idx <= self.turn_index and self.turn_index > 0:
                self.turn_index -= 1
            if self.turn_index >= len(self.active_players):
                self.turn_index = 0

    def is_game_over(self) -> bool:
        return len(self.active_players) <= 1

    # Chequeos de jaque y mate
    def _is_in_check(self, board, player: str) -> bool:
        king = board.find_king(player)
        if king is None:
            return False
        kpos = king.pos
        for p in board.get_all_pieces():
            if p.jugador == player:
                continue
            # Soporta tableros con lógica propia (hex, circular, triangular)
            if getattr(board, "mode", "") in ("hex", "circular", "triangular"):
                moves = board.legal_moves(p)
            else:
                moves = p.movimientos_legales(board)
            if kpos in moves:
                return True
        return False

    def check_checkmate(self, board, player: Optional[str] = None) -> bool:
        """Devuelve True si 'player' está en jaque mate.

        Verifica si hay al menos un movimiento legal que saque al jugador del jaque.
        """
        if player is None:
            player = self.current_player

        # Si no hay rey, consideramos mate/eliminado
        king = board.find_king(player)
        if king is None:
            return True

        if not self._is_in_check(board, player):
            return False

        # Probar todos los movimientos de todas las piezas del jugador
        for piece in board.get_all_pieces():
            if piece.jugador != player:
                continue
            orig = piece.pos
            if getattr(board, "mode", "") in ("hex", "circular", "triangular"):
                moves = board.legal_moves(piece)
            else:
                moves = piece.movimientos_legales(board)
            for dst in moves:
                captured = board.get_piece(dst)
                # Simular
                board._grid.pop(orig, None)
                board._grid[dst] = piece
                piece.pos = dst

                in_check = self._is_in_check(board, player)

                # Deshacer
                board._grid.pop(dst, None)
                if captured is not None:
                    board._grid[dst] = captured
                board._grid[orig] = piece
                piece.pos = orig

                if not in_check:
                    return False
        return True
