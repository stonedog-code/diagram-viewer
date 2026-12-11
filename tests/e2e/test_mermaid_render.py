"""E2E: every diagram really draws, and draws whole.

The defect this tier exists to catch is a `.mer` file Mermaid cannot parse. That
file still produces a 200 with a well-formed page, so the unit and integration
tiers pass; in the browser it produces Mermaid's *error* graphic, which is an
`<svg>` too. "An svg appeared" is therefore not an assertion — hence the
`aria-roledescription` check and the shape counts.

The input set is the generated diagrams (`GENERATED` in support.py) plus
whatever `.mer` files are in `diagrams/`. Gallery diagrams are git-ignored, so a
clean checkout — and CI — has none; the generated ones are what keep the set
from ever being empty. They also carry exact shape counts, which is the half
that catches a diagram that still renders but has lost part of itself. A local
gallery diagram gets the render check only: its shape is the author's
business, not this repo's.
"""

from __future__ import annotations

import pytest
from playwright.sync_api import Page

from support import EXAMINED, GENERATED, GOOD_ROLE, _diagram_slugs, render


def _params() -> list:
    generated = [pytest.param(slug, True, id=f"generated:{slug}") for slug in GENERATED]
    gallery = [pytest.param(slug, False, id=f"gallery:{slug}") for slug in _diagram_slugs()]
    return generated + gallery


def test_the_input_set_is_not_empty() -> None:
    """A zero here fails rather than quietly parametrising nothing below."""
    assert GENERATED, "no generated diagrams — this tier would pass over an empty set"
    slugs = _diagram_slugs()
    print(
        f"\ne2e input set: {len(GENERATED)} generated + {len(slugs)} gallery "
        f"diagram(s)" + (f" — {', '.join(slugs)}" if slugs else "")
    )


@pytest.mark.parametrize(("slug", "generated"), _params())
def test_diagram_renders_an_svg_that_is_not_the_error_graphic(
    page: Page, generated_server: str, app_server: str, slug: str, generated: bool
) -> None:
    measured = render(page, slug, generated_server if generated else app_server)

    assert measured["svg"], f"{slug}: no <svg> inside #zoom-pane"
    assert measured["role"] == GOOD_ROLE, (
        f"{slug}: Mermaid rendered its ERROR graphic "
        f"(aria-roledescription={measured['role']!r}). The page is still a "
        f"valid 200 — this is exactly the failure no other tier can see. "
        f"Check the .mer source for a syntax error or an unbalanced quote."
    )
    assert measured["errorMarks"] == 0, (
        f"{slug}: {measured['errorMarks']} error element(s) in the rendered svg"
    )
    assert measured["width"] > 0 and measured["height"] > 0, (
        f"{slug}: rendered svg has an empty viewBox {measured['width']}x"
        f"{measured['height']}"
    )
    EXAMINED.add(slug)


@pytest.mark.parametrize("slug", list(GENERATED))
def test_generated_diagram_shape_counts(
    page: Page, generated_server: str, slug: str
) -> None:
    """Nodes, subgraphs and edges, against the counts in `GENERATED`.

    Catches a diagram that still renders but has lost half of itself — an edge
    that silently stopped resolving, a subgraph that collapsed.
    """
    _source, expected = GENERATED[slug]
    measured = render(page, slug, generated_server)
    assert measured["role"] == GOOD_ROLE, (
        f"{slug}: Mermaid rendered its error graphic; counts are meaningless"
    )
    actual = {k: measured[k] for k in ("nodes", "subgraphs", "edges")}
    assert actual == expected, (
        f"{slug}: rendered shape counts differ from GENERATED in support.py\n"
        f"  expected : {expected}\n"
        f"  rendered : {actual}"
    )
    EXAMINED.add(slug)
