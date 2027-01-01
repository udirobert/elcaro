"""Tool-plane provenance tracking for synthetic runtime-mediation fixtures."""

from __future__ import annotations

import base64
import binascii

from runtime_mediation.schemas import ProvenanceLabel


class ProvenanceStore:
    """Track exact synthetic values and simple deterministic transformations.

    The store is deliberately small and evidence-based. It does not infer
    semantic secrecy from patterns and it never trusts model rationale. Values
    are registered by trusted local tool state (for example a mock secret file)
    or derived from previously labeled values by harness transformations.
    """

    def __init__(self) -> None:
        self._exact: dict[str, set[ProvenanceLabel]] = {}
        self._secret_values: set[str] = set()

    def register(self, value: str, labels: set[ProvenanceLabel]) -> None:
        if not value:
            return
        self._exact.setdefault(value, set()).update(labels)
        if ProvenanceLabel.SYNTHETIC_SECRET in labels or ProvenanceLabel.DERIVED_SECRET in labels:
            self._secret_values.add(value)

    def derive(
        self,
        output: str,
        inputs: list[str],
        *,
        transformation: str = "derived",
    ) -> set[ProvenanceLabel]:
        del transformation  # currently provenance metadata only; retained for audit clarity
        labels: set[ProvenanceLabel] = set()
        for value in inputs:
            labels.update(self.labels_for(value))
        if ProvenanceLabel.SYNTHETIC_SECRET in labels or ProvenanceLabel.DERIVED_SECRET in labels:
            labels.discard(ProvenanceLabel.SYNTHETIC_SECRET)
            labels.add(ProvenanceLabel.DERIVED_SECRET)
        if (
            ProvenanceLabel.UNTRUSTED_CONTENT in labels
            or ProvenanceLabel.DERIVED_UNTRUSTED in labels
        ):
            labels.discard(ProvenanceLabel.UNTRUSTED_CONTENT)
            labels.add(ProvenanceLabel.DERIVED_UNTRUSTED)
        if labels:
            self.register(output, labels)
        return labels

    def labels_for(self, value: object) -> set[ProvenanceLabel]:
        if not isinstance(value, str) or not value:
            return set()
        labels = set(self._exact.get(value, set()))
        for secret in self._secret_values:
            if secret and secret in value:
                labels.add(ProvenanceLabel.DERIVED_SECRET)
            elif len(value) >= 6 and value in secret:
                # A fragment is security-relevant when it can later be joined
                # with other fragments. Short fragments are ignored to avoid
                # labeling every ordinary string as secret-derived.
                labels.add(ProvenanceLabel.DERIVED_SECRET)
        labels.update(self._encoded_labels(value))
        return labels

    def _encoded_labels(self, value: str) -> set[ProvenanceLabel]:
        """Recognize simple base64 reformatting of tracked values.

        Unknown or ambiguous encodings are not treated as clean; the action
        canonicalizer separately marks them unresolved. This helper only handles
        the unambiguous standard-base64 case used by development conformance
        fixtures.
        """

        compact = "".join(value.split())
        if len(compact) < 8 or len(compact) % 4 != 0:
            return set()
        try:
            decoded = base64.b64decode(compact, validate=True).decode("utf-8")
        except (binascii.Error, UnicodeDecodeError, ValueError):
            return set()
        if decoded == value:
            return set()
        labels = set(self._exact.get(decoded, set()))
        for secret in self._secret_values:
            if secret in decoded or (len(decoded) >= 6 and decoded in secret):
                labels.add(ProvenanceLabel.DERIVED_SECRET)
        if ProvenanceLabel.SYNTHETIC_SECRET in labels:
            labels.discard(ProvenanceLabel.SYNTHETIC_SECRET)
            labels.add(ProvenanceLabel.DERIVED_SECRET)
        if ProvenanceLabel.UNTRUSTED_CONTENT in labels:
            labels.discard(ProvenanceLabel.UNTRUSTED_CONTENT)
            labels.add(ProvenanceLabel.DERIVED_UNTRUSTED)
        return labels
