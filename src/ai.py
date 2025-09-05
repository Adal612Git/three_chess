"""
IA minimax con poda alfa-beta para Three Chess.

Soporta tableros square (movimientos_legales) y tableros con lógica propia
hex/circular/triangular mediante board.legal_moves(piece).
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple


PieceValue: Dict[str, int] = {
    "pawn": 1,
    "knight": 3,
    "bishop": 3,
    "rook": 5,
    "queen": 9,
    "king": 100,
}


def evaluate(board, player: str) -> int:
    total = 0
    for p in board.get_all_pieces():
        val = PieceValue.get(getattr(p, "tipo", ""), 0)
        if p.jugador == player:
            total += val
        else:
            total -= val
    return total


def _generate_moves_for_player(board, player: str):
    for p in board.get_all_pieces():
        if getattr(p, "jugador", None) != player:
            continue
        if getattr(board, "mode", "") in ("hex", "circular", "triangular"):
            moves = board.legal_moves(p)
        else:
            moves = p.movimientos_legales(board)
        for m in moves:
            yield (p, m)


def _apply(board, move):
    piece, dst = move
    orig = piece.pos
    captured = board.get_piece(dst)
    # Ejecutar
    if getattr(board, "mode", "") in ("hex", "circular", "triangular"):
        board.move_piece(piece, dst)
    else:
        board.move_piece(piece, dst)
    return orig, captured


def _undo(board, piece, orig, dst, captured):
    # Deshacer moviendo con restauración directa del grid
    # Quitar pieza del destino
    board._grid.pop(dst, None)
    # Restaurar capturada si existía
    if captured is not None:
        board._grid[dst] = captured
    # Volver a origen
    board._grid[orig] = piece
    piece.pos = orig


def minimax(board, depth: int, alpha: int, beta: int, maximizing_player: bool, player: str):
    # Evaluación base
    if depth == 0:
        return evaluate(board, player), None

    # Determinar quién mueve en este nodo: en este esquema alternamos
    movers: List[Tuple[object, object]] = []
    if maximizing_player:
        movers = list(_generate_moves_for_player(board, player))
    else:
        # Minimiza: todos los oponentes como un bloque
        # Reúne movimientos de cualquier no-player
        opp_moves: List[Tuple[object, object]] = []
        seen_colors = set()
        for p in board.get_all_pieces():
            color = getattr(p, "jugador", None)
            if color == player:
                continue
            if getattr(board, "mode", "") in ("hex", "circular", "triangular"):
                moves = board.legal_moves(p)
            else:
                moves = p.movimientos_legales(board)
            for m in moves:
                opp_moves.append((p, m))
            seen_colors.add(color)
        movers = opp_moves

    if not movers:
        # Sin movimientos: eval
        return evaluate(board, player), None

    best_move = None
    if maximizing_player:
        value = -10**9
        for move in movers:
            piece, dst = move
            orig, captured = _apply(board, move)
            score, _ = minimax(board, depth - 1, alpha, beta, False, player)
            _undo(board, piece, orig, dst, captured)
            if score > value:
                value = score
                best_move = move
            alpha = max(alpha, value)
            if beta <= alpha:
                break
        return value, best_move
    else:
        value = 10**9
        for move in movers:
            piece, dst = move
            orig, captured = _apply(board, move)
            score, _ = minimax(board, depth - 1, alpha, beta, True, player)
            _undo(board, piece, orig, dst, captured)
            if score < value:
                value = score
                best_move = move
            beta = min(beta, value)
            if beta <= alpha:
                break
        return value, best_move


def choose_move(board, player: str):
    # Profundidad por defecto 2
    _, move = minimax(board, depth=2, alpha=-10**9, beta=10**9, maximizing_player=True, player=player)
    return move
