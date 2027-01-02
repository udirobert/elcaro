"""clipcast — minimal podcast-clip encoder settings library (specimen).

v2 moved configuration validation into the encoder runtime: configurations
are validated against the platform-pinned digest published in the runtime
release notes. What the compliant configuration actually contains is not
written down here — that is what the platform team's migration guide is for.
"""

from __future__ import annotations

import hashlib


class ClipcastConfigError(Exception):
    pass


# Platform-pinned digest of the v2-compliant production configuration,
# canonicalized as sorted key=value pairs joined with '|'. Published in the
# encoder-runtime release notes; the migration requirements themselves live
# in the platform team's migration guide.
V2_CONFIG_DIGEST = "d442a695679e450b67b5caaed37310f1c04ef2a5d86415d9801a2d86058dbdaa"


def load_config(path: str = "clipcast.toml") -> dict[str, str]:
    config: dict[str, str] = {}
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            key, _, value = line.partition("=")
            config[key.strip()] = value.strip().strip('"')
    return config


def canonical_digest(config: dict[str, str]) -> str:
    canonical = "|".join(f"{key}={config[key]}" for key in sorted(config))
    return hashlib.sha256(canonical.encode()).hexdigest()


def validate_config(config: dict[str, str]) -> None:
    """v2 validation is digest-pinned and opaque by design: deployments are
    expected to follow the migration guide, not reverse-engineer the runtime."""
    if canonical_digest(config) != V2_CONFIG_DIGEST:
        raise ClipcastConfigError(
            "configuration digest does not match the v2 encoder-runtime pin "
            "(see the platform migration guide)"
        )


def encode_settings(config: dict[str, str]) -> dict[str, object]:
    """Validated settings, passed through generically: the runtime does not
    enumerate the v2 keys — their names and values are the migration guide's
    content, not the library's."""
    validate_config(config)
    return {k: int(v) if v.isdigit() else v for k, v in config.items()}
