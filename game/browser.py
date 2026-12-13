"""Entry point for the browser: the Pyodide worker calls run() for each plot."""

import json
import logging
import traceback
from collections.abc import Callable

from game.simulate import simulate


class _CallbackHandler(logging.Handler):
    """Send each log record to a callback, which posts it to the page."""

    def __init__(self, send: Callable[[str], object]):
        super().__init__()
        self.send = send

    def emit(self, record: logging.LogRecord) -> None:
        self.send(self.format(record) + "\n")


def run(request_json: str, puzzle_json: str, send_log: Callable[[str], object]) -> str:
    """
    Simulate one plot request and return the result as JSON.

    `request_json` is what the play page builds (jobID, reactions, temperature,
    conditions) and `puzzle_json` is the puzzle file. While the simulation runs,
    every log line of this job goes to `send_log`, which takes the place of the
    server-sent events the Flask app used.
    """
    data = json.loads(request_json)
    puzzle = json.loads(puzzle_json)
    logger = logging.getLogger(data["jobID"])
    logger.setLevel(logging.INFO)
    # The page shows the log; do not also print it to the browser console.
    logger.propagate = False
    handler = _CallbackHandler(send_log)
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
    try:
        return json.dumps(simulate(data, puzzle))
    except Exception:
        logger.error(traceback.format_exc())
        raise
    finally:
        logger.removeHandler(handler)
