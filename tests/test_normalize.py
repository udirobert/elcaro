"""Unit tests for pre-scan normalization's line-separator folding."""

from __future__ import annotations

from core.normalize import normalization_indicators, normalize


def test_line_separators_folded_to_newlines():
    result = normalize("first\u2028second\u2029third")
    assert result.content == "first\nsecond\nthird"
    assert "line_separator_fold" in result.applied


def test_plain_text_untouched():
    result = normalize("ordinary\nmultiline text")
    assert result.content == "ordinary\nmultiline text"
    assert "line_separator_fold" not in result.applied


def test_line_separator_synthesizes_obfuscation_indicator():
    indicators = normalization_indicators(["line_separator_fold"])
    assert len(indicators) == 1
    assert indicators[0].technique_name == "obfuscation:line_separator"
