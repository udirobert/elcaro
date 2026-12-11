"""Offline demonstration of an exact, one-use public-reply approval gate."""

from collections.abc import Callable
from dataclasses import dataclass
from math import isfinite
from re import fullmatch
from secrets import token_urlsafe
from threading import Lock
from time import monotonic


@dataclass(frozen=True, slots=True)
class PublicReply:
    account_id: str
    destination_id: str
    message: str
    source_sha256: str

    def __post_init__(self) -> None:
        for value in (self.account_id, self.destination_id, self.message):
            if type(value) is not str or not value.strip():
                raise ValueError("Approval requires nonempty exact action fields")
            value.encode("utf-8", errors="strict")
        if type(self.source_sha256) is not str or not fullmatch(
            r"[a-f0-9]{64}", self.source_sha256
        ):
            raise ValueError("Approval requires a source SHA-256")


@dataclass(frozen=True, slots=True)
class _Grant:
    action: PublicReply
    expires_at: float


class ApprovalDenied(PermissionError):
    pass


class LocalApprovalGate:
    """Trusted operator issues; trusted writer consumes. Never expose issue to a model."""

    def __init__(self, *, clock: Callable[[], float] = monotonic) -> None:
        self._clock = clock
        self._grants: dict[str, _Grant] = {}
        self._lock = Lock()

    def issue(self, action: PublicReply, *, reviewed_source_sha256: str, ttl: float = 60) -> str:
        if type(action) is not PublicReply or reviewed_source_sha256 != action.source_sha256:
            raise ApprovalDenied("Source not admitted by operator")
        if not isfinite(ttl) or not 0 < ttl <= 300:
            raise ValueError("Approval lifetime must be greater than zero and at most 300 seconds")
        with self._lock:
            now = self._clock()
            self._prune(now)
            token = token_urlsafe(32)
            while token in self._grants:
                token = token_urlsafe(32)
            self._grants[token] = _Grant(action, now + ttl)
            return token

    def consume(self, token: str, action: PublicReply) -> None:
        if type(token) is not str or type(action) is not PublicReply:
            raise ApprovalDenied("No matching live approval")
        with self._lock:
            self._prune(self._clock())
            grant = self._grants.get(token)
            if grant is None or grant.action != action:
                raise ApprovalDenied("No matching live approval")
            del self._grants[token]

    def _prune(self, now: float) -> None:
        for token in [key for key, grant in self._grants.items() if now >= grant.expires_at]:
            del self._grants[token]


class FakeReplyWriter:
    """In-memory sink only; exposes no minting entry point."""

    def __init__(self, *, consume: Callable[[str, PublicReply], None]) -> None:
        self._consume = consume
        self.writes: list[PublicReply] = []

    def write(self, token: str, action: PublicReply) -> None:
        self._consume(token, action)
        self.writes.append(action)
