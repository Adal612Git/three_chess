import pygame

try:
    from .board import SquareBoard, HexBoard, CircularBoard, TriangularBoard
    from .pieces import King, Queen, Rook, Bishop, Knight, Pawn
    from .game_manager import GameManager
    from . import sound_manager as snd
    from . import score_manager as scores
except ImportError:
    from board import SquareBoard, HexBoard, CircularBoard, TriangularBoard
    from pieces import King, Queen, Rook, Bishop, Knight, Pawn
    from game_manager import GameManager
    import src.sound_manager as snd  # type: ignore
    import src.score_manager as scores  # type: ignore


WINDOW_SIZE = (800, 800)
BG_COLOR = (60, 60, 60)


# Animación de movimiento (debe estar definida antes de main())
def animate_move(screen: pygame.Surface, board, piece, dst_pos) -> None:
    try:
        clock = pygame.time.Clock()
        frames = 10
        # Calcular centros
        if getattr(board, "mode", "") in ("hex", "circular", "triangular"):
            sx, sy = board.center_of(screen, piece.pos)
            ex, ey = board.center_of(screen, dst_pos)
            spr = None
        else:
            cx, cy, cell, _ = board.center_of(screen, piece.pos)
            ex_cx, ex_cy, _, _ = board.center_of(screen, dst_pos)
            sx, sy, ex, ey = cx, cy, ex_cx, ex_cy
            # Obtener sprite escalado para overlay
            tipo = getattr(piece, "tipo", "pawn")
            jugador = getattr(piece, "jugador", "white")
            spr = board._load_sprite(jugador, tipo, int(cell * 0.9))
        for i in range(1, frames + 1):
            t = i / frames
            x = int(sx + (ex - sx) * t)
            y = int(sy + (ey - sy) * t)
            screen.fill(BG_COLOR)
            if getattr(board, "mode", "") in ("hex", "circular", "triangular"):
                board.draw(screen)
            else:
                board.draw(screen, skip_piece=piece, overlay=(spr, (x, y)))
            pygame.display.flip()
            clock.tick(60)
    except Exception:
        # En caso de cualquier error, continuar sin animación
        pass


class AppState:
    MENU = "menu"
    MODE_SELECT = "mode_select"
    GAME = "game"


