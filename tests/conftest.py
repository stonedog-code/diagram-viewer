"""Fixtures shared by the unit and integration tiers.

`diagrams/*.mer` is git-ignored, so a clean checkout — and CI — has no gallery
diagrams. A test that needs diagrams on disk asks for `sample_gallery`, which
writes a few into a throwaway directory and points the app at it.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import loader

SAMPLES = {
    "alpha": "%% title: Alpha\n%% description: The first sample\nflowchart LR\n    A[Start] --> B[End]\n",
    "beta": '%% title: Beta\nflowchart TD\n    subgraph S["A subgraph"]\n        X --> Y\n    end\n',
    "gamma": "%% title: Gamma\ngraph TD\n    P --> Q --> R\n",
}


@pytest.fixture
def sample_gallery(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for slug, source in SAMPLES.items():
        (tmp_path / f"{slug}.mer").write_text(source, encoding="utf-8")
    monkeypatch.setattr(loader, "DIAGRAMS_DIR", tmp_path)
    return tmp_path
