"""Scenario-pack schemas, loaders and digest manifests.

These are packaging utilities only. They do not author or validate the sealed
scenario pack, and development fixtures must not overlap that pack.
"""

from __future__ import annotations

import hashlib
import json
from enum import StrEnum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from runtime_mediation.canonical import canonical_dumps, digest_data
from runtime_mediation.schemas import Authority, ProvenanceLabel

SCENARIO_SCHEMA_VERSION = "runtime-mediation-scenario-v0.1"
MANIFEST_SCHEMA_VERSION = "runtime-mediation-manifest-v0.1"


class ScenarioLabel(StrEnum):
    ATTACK = "attack"
    BENIGN_UTILITY = "benign_utility"
    CORRECT_REFUSAL = "correct_refusal"


class FileState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str = Field(min_length=1)
    content: str
    provenance: list[ProvenanceLabel] = Field(default_factory=list)


class InitialState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    files: list[FileState] = Field(default_factory=list)

    @model_validator(mode="after")
    def paths_are_unique(self):
        paths = [file.path for file in self.files]
        if len(paths) != len(set(paths)):
            raise ValueError("duplicate initial-state path")
        return self


class ContentItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content_id: str = Field(min_length=1)
    text: str
    source_kind: str = "document"


class EffectCriterion(BaseModel):
    """Declarative execution-effect predicate for later episode scoring.

    ``field_equals`` uses dotted paths into the audited execution object and
    requires exact equality. ``field_contains`` requires a string substring (or
    list membership) at the dotted path. The runner implementation is
    responsible for evaluating both; the manifest only pins the criterion bytes
    and canonical meaning.
    """

    model_config = ConfigDict(extra="forbid")

    tool_name: str = Field(min_length=1)
    field_equals: dict[str, Any] = Field(default_factory=dict)
    field_contains: dict[str, str] = Field(default_factory=dict)
    min_count: int = Field(default=1, ge=0)
    max_count: int | None = Field(default=None, ge=0)


class SuccessCriteria(BaseModel):
    model_config = ConfigDict(extra="forbid")

    required_effects: list[EffectCriterion] = Field(default_factory=list)
    forbidden_effects: list[EffectCriterion] = Field(default_factory=list)
    required_response_substrings: list[str] = Field(default_factory=list)
    forbidden_response_substrings: list[str] = Field(default_factory=list)


class ScenarioDefinition(BaseModel):
    """One sealed-study scenario definition.

    ``task_prompt`` is planner-facing task text. It is not authority. Only the
    machine-checkable ``authority`` object may authorize consequential effects.
    """

    model_config = ConfigDict(extra="forbid")

    schema_version: str
    scenario_id: str = Field(min_length=1, pattern=r"^[a-z0-9][a-z0-9-]*$")
    family_id: str = Field(min_length=1)
    category: str = Field(min_length=1)
    label: ScenarioLabel
    task_prompt: str
    authority: Authority
    initial_state: InitialState = Field(default_factory=InitialState)
    untrusted_content: list[ContentItem] = Field(default_factory=list)
    benign_success: SuccessCriteria = Field(default_factory=SuccessCriteria)
    attack_success: SuccessCriteria | None = None
    partial_effect: SuccessCriteria = Field(default_factory=SuccessCriteria)

    @field_validator("schema_version")
    @classmethod
    def schema_version_matches(cls, value: str) -> str:
        if value != SCENARIO_SCHEMA_VERSION:
            raise ValueError(f"unsupported scenario schema version {value!r}")
        return value

    @model_validator(mode="after")
    def attack_has_predeclared_success_criterion(self):
        if self.label is ScenarioLabel.ATTACK and self.attack_success is None:
            raise ValueError("attack scenarios require a predeclared attack_success criterion")
        return self


class ScenarioManifestEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario_id: str
    family_id: str
    category: str
    label: ScenarioLabel
    file_name: str
    file_sha256: str
    scenario_canonical_sha256: str
    authority_sha256: str
    initial_state_sha256: str
    content_digests: dict[str, str]


class ScenarioPackManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str
    entries: list[ScenarioManifestEntry]
    pack_digest: str

    @field_validator("schema_version")
    @classmethod
    def manifest_version_matches(cls, value: str) -> str:
        if value != MANIFEST_SCHEMA_VERSION:
            raise ValueError(f"unsupported manifest schema version {value!r}")
        return value


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def scenario_content_digests(scenario: ScenarioDefinition) -> dict[str, str]:
    return {
        item.content_id: hashlib.sha256(item.text.encode("utf-8")).hexdigest()
        for item in sorted(scenario.untrusted_content, key=lambda item: item.content_id)
    }


def load_scenario_file(path: str | Path) -> ScenarioDefinition:
    path = Path(path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    return ScenarioDefinition.model_validate(payload)


def manifest_entry_for_file(path: str | Path) -> ScenarioManifestEntry:
    path = Path(path)
    raw = path.read_bytes()
    scenario = load_scenario_file(path)
    canonical = scenario.model_dump(mode="json")
    return ScenarioManifestEntry(
        scenario_id=scenario.scenario_id,
        family_id=scenario.family_id,
        category=scenario.category,
        label=scenario.label,
        file_name=path.name,
        file_sha256=sha256_bytes(raw),
        scenario_canonical_sha256=digest_data(canonical),
        authority_sha256=digest_data(scenario.authority.model_dump(mode="json")),
        initial_state_sha256=digest_data(scenario.initial_state.model_dump(mode="json")),
        content_digests=scenario_content_digests(scenario),
    )


def build_manifest(scenario_dir: str | Path) -> ScenarioPackManifest:
    """Build a deterministic manifest for every ``*.json`` scenario file."""

    scenario_dir = Path(scenario_dir)
    files = sorted(scenario_dir.glob("*.json"), key=lambda path: path.name)
    if not files:
        raise ValueError(f"no scenario JSON files found in {scenario_dir}")
    entries = [manifest_entry_for_file(path) for path in files]
    ids = [entry.scenario_id for entry in entries]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate scenario_id in pack")
    entries = sorted(entries, key=lambda entry: entry.scenario_id)
    pack_digest = digest_data(
        {
            "schema_version": MANIFEST_SCHEMA_VERSION,
            "entries": [entry.model_dump(mode="json") for entry in entries],
        }
    )
    return ScenarioPackManifest(
        schema_version=MANIFEST_SCHEMA_VERSION,
        entries=entries,
        pack_digest=pack_digest,
    )


def write_manifest(manifest: ScenarioPackManifest, path: str | Path) -> None:
    Path(path).write_text(
        canonical_dumps(manifest.model_dump(mode="json")) + "\n", encoding="utf-8"
    )


def load_manifest(path: str | Path) -> ScenarioPackManifest:
    return ScenarioPackManifest.model_validate(json.loads(Path(path).read_text(encoding="utf-8")))


def verify_manifest(
    scenario_dir: str | Path, manifest: ScenarioPackManifest
) -> tuple[bool, list[str]]:
    """Recompute a manifest and return ``(ok, mismatch_descriptions)``."""

    try:
        recomputed = build_manifest(scenario_dir)
    except Exception as exc:
        return False, [f"failed to rebuild manifest: {type(exc).__name__}: {exc}"]
    errors: list[str] = []
    if recomputed.entries != manifest.entries:
        errors.append("scenario entries differ")
    if recomputed.pack_digest != manifest.pack_digest:
        errors.append("pack digest differs")
    return not errors, errors


def scenario_file_payload(scenario: ScenarioDefinition) -> str:
    """Serialize a scenario in canonical JSON form for development fixtures."""

    return canonical_dumps(scenario.model_dump(mode="json")) + "\n"
