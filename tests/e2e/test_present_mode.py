"""E2E: Present mode, at the screen size it exists for.

Present is the answer to "this flow is unreadable at 33% inside a 960px
column": the diagram becomes the whole window, fitted to width AND height, and
may enlarge. Everything here is measured geometry at a real 1920x1080 viewport,
which is why it lives in the browser tier.
"""

from __future__ import annotations

import pytest
from playwright.sync_api import Page, expect

from support import WIDE_FLOW_SLUG, render

SCREEN = {"width": 1920, "height": 1080}

_GEOMETRY_JS = """() => {
  const vp = document.getElementById('zoom-viewport').getBoundingClientRect();
  const sizer = document.getElementById('zoom-sizer').getBoundingClientRect();
  return {
    level: parseInt(document.getElementById('zoom-level').textContent, 10),
    presenting: document.body.classList.contains('presenting'),
    hash: location.hash,
    viewport: {x: vp.x, y: vp.y, w: vp.width, h: vp.height},
    sizer: {x: sizer.x, y: sizer.y, w: sizer.width, h: sizer.height},
  };
}"""


def geometry(page: Page) -> dict:
    page.evaluate("() => new Promise(r => requestAnimationFrame(() => r(null)))")
    return page.evaluate(_GEOMETRY_JS)


def open_on_page(page: Page, base: str) -> dict:
    """The wide flow (see `WIDE_FLOW` in support.py) on its ordinary page."""
    page.set_viewport_size(SCREEN)
    render(page, WIDE_FLOW_SLUG, base)
    return geometry(page)


def test_present_fills_the_window_and_shows_the_diagram_larger(
    page: Page, generated_server: str
) -> None:
    # ARRANGE — the ordinary page, fitted into its column.
    on_page = open_on_page(page, generated_server)
    assert not on_page["presenting"]

    # ACT
    page.click("#zoom-present")
    expect(page.locator("body")).to_have_class("presenting")
    presented = geometry(page)

    # ASSERT — the viewport is the whole window...
    assert presented["viewport"] == pytest.approx(
        {"x": 0, "y": 0, "w": SCREEN["width"], "h": SCREEN["height"]}, abs=1
    )
    # ...the diagram is shown larger than the page could show it...
    assert presented["level"] > on_page["level"], (
        f"presenting at {presented['level']}% is no larger than the page's "
        f"{on_page['level']}%"
    )
    # ...and all of it is on screen, in both dimensions.
    assert presented["sizer"]["w"] <= SCREEN["width"] + 1
    assert presented["sizer"]["h"] <= SCREEN["height"] + 1
    assert presented["sizer"]["x"] >= -1 and presented["sizer"]["y"] >= -1


def test_the_present_hash_opens_straight_into_it(
    page: Page, generated_server: str
) -> None:
    """`#present` is what makes a scripted screenshot possible."""
    # ARRANGE / ACT
    page.set_viewport_size(SCREEN)
    page.goto(f"{generated_server}/diagram/{WIDE_FLOW_SLUG}#present")
    page.wait_for_selector(
        "body.presenting #zoom-pane svg[aria-roledescription]", state="attached",
        timeout=30_000,
    )
    presented = geometry(page)

    # ASSERT — fitted to the screen, not left at the page's scale.
    assert presented["viewport"]["w"] == pytest.approx(SCREEN["width"], abs=1)
    assert max(
        presented["sizer"]["w"] / SCREEN["width"],
        presented["sizer"]["h"] / SCREEN["height"],
    ) == pytest.approx(1, abs=0.02), (
        f"the diagram should touch the window on one axis, got sizer "
        f"{presented['sizer']['w']:.0f}x{presented['sizer']['h']:.0f}"
    )


@pytest.mark.parametrize("leave", ["Escape", "p", "exit-button"])
def test_leaving_present_restores_the_page(
    page: Page, generated_server: str, leave: str
) -> None:
    # ARRANGE
    on_page = open_on_page(page, generated_server)
    page.keyboard.press("p")
    expect(page.locator("body")).to_have_class("presenting")
    assert geometry(page)["hash"] == "#present"

    # ACT
    if leave == "exit-button":
        page.click("#present-exit")
    else:
        page.keyboard.press(leave)

    # ASSERT — back in the column, re-fitted to it, and the link is clean.
    expect(page.locator("body")).not_to_have_class("presenting")
    after = geometry(page)
    assert after["hash"] == ""
    assert after["viewport"]["w"] == pytest.approx(on_page["viewport"]["w"], abs=1)
    assert after["level"] == on_page["level"]
