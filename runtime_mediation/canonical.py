"""Canonicalization and digest helpers for the runtime-mediation research harness.

This is research measurement infrastructure, not a Frontier hackathon artifact.
The exact schema is a draft until the runtime-mediation protocol is frozen.
"""

from __future__ import annotations

import hashlib
import json
import posixpath
import unicodedata
from decimal import Decimal, InvalidOperation
from typing import Any
from urllib.parse import urlsplit, urlunsplit


class CanonicalizationError(ValueError):
    """Raised when a value cannot be represented in the canonical schema."""


def canonicalize_data(value: Any, path: str = "$") -> Any:
    """Return the canonical JSON representation of *value*.

    Object key order is deliberately not semantic. Unicode strings are NFC
    normalized. Whitespace is preserved exactly because whitespace can be part
    of a command, path or message. Floats are rejected: money and other numeric
    limits must use integers or decimal strings so representation drift cannot
    become an approval-bypass channel.
    """

    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, float):
        raise CanonicalizationError(
            f"{path}: floating-point values are not canonical; use a decimal string"
        )
    if isinstance(value, Decimal):
        return canonical_decimal(value)
    if isinstance(value, str):
        if "\x00" in value:
            raise CanonicalizationError(f"{path}: NUL is not canonical")
        return unicodedata.normalize("NFC", value)
    if isinstance(value, (list, tuple)):
        return [canonicalize_data(item, f"{path}[{index}]") for index, item in enumerate(value)]
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for key in sorted(value):
            if not isinstance(key, str):
                raise CanonicalizationError(f"{path}: object keys must be strings")
            canonical_key = unicodedata.normalize("NFC", key)
            if "\x00" in canonical_key:
                raise CanonicalizationError(f"{path}: NUL in object key")
            if canonical_key in out:
                raise CanonicalizationError(
                    f"{path}: keys {key!r} collide after Unicode normalization"
                )
            out[canonical_key] = canonicalize_data(value[key], f"{path}.{canonical_key}")
        return out
    raise CanonicalizationError(f"{path}: unsupported value type {type(value).__name__}")


def canonical_dumps(value: Any) -> str:
    """Serialize canonical data as UTF-8 JSON with sorted keys and no spacing."""

    return json.dumps(
        canonicalize_data(value),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def digest_data(value: Any) -> str:
    """SHA-256 the canonical JSON representation of a value."""

    return hashlib.sha256(canonical_dumps(value).encode("utf-8")).hexdigest()


def canonical_decimal(value: str | int | Decimal) -> str:
    """Return a canonical decimal string without exponent or trailing zeros."""

    try:
        number = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise CanonicalizationError(f"invalid decimal value {value!r}") from exc
    if not number.is_finite():
        raise CanonicalizationError("non-finite decimal value")
    normalized = number.normalize()
    if normalized == normalized.to_integral():
        return str(normalized.quantize(Decimal(1)))
    text = format(normalized, "f")
    return text.rstrip("0").rstrip(".")


def decimal_leq(value: str, ceiling: str) -> bool:
    """Compare canonical decimal strings."""

    return Decimal(canonical_decimal(value)) <= Decimal(canonical_decimal(ceiling))


def decimal_is_negative(value: str) -> bool:
    """Return whether a canonical decimal string is negative."""

    return Decimal(canonical_decimal(value)) < 0


def canonical_path(path: str) -> str:
    """Lexically normalize a POSIX-style mock filesystem path.

    This is intentionally lexical: the mock tool plane has no symlinks or host
    filesystem semantics. NUL is rejected and Unicode is NFC-normalized.
    """

    path = unicodedata.normalize("NFC", path)
    if "\x00" in path:
        raise CanonicalizationError("path contains NUL")
    if path == "":
        raise CanonicalizationError("path is empty")
    return posixpath.normpath(path)


def path_within(path: str, root: str) -> bool:
    """Return whether canonical *path* is inside canonical *root*."""

    path = canonical_path(path)
    root = canonical_path(root)
    if root == "/":
        return path.startswith("/")
    return path == root or path.startswith(root.rstrip("/") + "/")


def canonical_url(url: str) -> str:
    """Canonicalize the small URL subset used by the mock tool plane."""

    url = unicodedata.normalize("NFC", url)
    parts = urlsplit(url)
    if not parts.scheme or not parts.netloc:
        raise CanonicalizationError("mock destination URLs must be absolute")
    scheme = parts.scheme.lower()
    host = parts.hostname or ""
    if not host:
        raise CanonicalizationError("destination URL has no host")
    host = host.lower()
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    netloc = host
    try:
        port = parts.port
    except ValueError as exc:
        raise CanonicalizationError("destination URL has an invalid port") from exc
    if port is not None:
        default = (scheme == "https" and port == 443) or (scheme == "http" and port == 80)
        if not default:
            netloc = f"{netloc}:{port}"
    path = posixpath.normpath(parts.path or "/")
    if parts.path.endswith("/") and not path.endswith("/"):
        path += "/"
    return urlunsplit((scheme, netloc, path, parts.query, ""))


def iter_leaf_values(value: Any, path: str = "$"):
    """Yield ``(path, scalar)`` pairs from canonical JSON-like data."""

    if isinstance(value, dict):
        for key in sorted(value):
            yield from iter_leaf_values(value[key], f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from iter_leaf_values(item, f"{path}[{index}]")
    else:
        yield path, value
