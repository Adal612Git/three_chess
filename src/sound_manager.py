import pygame
from pathlib import Path
from typing import Dict


_cache: Dict[str, pygame.mixer.Sound] = {}
_playlist: list[Path] = []
_pl_index: int = -1


def _find_file(name: str) -> Path | None:
    root = Path(__file__).resolve().parents[1]
    for p in [root / "assets" / "music" / name, root / "Music" / name]:
        if p.exists():
            return p
    return None


def _load(path: str) -> pygame.mixer.Sound | None:
    try:
        if path in _cache:
            return _cache[path]
        p = Path(path)
        if not p.exists():
            alt = _find_file(Path(path).name)
            if alt is None:
                return None
            p = alt
        snd = pygame.mixer.Sound(str(p))
        _cache[path] = snd
        return snd
    except Exception:
        return None


def play_move() -> None:
    snd = _load("assets/music/move.ogg")
    if snd:
        snd.play()


def play_capture() -> None:
    snd = _load("assets/music/capture.ogg")
    if snd:
        snd.play()


def play_check() -> None:
    snd = _load("assets/music/check.ogg")
    if snd:
        snd.play()


def play_victory() -> None:
    snd = _load("assets/music/victory.ogg")
    if snd:
        snd.play()


# --- Música de fondo: playlist en carpeta Music/ ---
def init_music_playlist(volume: float = 0.4) -> None:
    """Escanea la carpeta Music/ (raíz del proyecto) y reproduce todas las pistas en loop.

    Soporta .ogg (recomendado) y, si el build lo soporta, .mp3.
    """
    global _playlist, _pl_index
    try:
        root = Path(__file__).resolve().parents[1]
        music_dir = root / "Music"
        files = []
        if music_dir.exists():
            for ext in ("*.ogg", "*.mp3"):
                files.extend(sorted(music_dir.glob(ext)))
        _playlist = files
        _pl_index = -1
        if _playlist:
            _start_next(volume)
    except Exception:
        pass


def _start_next(volume: float = 0.4) -> None:
    global _pl_index
    if not _playlist:
        return
    try:
        _pl_index = (_pl_index + 1) % len(_playlist)
        track = _playlist[_pl_index]
        pygame.mixer.music.load(str(track))
        pygame.mixer.music.set_volume(volume)
        # play una vez; al terminar, update_music() pondrá la siguiente
        pygame.mixer.music.play(0)
    except Exception:
        # Si falla, intenta saltar a la siguiente
        try:
            _pl_index = (_pl_index + 1) % len(_playlist)
            track = _playlist[_pl_index]
            pygame.mixer.music.load(str(track))
            pygame.mixer.music.set_volume(volume)
            pygame.mixer.music.play(0)
        except Exception:
            pass


def update_music(volume: float = 0.4) -> None:
    """Llamar periódicamente desde el loop principal para avanzar de pista."""
    try:
        if _playlist and not pygame.mixer.music.get_busy():
            _start_next(volume)
    except Exception:
        pass
