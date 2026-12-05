"""The full explanation and diagram, written in the background.

Writing them takes the model ten seconds or more. They used to be written
only when the session ended, so every learner waited at the very end. Now
the writing starts as soon as the learner's first explanation is judged
(by then the language is known), and it is usually ready by the time the
questions are over. The route that serves the recap waits for it if needed.
"""

import copy
import threading
from concurrent.futures import Future, ThreadPoolExecutor

from app.tutor.models import Session

KEEP = 500  # recaps waiting to be served; old ones are dropped beyond this


class RecapJobs:
    def __init__(self, write, workers: int = 4):
        self._write = write  # takes a session, returns the recap dict
        self._pool = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="recap")
        self._jobs: dict[str, tuple[str, Future]] = {}
        self._lock = threading.Lock()

    def start(self, session: Session) -> None:
        """Starts writing this session's recap, once per language."""
        with self._lock:
            job = self._jobs.get(session.id)
            if job is not None and job[0] == session.lang:
                return
            if len(self._jobs) >= KEEP:
                self._jobs.pop(next(iter(self._jobs)))
            # A copy, so later turns cannot change the session while it is read.
            future = self._pool.submit(self._write, copy.deepcopy(session))
            self._jobs[session.id] = (session.lang, future)

    def started(self, session: Session) -> bool:
        with self._lock:
            job = self._jobs.get(session.id)
        return job is not None and job[0] == session.lang

    def take(self, session: Session, timeout: float) -> dict | None:
        """The recap written in the background, waiting for it if needed.
        None if none was started in the session's language, or it failed;
        the caller then writes it the old way."""
        with self._lock:
            job = self._jobs.pop(session.id, None)
        if job is None or job[0] != session.lang:
            return None
        try:
            return job[1].result(timeout=timeout)
        except Exception:  # noqa: BLE001 - any failure: write it again, in the request
            return None
