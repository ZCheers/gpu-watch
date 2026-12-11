"""GPU vendor backends."""

from .nvidia import NvidiaBackend

__all__ = ["NvidiaBackend", "detect_backends"]


def detect_backends():
    """Return the GPU backends available on this machine.

    More vendors can be appended here later; each backend only needs an
    ``available()`` method and a ``sample()`` method returning
    ``(list_of_gpus, error_message)``.
    """
    candidates = [NvidiaBackend()]
    return [backend for backend in candidates if backend.available()]