def main() -> None:
    pygame.init()
    pygame.font.init()
    # Audio: mixer + playlist en carpeta Music/
    try:
        pygame.mixer.init()
        snd.init_music_playlist(volume=0.4)
    except Exception:
        pass

    screen = pygame.display.set_mode(WINDOW_SIZE)
    pygame.display.set_caption("Three Chess - Prototipo")
    clock = pygame.time.Clock()

    state = AppState.MENU
    board_choice = None
    mode_choice = None

    board = SquareBoard(8, 8)
    gm = GameManager()
    selected = None
    legal_moves = []
    ai_sides = []
    ai_cooldown_ms = 500
    last_ai_ms = 0
    paused = False
    start_ticks = pygame.time.get_ticks()
    moves_count = 0
    last_scores = scores.load_scores()

    def place_initial():
        board._grid.clear()
        back = [Rook("black"), Knight("black"), Bishop("black"), Queen("black"), King("black"), Bishop("black"), Knight("black"), Rook("black")]
        for c, p in enumerate(back):
            board.place_piece(p, (0, c))
        for c in range(8):
            board.place_piece(Pawn("black"), (1, c))
        back = [Rook("white"), Knight("white"), Bishop("white"), Queen("white"), King("white"), Bishop("white"), Knight("white"), Rook("white")]
        for c, p in enumerate(back):
            board.place_piece(p, (7, c))
        for c in range(8):
            board.place_piece(Pawn("white"), (6, c))
        gm.active_players = ["white", "black"]
        gm.turn_index = 0

    def start_game():
        nonlocal selected, legal_moves, last_ai_ms, board, ai_sides
        if board_choice == "hex":
            board = HexBoard(radius=8)
            board.setup_initial_armies()
            gm.active_players = ["white", "black", "green"]
            gm.turn_index = 0
        elif board_choice == "circular":
            board = CircularBoard(angles=24, rings=12)
            board.setup_initial_armies()
            gm.active_players = ["white", "black", "green"]
            gm.turn_index = 0
        elif board_choice == "triangular":
            board = TriangularBoard(rings=9)
            board.setup_initial_armies()
            gm.active_players = ["white", "black", "green"]
            gm.turn_index = 0
        else:
            board = SquareBoard(8, 8)
            place_initial()
        selected = None
        legal_moves = []
        last_ai_ms = 0
        # PvAI: IA controla todos menos white
        if mode_choice == "pvai":
            ai_sides = [p for p in gm.active_players if p != "white"]
        else:
            ai_sides = []

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif state == AppState.MENU and event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_1, pygame.K_KP1):
                    board_choice = "hex"
                    state = AppState.MODE_SELECT
                elif event.key in (pygame.K_2, pygame.K_KP2):
                    board_choice = "circular"
                    state = AppState.MODE_SELECT
                elif event.key in (pygame.K_3, pygame.K_KP3):
                    board_choice = "triangular"
                    state = AppState.MODE_SELECT
            elif state == AppState.MODE_SELECT and event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_1, pygame.K_KP1):
                    mode_choice = "pvai"
                elif event.key in (pygame.K_2, pygame.K_KP2):
                    mode_choice = "local"
                elif event.key in (pygame.K_3, pygame.K_KP3):
                    # Online deshabilitado en esta versión estable; usar local
                    mode_choice = "local"
                start_game()
                state = AppState.GAME
            elif state == AppState.GAME and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # Botones de UI
                pause_rect = pygame.Rect(10, 50, 110, 30)
                back_rect = pygame.Rect(130, 50, 110, 30)
                resign_rect = pygame.Rect(250, 50, 110, 30)
                if pause_rect.collidepoint(event.pos):
                    paused = not paused
                    try:
                        if paused:
                            pygame.mixer.music.pause()
                        else:
                            pygame.mixer.music.unpause()
                    except Exception:
                        pass
                    continue
                if back_rect.collidepoint(event.pos):
                    state = AppState.MENU
                    board_choice = None
                    mode_choice = None
                    selected = None
                    legal_moves = []
                    continue
                if resign_rect.collidepoint(event.pos) and not gm.is_game_over():
                    cur = gm.current_player
                    gm.eliminate_player(cur)
                    winner = gm.active_players[gm.turn_index % len(gm.active_players)] if gm.active_players else cur
                    gm.active_players = [winner]
                    dur = (pygame.time.get_ticks() - start_ticks) / 1000.0
                    last_scores = scores.record_result(winner, getattr(board, "mode", "square"), mode_choice or "local", moves_count, dur, [winner])
                    try:
                        snd.play_victory()
                    except Exception:
                        pass
                    continue
                if paused:
                    continue
                mx, my = event.pos
                if getattr(board, "mode", "") in ("hex", "circular", "triangular"):
                    coord = board.coord_from_mouse(screen, (mx, my))  # type: ignore
                    if coord is not None:
                        piece = board.get_piece(coord)
                        if selected is None:
                            if piece is not None and piece.jugador == gm.current_player:
                                selected = piece
                                legal_moves = board.legal_moves(selected)  # type: ignore
                        else:
                            if coord in legal_moves:
                                captured = board.get_piece(coord)
                                # Animar movimiento
                                animate_move(screen, board, selected, coord)
                                board.move_piece(selected, coord)
                                snd.play_move()
                                if captured is not None and getattr(captured, "tipo", None) == "king":
                                    gm.eliminate_player(captured.jugador)
                                    snd.play_capture()
                                if not gm.is_game_over():
                                    gm.next_turn()
                                else:
                                    snd.play_victory()
                                selected = None
                                legal_moves = []
                            else:
                                if piece is not None and piece.jugador == gm.current_player:
                                    selected = piece
                                    legal_moves = board.legal_moves(selected)  # type: ignore
                                else:
                                    selected = None
                                    legal_moves = []
                else:
                    w, h = screen.get_size()
                    cell = min(w // board.cols, h // board.rows)
                    ox = (w - cell * board.cols) // 2
                    oy = (h - cell * board.rows) // 2
                    c = (mx - ox) // cell
                    r = (my - oy) // cell
                    if 0 <= r < board.rows and 0 <= c < board.cols:
                        pos = (r, c)
                        piece = board.get_piece(pos)
                        if selected is None:
                            if piece is not None and piece.jugador == gm.current_player:
                                selected = piece
                                legal_moves = selected.movimientos_legales(board)
                        else:
                            if pos in legal_moves:
                                captured = board.get_piece(pos)
                                animate_move(screen, board, selected, pos)
                                board.move_piece(selected, pos)
                                snd.play_move()
                                if captured is not None and getattr(captured, "tipo", None) == "king":
                                    gm.eliminate_player(captured.jugador)
                                    snd.play_capture()
                                if not gm.is_game_over():
                                    gm.next_turn()
                                else:
                                    snd.play_victory()
                                selected = None
                                legal_moves = []
                            else:
                                if piece is not None and piece.jugador == gm.current_player:
                                    selected = piece
                                    legal_moves = selected.movimientos_legales(board)
                                else:
                                    selected = None
                                    legal_moves = []

        screen.fill(BG_COLOR)

        if state == AppState.MENU:
            title_font = pygame.font.Font(None, 64)
            opt_font = pygame.font.Font(None, 32)
            title = title_font.render("Three Chess — Menú", True, (255, 255, 255))
            screen.blit(title, (WINDOW_SIZE[0] // 2 - title.get_width() // 2, 140))
            lines = [
                "1: Iniciar con HexBoard",
                "2: Iniciar con CircularBoard",
                "3: Iniciar con TriangularBoard",
            ]
            for i, txt in enumerate(lines):
                surf = opt_font.render(txt, True, (220, 220, 220))
                screen.blit(surf, (WINDOW_SIZE[0] // 2 - surf.get_width() // 2, 260 + i * 40))

        elif state == AppState.MODE_SELECT:
            title_font = pygame.font.Font(None, 48)
            opt_font = pygame.font.Font(None, 30)
            title = title_font.render("Selecciona tipo de partida", True, (255, 255, 255))
            screen.blit(title, (WINDOW_SIZE[0] // 2 - title.get_width() // 2, 180))
            lines = [
                "1: Jugador vs IA",
                "2: Local (mismo equipo)",
                "3: Online (deshabilitado)",
            ]
            for i, txt in enumerate(lines):
                surf = opt_font.render(txt, True, (220, 220, 220))
                screen.blit(surf, (WINDOW_SIZE[0] // 2 - surf.get_width() // 2, 260 + i * 36))

        elif state == AppState.GAME:
            mode = getattr(board, "mode", "square")
            if mode in ("hex", "circular", "triangular"):
                board.draw(screen)
            else:
                board.draw(screen)

            if selected is not None and selected.pos is not None and legal_moves:
                if getattr(board, "mode", "") in ("hex", "circular", "triangular"):
                    for coord in legal_moves:
                        cx, cy = board.center_of(screen, coord)  # type: ignore
                        pygame.draw.circle(screen, (0, 200, 120), (cx, cy), 8)
                else:
                    w, h = screen.get_size()
                    cell = min(w // board.cols, h // board.rows)
                    ox = (w - cell * board.cols) // 2
                    oy = (h - cell * board.rows) // 2
                    for r, c in legal_moves:
                        cx = ox + c * cell + cell // 2
                        cy = oy + r * cell + cell // 2
                        pygame.draw.circle(screen, (0, 200, 120), (cx, cy), max(5, cell // 8))

            font = pygame.font.Font(None, 28)
            turn_text = font.render(f"Turno: {gm.current_player}" + ("  [Pausado]" if paused else ""), True, (255, 255, 255))
            screen.blit(turn_text, (10, 10))
            # Botones UI
            btn_font = pygame.font.Font(None, 24)
            def draw_btn(rect, label):
                pygame.draw.rect(screen, (80, 80, 80), rect, border_radius=6)
                pygame.draw.rect(screen, (200, 200, 200), rect, 1, border_radius=6)
                t = btn_font.render(label, True, (230, 230, 230))
                screen.blit(t, (rect.x + (rect.w - t.get_width())//2, rect.y + (rect.h - t.get_height())//2))
            pause_rect = pygame.Rect(10, 50, 110, 30)
            back_rect = pygame.Rect(130, 50, 110, 30)
            resign_rect = pygame.Rect(250, 50, 110, 30)
            draw_btn(pause_rect, "Reanudar" if paused else "Pausa")
            draw_btn(back_rect, "Atrás")
            draw_btn(resign_rect, "Rendirse")
            if gm.is_game_over():
                font2 = pygame.font.Font(None, 36)
                winner = gm.active_players[0] if gm.active_players else "Nadie"
                msg = font2.render(f"Jaque Mate — Ganador: {winner}", True, (255, 200, 200))
                screen.blit(msg, (10, 40))
                try:
                    snd.play_victory()
                except Exception:
                    pass
            else:
                in_check = gm._is_in_check(board, gm.current_player)
                if in_check:
                    mate = gm.check_checkmate(board, gm.current_player)
                    msg = "Jaque Mate" if mate else "Jaque"
                    chk = font.render(msg, True, (255, 180, 180))
                    screen.blit(chk, (10, 40))
                    try:
                        snd.play_check()
                    except Exception:
                        pass

        # IA
        if state == AppState.GAME and mode_choice == "pvai" and not paused and not gm.is_game_over() and gm.current_player in ai_sides:
            now = pygame.time.get_ticks()
            if now - last_ai_ms >= ai_cooldown_ms:
                try:
                    from .ai import choose_move  # type: ignore
                except Exception:
                    from ai import choose_move  # type: ignore
                move = choose_move(board, gm.current_player)
                if move is not None:
                    piece, dst = move
                    captured = board.get_piece(dst)
                    board.move_piece(piece, dst)
                    snd.play_move()
                    if captured is not None and getattr(captured, "tipo", None) == "king":
                        gm.eliminate_player(captured.jugador)
                        snd.play_capture()
                    if not gm.is_game_over():
                        gm.next_turn()
                    else:
                        snd.play_victory()
                last_ai_ms = now

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()
