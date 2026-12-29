"""Static dashboard asset checks that do not require a browser runtime."""

from html.parser import HTMLParser
from pathlib import Path

STATIC_DIR = Path(__file__).parents[1] / "src" / "rain_risk" / "static"


class DashboardMarkupAudit(HTMLParser):
    """Collect IDs and basic semantic landmarks from the dashboard page."""

    def __init__(self) -> None:
        super().__init__()
        self.ids: list[str] = []
        self.navigation_labels: list[str] = []
        self.main_count = 0
        self.form_ids: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        element_id = attributes.get("id")
        if element_id:
            self.ids.append(element_id)
        if tag == "nav" and attributes.get("aria-label"):
            self.navigation_labels.append(attributes["aria-label"] or "")
        if tag == "main":
            self.main_count += 1
        if tag == "form" and element_id:
            self.form_ids.append(element_id)


def test_dashboard_static_assets_exist_and_are_non_empty() -> None:
    for filename in ("index.html", "styles.css", "app.js", "mark.svg"):
        path = STATIC_DIR / filename
        assert path.is_file()
        assert path.stat().st_size > 100


def test_dashboard_markup_has_unique_ids_and_accessible_landmarks() -> None:
    parser = DashboardMarkupAudit()
    parser.feed((STATIC_DIR / "index.html").read_text(encoding="utf-8"))

    assert parser.main_count == 1
    assert "Main navigation" in parser.navigation_labels
    assert "assessment-form" in parser.form_ids
    assert len(parser.ids) == len(set(parser.ids))


def test_dashboard_document_references_local_assets() -> None:
    document = (STATIC_DIR / "index.html").read_text(encoding="utf-8")

    assert 'href="/static/styles.css"' in document
    assert 'src="/static/app.js"' in document
    assert 'href="/static/mark.svg"' in document


def test_dashboard_script_integrates_existing_rain_endpoints() -> None:
    script = (STATIC_DIR / "app.js").read_text(encoding="utf-8")

    assert '"/api/v1/risk-assessments"' in script
    assert '"/api/v1/risk-assessments/batch"' in script
    assert '"/api/v1/risk-assessments/summary"' in script
    assert '"/health/ready"' in script
    assert "localStorage" not in script
    assert "indexedDB" not in script


def test_dashboard_styles_support_mobile_and_reduced_motion() -> None:
    styles = (STATIC_DIR / "styles.css").read_text(encoding="utf-8")

    assert "@media(max-width:600px)" in styles
    assert "prefers-reduced-motion:reduce" in styles
    assert ":focus-visible" in styles
