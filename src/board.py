"""
Visualización de tableros para Three Chess usando Pygame.

Incluye:
- Board (base)
- HexBoard: celdas hexagonales con coords cúbicas (x,y,z), x+y+z=0
- CircularBoard: grilla polar 24x12 dividida en 3 sectores de 120°
- TriangularBoard: 3 triángulos equiláteros unidos al centro

No hay lógica de juego, solo dibujo.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import pygame


Color = Tuple[int, int, int]


@dataclass
class Board:
    mode: str

    def generate_cells(self) -> None:  # pragma: no cover - visual
        raise NotImplementedError

    def draw(self, surface: pygame.Surface) -> None:  # pragma: no cover - visual
        raise NotImplementedError


class HexBoard(Board):
    def __init__(self, radius: int = 4) -> None:
        super().__init__(mode="hex")
        self.radius = radius
        self.cells: List[Tuple[int, int, int]] = []  # lista de cubos (x,y,z)
        self._cell_set = set()
        self._grid: Dict[Tuple[int, int, int], object] = {}
        self._sprite_cache: Dict[Tuple[str, str, int], pygame.Surface] = {}
        self.generate_cells()

    def generate_cells(self) -> None:
        r = self.radius
        cells: List[Tuple[int, int, int]] = []
        for x in range(-r, r + 1):
            for y in range(-r, r + 1):
                z = -x - y
                if -r <= z <= r:
                    cells.append((x, y, z))
        self.cells = cells
        self._cell_set = set(cells)

    # Conversiones
    @staticmethod
    def _cube_to_axial(cube: Tuple[int, int, int]) -> Tuple[int, int]:
        x, y, z = cube
        return x, z

    @staticmethod
    def _axial_to_cube(q: int, r: int) -> Tuple[int, int, int]:
        return (q, -q - r, r)

    @staticmethod
    def _axial_to_pixel(q: int, r: int, size: float, center: Tuple[float, float]) -> Tuple[float, float]:
        # Hex de punta arriba (pointy-top)
        x = size * math.sqrt(3) * (q + r / 2.0)
        y = size * 1.5 * r
        return center[0] + x, center[1] + y

    @staticmethod
    def _pixel_to_axial(px: float, py: float, size: float, center: Tuple[float, float]) -> Tuple[int, int]:
        # Inversa de axial_to_pixel con redondeo a cubo
        x = (px - center[0]) / size
        y = (py - center[1]) / size
        qf = (math.sqrt(3) / 3.0) * x - (1.0 / 3.0) * y
        rf = (2.0 / 3.0) * y
        # a cubo fraccional
        xf = qf
        zf = rf
        yf = -xf - zf
        rx, ry, rz = HexBoard._cube_round(xf, yf, zf)
        return rx, rz

    @staticmethod
    def _cube_round(x: float, y: float, z: float) -> Tuple[int, int, int]:
        rx, ry, rz = round(x), round(y), round(z)
        dx, dy, dz = abs(rx - x), abs(ry - y), abs(rz - z)
        if dx > dy and dx > dz:
            rx = -ry - rz
        elif dy > dz:
            ry = -rx - rz
        else:
            rz = -rx - ry
        return int(rx), int(ry), int(rz)

    @staticmethod
    def _hex_corners(center: Tuple[float, float], size: float) -> List[Tuple[int, int]]:
        cx, cy = center
        corners: List[Tuple[int, int]] = []
        for i in range(6):
            angle = math.radians(60 * i - 30)  # pointy-top
            px = cx + size * math.cos(angle)
            py = cy + size * math.sin(angle)
            corners.append((int(px), int(py)))
        return corners

    # API de piezas
    def is_on_board(self, cube: Tuple[int, int, int]) -> bool:
        return cube in self._cell_set

    def _norm_coord(self, coord: Tuple[int, ...]) -> Tuple[int, int, int]:
        if len(coord) == 3:
            return coord[0], coord[1], coord[2]
        elif len(coord) == 2:
            return self._axial_to_cube(coord[0], coord[1])
        else:
            raise ValueError("Coordenada inválida")

    def place_piece(self, piece, coord: Tuple[int, ...]) -> None:
        cube = self._norm_coord(coord)
        if not self.is_on_board(cube):
            raise ValueError("Posición fuera del tablero hex")
        if cube in self._grid:
            raise ValueError("Casilla ocupada")
        self._grid[cube] = piece
        piece.pos = cube

    def move_piece(self, piece, new_coord: Tuple[int, ...]):
        target = self._norm_coord(new_coord)
        if not self.is_on_board(target):
            raise ValueError("Movimiento fuera del tablero hex")
        orig = piece.pos
        if orig is None or self._grid.get(orig) is not piece:
            raise ValueError("La pieza no está ubicada en el tablero hex")
        captured = self._grid.get(target)
        if captured is not None and getattr(captured, "jugador", None) == piece.jugador:
            raise ValueError("No se puede capturar pieza propia")
        self._grid.pop(orig, None)
        self._grid[target] = piece
        piece.pos = target
        return captured

    def get_piece(self, coord: Tuple[int, ...]):
        cube = self._norm_coord(coord)
        return self._grid.get(cube)

    def is_empty(self, coord: Tuple[int, ...]) -> bool:
        return self.get_piece(coord) is None

    def get_all_pieces(self):
        return list(self._grid.values())

    def find_king(self, jugador: str):
        for p in self._grid.values():
            if getattr(p, "tipo", None) == "king" and getattr(p, "jugador", None) == jugador:
                return p
        return None

    # Geometría y layout
    def _layout(self, surface: pygame.Surface) -> Tuple[Tuple[float, float], float]:
        w, h = surface.get_size()
        center = (w / 2.0, h / 2.0)
        r = self.radius
        margin = 30
        max_w = (math.sqrt(3) * (2 * r + 1) + math.sqrt(3) / 2)
        max_h = (1.5 * (2 * r + 1) + 0.5)
        size = min((w - 2 * margin) / max_w, (h - 2 * margin) / max_h)
        return center, size

    def coord_from_mouse(self, surface: pygame.Surface, pos: Tuple[int, int]):
        mx, my = pos
        center, size = self._layout(surface)
        q, r = self._pixel_to_axial(mx, my, size, center)
        cube = self._axial_to_cube(q, r)
        return cube if cube in self._cell_set else None

    # Direcciones y movimientos
    @property
    def directions(self) -> List[Tuple[int, int, int]]:
        # 6 direcciones principales (axial) como cubo
        dirs_ax = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]
        return [self._axial_to_cube(q, r) for q, r in dirs_ax]

    def _add_cube(self, a: Tuple[int, int, int], b: Tuple[int, int, int]) -> Tuple[int, int, int]:
        return a[0] + b[0], a[1] + b[1], a[2] + b[2]

    def _slide_moves(self, start: Tuple[int, int, int], dir_cube: Tuple[int, int, int], jugador: str) -> List[Tuple[int, int, int]]:
        res = []
        cur = self._add_cube(start, dir_cube)
        while self.is_on_board(cur):
            p = self._grid.get(cur)
            if p is None:
                res.append(cur)
            else:
                if p.jugador != jugador:
                    res.append(cur)
                break
            cur = self._add_cube(cur, dir_cube)
        return res

    def _zigzag_moves(self, start: Tuple[int, int, int], pair: Tuple[Tuple[int, int, int], Tuple[int, int, int]], jugador: str) -> List[Tuple[int, int, int]]:
        res = []
        cur = start
        toggle = 0
        while True:
            step = pair[toggle]
            nxt = self._add_cube(cur, step)
            if not self.is_on_board(nxt):
                break
            p = self._grid.get(nxt)
            if p is None:
                res.append(nxt)
                cur = nxt
                toggle = 1 - toggle
                continue
            else:
                if p.jugador != jugador:
                    res.append(nxt)
                break
        return res

    def _knight_offsets(self) -> List[Tuple[int, int, int]]:
        # Todas las permutaciones de (±2, ∓1, ∓1)
        offs = []
        for s in (+2, -2):
            for perm in [(0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)]:
                v = [0, 0, 0]
                v[perm[0]] = s
                v[perm[1]] = -s // 2  # si s=2 -> -1; si s=-2 -> 1
                v[perm[2]] = -s // 2
                offs.append((v[0], v[1], v[2]))
        # Quitar duplicados
        uniq = list(dict.fromkeys(offs))
        return uniq

    def legal_moves(self, piece) -> List[Tuple[int, int, int]]:
        if piece.pos is None:
            return []
        pos = piece.pos
        t = piece.tipo
        j = piece.jugador
        moves: List[Tuple[int, int, int]] = []

        dirs = self.directions

        if t == "rook":
            for d in dirs:
                moves.extend(self._slide_moves(pos, d, j))
        elif t == "bishop":
            # 6 pares zigzag (equivalen a 3 familias)
            pairs = [(dirs[i], dirs[(i + 1) % 6]) for i in range(6)]
            for pr in pairs:
                moves.extend(self._zigzag_moves(pos, pr, j))
        elif t == "queen":
            for d in dirs:
                moves.extend(self._slide_moves(pos, d, j))
            pairs = [(dirs[i], dirs[(i + 1) % 6]) for i in range(6)]
            for pr in pairs:
                moves.extend(self._zigzag_moves(pos, pr, j))
        elif t == "king":
            for d in dirs:
                nxt = self._add_cube(pos, d)
                if self.is_on_board(nxt) and (self._grid.get(nxt) is None or self._grid.get(nxt).jugador != j):
                    moves.append(nxt)
        elif t == "knight":
            for dx, dy, dz in self._knight_offsets():
                nxt = (pos[0] + dx, pos[1] + dy, pos[2] + dz)
                if self.is_on_board(nxt):
                    p = self._grid.get(nxt)
                    if p is None or p.jugador != j:
                        moves.append(nxt)
        elif t == "pawn":
            # Direcciones por jugador
            # forward index en axial dirs
            axial_dirs = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]
            fwd_map = {
                "black": (0, 1),   # (q,r) para abajo en pantalla
                "white": (-1, 0),  # desde q=+R hacia centro
                "green": (1, 0),   # desde q=-R hacia centro
            }
            fq, fr = fwd_map.get(j, (0, 1))
            fwd = self._axial_to_cube(fq, fr)
            # capturas son vecinos alrededor del forward (+/-1 en lista de dirs)
            f_idx = axial_dirs.index((fq, fr))
            cap_ax = [axial_dirs[(f_idx - 1) % 6], axial_dirs[(f_idx + 1) % 6]]
            cap_dirs = [self._axial_to_cube(q, r) for q, r in cap_ax]

            step = self._add_cube(pos, fwd)
            if self.is_on_board(step) and self._grid.get(step) is None:
                moves.append(step)
            for cd in cap_dirs:
                tgt = self._add_cube(pos, cd)
                if self.is_on_board(tgt):
                    p = self._grid.get(tgt)
                    if p is not None and p.jugador != j:
                        moves.append(tgt)
        return moves

    # Inicialización de ejércitos (adaptada)
    def setup_initial_armies(self) -> None:
        from .pieces import King, Queen, Rook, Bishop, Knight, Pawn  # type: ignore
        self._grid.clear()
        R = self.radius

        def edge_positions_on_r(val: int) -> List[Tuple[int, int, int]]:
            # r = val (axial), q en [-R, R]
            res = []
            for q in range(-R, R + 1):
                cube = self._axial_to_cube(q, val)
                if self.is_on_board(cube):
                    res.append(cube)
            return res

        def edge_positions_on_q(val: int) -> List[Tuple[int, int, int]]:
            res = []
            for r_ax in range(-R, R + 1):
                cube = self._axial_to_cube(val, r_ax)
                if self.is_on_board(cube):
                    res.append(cube)
            return res

        # Edges: black en r=-R; white en q=+R; green en q=-R
        black_back = edge_positions_on_r(-R)
        white_back = edge_positions_on_q(+R)
        green_back = edge_positions_on_q(-R)

        def center_segment(cells: List[Tuple[int, int, int]], length: int = 8) -> List[Tuple[int, int, int]]:
            cells_ax = [self._cube_to_axial(c) for c in cells]
            # Ordenar por q luego r para consistencia
            cells_sorted = [c for _, c in sorted(zip(cells_ax, cells), key=lambda x: (x[0][0], x[0][1]))]
            n = len(cells_sorted)
            start = max(0, (n - length) // 2)
            return cells_sorted[start:start + length]

        lineup = [Rook, Knight, Bishop, Queen, King, Bishop, Knight, Rook]

        # Black
        b_cells = center_segment(black_back, 8)
        for cls, cube in zip(lineup, b_cells):
            self.place_piece(cls("black"), cube)
        # Pawns in front (towards +r): r = -R+1 aligned by q of back
        pawn_row = {self._cube_to_axial(c)[0]: self._axial_to_cube(self._cube_to_axial(c)[0], -R + 1) for c in b_cells}
        for q, cube in pawn_row.items():
            if self.get_piece(cube) is None:
                self.place_piece(Pawn("black"), cube)

        # White
        w_cells = center_segment(white_back, 8)
        for cls, cube in zip(lineup, w_cells):
            self.place_piece(cls("white"), cube)
        pawn_row = {self._cube_to_axial(c)[1]: self._axial_to_cube(R - 1, self._cube_to_axial(c)[1]) for c in w_cells}
        for r_ax, cube in pawn_row.items():
            if self.get_piece(cube) is None:
                self.place_piece(Pawn("white"), cube)

        # Green
        g_cells = center_segment(green_back, 8)
        for cls, cube in zip(lineup, g_cells):
            self.place_piece(cls("green"), cube)
        pawn_row = {self._cube_to_axial(c)[1]: self._axial_to_cube(-R + 1, self._cube_to_axial(c)[1]) for c in g_cells}
        for r_ax, cube in pawn_row.items():
            if self.get_piece(cube) is None:
                self.place_piece(Pawn("green"), cube)

    # Sprites
    def _load_sprite(self, jugador: str, tipo: str, size_px: int):
        key = (jugador, tipo, size_px)
        if key in self._sprite_cache:
            return self._sprite_cache[key]
        path = f"assets/pieces/{jugador}_{tipo}.png"
        try:
            img = pygame.image.load(path).convert_alpha()
            surf = pygame.transform.smoothscale(img, (size_px, size_px))
            self._sprite_cache[key] = surf
            return surf
        except Exception:
            return None

    def draw(self, surface: pygame.Surface) -> None:
        w, h = surface.get_size()
        center, size = self._layout(surface)

        light: Color = (220, 220, 220)
        dark: Color = (120, 120, 120)

        # Celdas
        for cube in self.cells:
            q, r_ax = self._cube_to_axial(cube)
            px, py = self._axial_to_pixel(q, r_ax, size, center)
            corners = self._hex_corners((px, py), size * 0.98)
            color = light if (q + r_ax) % 2 == 0 else dark
            pygame.draw.polygon(surface, color, corners)
            pygame.draw.polygon(surface, (50, 50, 50), corners, width=1)

        # Sprites
        sprite_size = int(min(2 * size, math.sqrt(3) * size) * 0.7)
        for cube, piece in self._grid.items():
            q, r_ax = self._cube_to_axial(cube)
            px, py = self._axial_to_pixel(q, r_ax, size, center)
            spr = self._load_sprite(piece.jugador, piece.tipo, sprite_size)
            if spr is not None:
                rect = spr.get_rect(center=(int(px), int(py)))
                surface.blit(spr, rect)

    def center_of(self, surface: pygame.Surface, cube: Tuple[int, int, int]) -> Tuple[int, int]:
        center, size = self._layout(surface)
        q, r_ax = self._cube_to_axial(cube)
        px, py = self._axial_to_pixel(q, r_ax, size, center)
        return int(px), int(py)


class CircularBoard(Board):
    def __init__(self, angles: int = 24, rings: int = 12) -> None:
        super().__init__(mode="circular")
        self.angles = angles
        self.rings = rings
        self.cells: List[Tuple[int, int]] = []  # (theta, r)
        self._grid: Dict[Tuple[int, int], object] = {}
        self._sprite_cache: Dict[Tuple[str, str, int], pygame.Surface] = {}
        self.generate_cells()

    def generate_cells(self) -> None:
        self.cells = [(a, r) for r in range(self.rings) for a in range(self.angles)]

    # API piezas
    def is_on_board(self, coord: Tuple[int, int]) -> bool:
        a, r = coord
        return 0 <= r < self.rings and 0 <= a < self.angles

    def _norm_coord(self, coord: Tuple[int, ...]) -> Tuple[int, int]:
        if len(coord) != 2:
            raise ValueError("Coordenada circular inválida")
        a, r = coord
        a %= self.angles
        return a, r

    def place_piece(self, piece, coord: Tuple[int, ...]) -> None:
        a, r = self._norm_coord(coord)
        if not self.is_on_board((a, r)):
            raise ValueError("Posición fuera del tablero circular")
        if (a, r) in self._grid:
            raise ValueError("Casilla ocupada")
        self._grid[(a, r)] = piece
        piece.pos = (a, r)

    def move_piece(self, piece, new_coord: Tuple[int, ...]):
        a, r = self._norm_coord(new_coord)
        if not self.is_on_board((a, r)):
            raise ValueError("Movimiento fuera del tablero circular")
        orig = piece.pos
        if orig is None or self._grid.get(orig) is not piece:
            raise ValueError("La pieza no está en el tablero circular")
        captured = self._grid.get((a, r))
        if captured is not None and getattr(captured, "jugador", None) == piece.jugador:
            raise ValueError("No se puede capturar pieza propia")
        self._grid.pop(orig, None)
        self._grid[(a, r)] = piece
        piece.pos = (a, r)
        return captured

    def get_piece(self, coord: Tuple[int, ...]):
        a, r = self._norm_coord(coord)
        return self._grid.get((a, r))

    def is_empty(self, coord: Tuple[int, ...]) -> bool:
        return self.get_piece(coord) is None

    def get_all_pieces(self):
        return list(self._grid.values())

    def find_king(self, jugador: str):
        for p in self._grid.values():
            if getattr(p, "tipo", None) == "king" and getattr(p, "jugador", None) == jugador:
                return p
        return None

    # Layout y conversión
    def _layout(self, surface: pygame.Surface):
        w, h = surface.get_size()
        cx, cy = w / 2.0, h / 2.0
        min_dim = min(w, h)
        inner = min_dim * 0.10
        outer = min_dim * 0.48
        ring_w = (outer - inner) / self.rings
        dtheta = (2 * math.pi) / self.angles
        return (cx, cy), inner, outer, ring_w, dtheta

    def coord_from_mouse(self, surface: pygame.Surface, pos: Tuple[int, int]):
        (cx, cy), inner, outer, ring_w, dtheta = self._layout(surface)
        mx, my = pos
        dx, dy = mx - cx, my - cy
        rlen = math.hypot(dx, dy)
        if not (inner <= rlen <= outer):
            return None
        r_idx = int((rlen - inner) // ring_w)
        theta = math.atan2(dy, dx)
        if theta < 0:
            theta += 2 * math.pi
        a_idx = int(theta // dtheta) % self.angles
        return (a_idx, r_idx)

    def center_of(self, surface: pygame.Surface, coord: Tuple[int, int]) -> Tuple[int, int]:
        (cx, cy), inner, outer, ring_w, dtheta = self._layout(surface)
        a, r = coord
        r_mid = inner + r * ring_w + ring_w / 2.0
        theta_mid = (a + 0.5) * dtheta
        return int(cx + r_mid * math.cos(theta_mid)), int(cy + r_mid * math.sin(theta_mid))

    # Movimientos
    def _slide_ang(self, start: Tuple[int, int], jugador: str, delta: int) -> List[Tuple[int, int]]:
        a, r = start
        res = []
        for step in range(1, self.angles + 1):
            na = (a + delta * step) % self.angles
            tgt = (na, r)
            p = self._grid.get(tgt)
            if p is None:
                res.append(tgt)
            else:
                if p.jugador != jugador:
                    res.append(tgt)
                break
        return res

    def _slide_rad(self, start: Tuple[int, int], jugador: str, delta: int) -> List[Tuple[int, int]]:
        a, r = start
        res = []
        nr = r + delta
        while 0 <= nr < self.rings:
            tgt = (a, nr)
            p = self._grid.get(tgt)
            if p is None:
                res.append(tgt)
            else:
                if p.jugador != jugador:
                    res.append(tgt)
                break
            nr += delta
        return res

    def _slide_diag(self, start: Tuple[int, int], jugador: str, dr: int, da: int) -> List[Tuple[int, int]]:
        a, r = start
        res = []
        na, nr = a + da, r + dr
        while 0 <= nr < self.rings:
            na %= self.angles
            tgt = (na, nr)
            p = self._grid.get(tgt)
            if p is None:
                res.append(tgt)
            else:
                if p.jugador != jugador:
                    res.append(tgt)
                break
            na += da
            nr += dr
        return res

    def legal_moves(self, piece) -> List[Tuple[int, int]]:
        if piece.pos is None:
            return []
        a, r = piece.pos
        j = piece.jugador
        t = piece.tipo
        moves: List[Tuple[int, int]] = []

        if t == "rook":
            moves += self._slide_ang((a, r), j, +1)
            moves += self._slide_ang((a, r), j, -1)
            moves += self._slide_rad((a, r), j, +1)
            moves += self._slide_rad((a, r), j, -1)
        elif t == "bishop":
            for dr, da in [(-1, -1), (-1, +1), (+1, -1), (+1, +1)]:
                moves += self._slide_diag((a, r), j, dr, da)
        elif t == "queen":
            moves += self._slide_ang((a, r), j, +1)
            moves += self._slide_ang((a, r), j, -1)
            moves += self._slide_rad((a, r), j, +1)
            moves += self._slide_rad((a, r), j, -1)
            for dr, da in [(-1, -1), (-1, +1), (+1, -1), (+1, +1)]:
                moves += self._slide_diag((a, r), j, dr, da)
        elif t == "king":
            for dr in (-1, 0, 1):
                for da in (-1, 0, 1):
                    if dr == 0 and da == 0:
                        continue
                    na = (a + da) % self.angles
                    nr = r + dr
                    if 0 <= nr < self.rings:
                        p = self._grid.get((na, nr))
                        if p is None or p.jugador != j:
                            moves.append((na, nr))
        elif t == "knight":
            offs = [(+2, +1), (+2, -1), (-2, +1), (-2, -1), (+1, +2), (-1, +2), (+1, -2), (-1, -2)]
            for dr, da in offs:
                nr = r + dr
                if 0 <= nr < self.rings:
                    na = (a + da) % self.angles
                    p = self._grid.get((na, nr))
                    if p is None or p.jugador != j:
                        moves.append((na, nr))
        elif t == "pawn":
            # Todos los peones avanzan hacia el centro (r-1)
            nr = r - 1
            if 0 <= nr < self.rings and self._grid.get((a, nr)) is None:
                moves.append((a, nr))
            for da in (-1, +1):
                na = (a + da) % self.angles
                p = self._grid.get((na, nr)) if 0 <= nr < self.rings else None
                if p is not None and p.jugador != j:
                    moves.append((na, nr))

        return moves

    # Inicialización
    def setup_initial_armies(self) -> None:
        from .pieces import King, Queen, Rook, Bishop, Knight, Pawn  # type: ignore
        self._grid.clear()
        # Sectores: 3 sectores de 120°: 0..7, 8..15, 16..23
        sectors = {
            "white": list(range(0, 8)),
            "black": list(range(8, 16)),
            "green": list(range(16, 24)),
        }
        back_r = self.rings - 1
        pawn_r = self.rings - 2
        lineup = [Rook, Knight, Bishop, Queen, King, Bishop, Knight, Rook]
        for color, cols in sectors.items():
            for cls, a in zip(lineup, cols):
                self.place_piece(cls(color), (a, back_r))
            for a in cols:
                if self.get_piece((a, pawn_r)) is None:
                    self.place_piece(Pawn(color), (a, pawn_r))

    # Sprites y dibujo
    def _load_sprite(self, jugador: str, tipo: str, size_px: int):
        key = (jugador, tipo, size_px)
        if key in self._sprite_cache:
            return self._sprite_cache[key]
        path = f"assets/pieces/{jugador}_{tipo}.png"
        try:
            img = pygame.image.load(path).convert_alpha()
            surf = pygame.transform.smoothscale(img, (size_px, size_px))
            self._sprite_cache[key] = surf
            return surf
        except Exception:
            return None

    def draw(self, surface: pygame.Surface) -> None:
        (cx, cy), inner, outer, ring_w, dtheta = self._layout(surface)

        light: Color = (215, 215, 215)
        dark: Color = (110, 110, 110)

        # Celdas
        for a, r in self.cells:
            theta0 = dtheta * a
            theta1 = dtheta * (a + 1)
            R0 = inner + r * ring_w
            R1 = inner + (r + 1) * ring_w

            p0 = (cx + R0 * math.cos(theta0), cy + R0 * math.sin(theta0))
            p1 = (cx + R0 * math.cos(theta1), cy + R0 * math.sin(theta1))
            p2 = (cx + R1 * math.cos(theta1), cy + R1 * math.sin(theta1))
            p3 = (cx + R1 * math.cos(theta0), cy + R1 * math.sin(theta0))

            color = light if (a + r) % 2 == 0 else dark
            pygame.draw.polygon(surface, color, [p0, p1, p2, p3])
            pygame.draw.polygon(surface, (50, 50, 50), [p0, p1, p2, p3], width=1)

        # Sprites
        # Tamaño de sprite relativo a ancho de celda
        cell_w = min(ring_w, inner * dtheta)
        sprite_size = int(cell_w * 0.9)
        for (a, r), piece in self._grid.items():
            x, y = self.center_of(surface, (a, r))
            spr = self._load_sprite(piece.jugador, piece.tipo, sprite_size)
            if spr is not None:
                rect = spr.get_rect(center=(x, y))
                surface.blit(spr, rect)


class TriangularBoard(Board):
    def __init__(self, rings: int = 8) -> None:
        super().__init__(mode="triangular")
        self.rings = rings
        self.cells: List[Tuple[int, int, int]] = []  # (sector, row, col)
        self._grid: Dict[Tuple[int, int, int], object] = {}
        self._sprite_cache: Dict[Tuple[str, str, int], pygame.Surface] = {}
        self.generate_cells()

    def generate_cells(self) -> None:
        cells: List[Tuple[int, int, int]] = []
        for s in range(3):
            for r in range(self.rings):
                for c in range(r + 1):
                    cells.append((s, r, c))
        self.cells = cells

    # API piezas
    def is_on_board(self, coord: Tuple[int, int, int]) -> bool:
        s, r, c = coord
        return 0 <= s < 3 and 0 <= r < self.rings and 0 <= c <= r

    def _norm_coord(self, coord: Tuple[int, ...]) -> Tuple[int, int, int]:
        if len(coord) != 3:
            raise ValueError("Coordenada triangular inválida")
        s, r, c = coord
        return int(s), int(r), int(c)

    def place_piece(self, piece, coord: Tuple[int, ...]) -> None:
        s, r, c = self._norm_coord(coord)
        if not self.is_on_board((s, r, c)):
            raise ValueError("Posición fuera del tablero triangular")
        if (s, r, c) in self._grid:
            raise ValueError("Casilla ocupada")
        self._grid[(s, r, c)] = piece
        piece.pos = (s, r, c)

    def move_piece(self, piece, new_coord: Tuple[int, ...]):
        s, r, c = self._norm_coord(new_coord)
        if not self.is_on_board((s, r, c)):
            raise ValueError("Movimiento fuera del tablero triangular")
        orig = piece.pos
        if orig is None or self._grid.get(orig) is not piece:
            raise ValueError("La pieza no está en el tablero triangular")
        captured = self._grid.get((s, r, c))
        if captured is not None and getattr(captured, "jugador", None) == piece.jugador:
            raise ValueError("No se puede capturar pieza propia")
        self._grid.pop(orig, None)
        self._grid[(s, r, c)] = piece
        piece.pos = (s, r, c)
        return captured

    def get_piece(self, coord: Tuple[int, ...]):
        s, r, c = self._norm_coord(coord)
        return self._grid.get((s, r, c))

    def is_empty(self, coord: Tuple[int, ...]) -> bool:
        return self.get_piece(coord) is None

    def get_all_pieces(self):
        return list(self._grid.values())

    def find_king(self, jugador: str):
        for p in self._grid.values():
            if getattr(p, "tipo", None) == "king" and getattr(p, "jugador", None) == jugador:
                return p
        return None

    # Layout / geometría
    def _layout(self, surface: pygame.Surface):
        w, h = surface.get_size()
        cx, cy = w / 2.0, h / 2.0
        min_dim = min(w, h)
        side = (min_dim / (self.rings * 2.4))
        htri = side * math.sqrt(3) / 2.0
        return (cx, cy), side, htri

    def _cell_polygon(self, surface: pygame.Surface, coord: Tuple[int, int, int]) -> List[Tuple[float, float]]:
        (cx, cy), side, htri = self._layout(surface)
        s, row, col = coord
        theta = s * (2 * math.pi / 3.0)
        ux, uy = math.cos(theta), math.sin(theta)
        vx, vy = -math.sin(theta), math.cos(theta)

        apex_center_x = cx + ux * (row * htri)
        apex_center_y = cy + uy * (row * htri)
        base_center_x = cx + ux * (row * htri + htri)
        base_center_y = cy + uy * (row * htri + htri)
        offset = (col - row / 2.0) * side

        ax = apex_center_x + vx * offset
        ay = apex_center_y + vy * offset
        blx = base_center_x + vx * (offset - side / 2.0)
        bly = base_center_y + vy * (offset - side / 2.0)
        brx = base_center_x + vx * (offset + side / 2.0)
        bry = base_center_y + vy * (offset + side / 2.0)
        return [(ax, ay), (brx, bry), (blx, bly)]

    def center_of(self, surface: pygame.Surface, coord: Tuple[int, int, int]) -> Tuple[int, int]:
        poly = self._cell_polygon(surface, coord)
        x = int(sum(p[0] for p in poly) / 3.0)
        y = int(sum(p[1] for p in poly) / 3.0)
        return x, y

    def coord_from_mouse(self, surface: pygame.Surface, pos: Tuple[int, int]):
        x, y = pos
        # Chequeo por punto en triángulo (barycentric)
        def point_in_triangle(pt, tri):
            (x1, y1), (x2, y2), (x3, y3) = tri
            denom = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
            if denom == 0:
                return False
            a = ((y2 - y3) * (x - x3) + (x3 - x2) * (y - y3)) / denom
            b = ((y3 - y1) * (x - x3) + (x1 - x3) * (y - y3)) / denom
            c = 1 - a - b
            return 0 <= a <= 1 and 0 <= b <= 1 and 0 <= c <= 1

        for coord in self.cells:
            tri = self._cell_polygon(surface, coord)
            if point_in_triangle((x, y), tri):
                return coord
        return None

    # Movimientos
    def _slide(self, start: Tuple[int, int, int], jugador: str, dr: int, dc: int) -> List[Tuple[int, int, int]]:
        s, r, c = start
        res = []
        nr, nc = r + dr, c + dc
        while 0 <= nr < self.rings and 0 <= nc <= nr:
            tgt = (s, nr, nc)
            p = self._grid.get(tgt)
            if p is None:
                res.append(tgt)
            else:
                if p.jugador != jugador:
                    res.append(tgt)
                break
            nr += dr
            nc += dc
        return res

    def legal_moves(self, piece) -> List[Tuple[int, int, int]]:
        if piece.pos is None:
            return []
        s, r, c = piece.pos
        j = piece.jugador
        t = piece.tipo
        moves: List[Tuple[int, int, int]] = []

        # Rook: filas (0,±1), radial (±1,0) y (±1,±1)
        if t == "rook":
            for dr, dc in [(0, 1), (0, -1), (1, 0), (1, 1), (-1, 0), (-1, -1)]:
                moves += self._slide((s, r, c), j, dr, dc)
        elif t == "bishop":
            # Diagonal restante: (±1, ∓1)
            for dr, dc in [(1, -1), (-1, 1)]:
                moves += self._slide((s, r, c), j, dr, dc)
        elif t == "queen":
            for dr, dc in [(0, 1), (0, -1), (1, 0), (1, 1), (-1, 0), (-1, -1), (1, -1), (-1, 1)]:
                moves += self._slide((s, r, c), j, dr, dc)
        elif t == "king":
            for dr, dc in [(0, 1), (0, -1), (1, 0), (1, 1), (-1, 0), (-1, -1), (1, -1), (-1, 1)]:
                nr, nc = r + dr, c + dc
                if 0 <= nr < self.rings and 0 <= nc <= nr:
                    p = self._grid.get((s, nr, nc))
                    if p is None or p.jugador != j:
                        moves.append((s, nr, nc))
        elif t == "knight":
            # Offsets aproximados para triángulo
            offs = [(2, 0), (2, 1), (1, 2), (-2, 0), (-2, -1), (-1, -2), (1, -1), (-1, 1)]
            for dr, dc in offs:
                nr, nc = r + dr, c + dc
                if 0 <= nr < self.rings and 0 <= nc <= nr:
                    p = self._grid.get((s, nr, nc))
                    if p is None or p.jugador != j:
                        moves.append((s, nr, nc))
        elif t == "pawn":
            # Hacia el centro: r-1; capturas: (r-1,c) y (r-1,c-1)
            nr = r - 1
            for dc in (0, -1):
                nc = c + dc
                if 0 <= nr < self.rings and 0 <= nc <= nr:
                    if dc == 0:
                        if self._grid.get((s, nr, nc)) is None:
                            moves.append((s, nr, nc))
                    else:
                        p = self._grid.get((s, nr, nc))
                        if p is not None and p.jugador != j:
                            moves.append((s, nr, nc))
        return moves

    # Inicialización
    def setup_initial_armies(self) -> None:
        from .pieces import King, Queen, Rook, Bishop, Knight, Pawn  # type: ignore
        self._grid.clear()
        back = self.rings - 1
        pawns = self.rings - 2
        lineup = [Rook, Knight, Bishop, Queen, King, Bishop, Knight, Rook]
        L = len(lineup)
        for s in range(3):
            # Centrar lineup de 8 en una fila de longitud 'rings'
            start = max(0, (self.rings - L) // 2)
            for i, cls in enumerate(lineup):
                self.place_piece(cls(["white", "black", "green"][s]), (s, back, start + i))
            for c in range(pawns + 1):
                if self.get_piece((s, pawns, c)) is None:
                    self.place_piece(Pawn(["white", "black", "green"][s]), (s, pawns, c))

    # Sprites y dibujo
    def _load_sprite(self, jugador: str, tipo: str, size_px: int):
        key = (jugador, tipo, size_px)
        if key in self._sprite_cache:
            return self._sprite_cache[key]
        path = f"assets/pieces/{jugador}_{tipo}.png"
        try:
            img = pygame.image.load(path).convert_alpha()
            surf = pygame.transform.smoothscale(img, (size_px, size_px))
            self._sprite_cache[key] = surf
            return surf
        except Exception:
            return None

    def draw(self, surface: pygame.Surface) -> None:
        (cx, cy), side, htri = self._layout(surface)
        light: Color = (230, 230, 230)
        dark: Color = (125, 125, 125)
        # Celdas
        for s, row, col in self.cells:
            poly = self._cell_polygon(surface, (s, row, col))
            color = light if (s + row + col) % 2 == 0 else dark
            pygame.draw.polygon(surface, color, poly)
            pygame.draw.polygon(surface, (50, 50, 50), poly, width=1)
        # Sprites
        sprite_size = int(side * 0.9)
        for (s, r, c), piece in self._grid.items():
            cxp, cyp = self.center_of(surface, (s, r, c))
            spr = self._load_sprite(piece.jugador, piece.tipo, sprite_size)
            if spr is not None:
                rect = spr.get_rect(center=(cxp, cyp))
                surface.blit(spr, rect)


class SquareBoard(Board):
    def __init__(self, rows: int = 8, cols: int = 8) -> None:
        super().__init__(mode="square")
        self.rows = rows
        self.cols = cols
        # Mapa de posición a pieza
        self._grid: Dict[Tuple[int, int], object] = {}
        self._sprite_cache: Dict[Tuple[str, str, int], pygame.Surface] = {}

    # API de motor
    def generate_cells(self) -> None:  # No usado en square
        pass

    def is_on_board(self, pos: Tuple[int, int]) -> bool:
        r, c = pos
        return 0 <= r < self.rows and 0 <= c < self.cols

    def place_piece(self, piece, pos: Tuple[int, int]) -> None:
        if not self.is_on_board(pos):
            raise ValueError("Posición fuera del tablero")
        if pos in self._grid:
            # Permitimos capturas explícitas sólo vía move_piece
            raise ValueError("La casilla ya está ocupada")
        self._grid[pos] = piece
        piece.pos = pos

    def move_piece(self, piece, new_pos: Tuple[int, int]) -> Optional[object]:
        if not self.is_on_board(new_pos):
            raise ValueError("Movimiento fuera del tablero")
        old_pos = piece.pos
        if old_pos is None or self._grid.get(old_pos) is not piece:
            raise ValueError("La pieza no está en el tablero")
        captured = self._grid.get(new_pos)
        if captured is not None and getattr(captured, "jugador", None) == piece.jugador:
            raise ValueError("No se puede capturar pieza propia")
        # Ejecutar movimiento
        self._grid.pop(old_pos, None)
        self._grid[new_pos] = piece
        piece.pos = new_pos
        return captured

    def is_empty(self, pos: Tuple[int, int]) -> bool:
        return self._grid.get(pos) is None

    def get_piece(self, pos: Tuple[int, int]):
        return self._grid.get(pos)

    def get_all_pieces(self):
        return list(self._grid.values())

    def find_king(self, jugador: str):
        for p in self._grid.values():
            if getattr(p, "tipo", None) == "king" and getattr(p, "jugador", None) == jugador:
                return p
        return None

    # Dibujo
    def _load_sprite(self, jugador: str, tipo: str, size: int) -> Optional[pygame.Surface]:
        key = (jugador, tipo, size)
        if key in self._sprite_cache:
            return self._sprite_cache[key]
        # Ruta de assets
        base_paths = [
            ("assets/pieces", f"{jugador}_{tipo}.png"),
        ]
        surf: Optional[pygame.Surface] = None
        for base, name in base_paths:
            path = f"{base}/{name}"
            try:
                img = pygame.image.load(path).convert_alpha()
                surf = pygame.transform.smoothscale(img, (size, size))
                break
            except Exception:
                continue
        if surf is not None:
            self._sprite_cache[key] = surf
        return surf

    def center_of(self, surface: pygame.Surface, pos: Tuple[int, int]) -> Tuple[int, int, int, int]:
        w, h = surface.get_size()
        cell = min(w // self.cols, h // self.rows)
        ox = (w - cell * self.cols) // 2
        oy = (h - cell * self.rows) // 2
        r, c = pos
        rect = pygame.Rect(ox + c * cell, oy + r * cell, cell, cell)
        return rect.centerx, rect.centery, cell, ox

    def draw(self, surface: pygame.Surface, skip_piece=None, overlay: Tuple[pygame.Surface, Tuple[int,int]] | None = None) -> None:
        w, h = surface.get_size()
        cell = min(w // self.cols, h // self.rows)
        ox = (w - cell * self.cols) // 2
        oy = (h - cell * self.rows) // 2

        light: Color = (232, 235, 239)
        dark: Color = (125, 135, 150)

        # Casillas
        for r in range(self.rows):
            for c in range(self.cols):
                rect = pygame.Rect(ox + c * cell, oy + r * cell, cell, cell)
                color = light if (r + c) % 2 == 0 else dark
                pygame.draw.rect(surface, color, rect)

        # Piezas (sprites; fallback a letra si falta)
        font = pygame.font.Font(None, int(cell * 0.6))
        sym = {"king": "K", "queen": "Q", "rook": "R", "bishop": "B", "knight": "N", "pawn": "P"}
        color_map: Dict[str, Color] = {"white": (250, 250, 250), "black": (30, 30, 30), "green": (20, 140, 80)}
        for (r, c), piece in self._grid.items():
            if skip_piece is not None and piece is skip_piece:
                continue
            rect = pygame.Rect(ox + c * cell, oy + r * cell, cell, cell)
            tipo = getattr(piece, "tipo", "?")
            jugador = getattr(piece, "jugador", "white")
            sprite = self._load_sprite(jugador, tipo, int(cell * 0.9))
            if sprite is not None:
                sr = sprite.get_rect(center=rect.center)
                surface.blit(sprite, sr)
            else:
                label = sym.get(tipo, "?")
                txt = font.render(label, True, color_map.get(jugador, (255, 255, 255)))
                tr = txt.get_rect(center=rect.center)
                surface.blit(txt, tr)

        # Overlay animado
        if overlay is not None:
            spr, pos = overlay
            rect = spr.get_rect(center=pos)
            surface.blit(spr, rect)
