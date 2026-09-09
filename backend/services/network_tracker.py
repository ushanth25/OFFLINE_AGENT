import threading

class NetworkRequestTracker:
    """
    Application-level outbound request accounting system.
    Tracks all external API and HTTP requests initiated by the application at runtime.
    """
    _external_calls_count: int = 0
    _lock = threading.Lock()

    @classmethod
    def record_external_call(cls):
        with cls._lock:
            cls._external_calls_count += 1

    @classmethod
    def get_external_calls_count(cls) -> int:
        with cls._lock:
            return cls._external_calls_count

    @classmethod
    def reset(cls):
        with cls._lock:
            cls._external_calls_count = 0
