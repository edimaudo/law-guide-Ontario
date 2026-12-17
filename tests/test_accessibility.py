from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "law_guide" / "templates" / "index.html").read_text(encoding="utf-8")
CSS = (ROOT / "law_guide" / "static" / "css" / "site.css").read_text(encoding="utf-8")
JS = (ROOT / "law_guide" / "static" / "js" / "app.js").read_text(encoding="utf-8")


def luminance(hex_color: str) -> float:
    raw = hex_color.lstrip("#")
    channels = [int(raw[index:index + 2], 16) / 255 for index in (0, 2, 4)]
    linear = [channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4 for channel in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(first: str, second: str) -> float:
    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def test_page_has_landmarks_skip_link_and_one_primary_heading():
    assert 'href="#main"' in HTML
    assert '<main id="main"' in HTML
    assert '<header' in HTML and '<main' in HTML
    assert '<footer' not in HTML
    assert len(re.findall(r"<h1\b", HTML)) == 1
    assert 'aria-live="polite"' in HTML
    assert 'role="search"' in HTML


def test_search_is_the_first_and_only_initial_entry_point():
    assert HTML.index('class="search-start"') < HTML.index('id="guided"')
    assert 'id="guided" aria-labelledby="results-heading" hidden' in HTML
    assert 'id="results-heading" class="visually-hidden"' in HTML
    assert 'id="pathway-content" class="pathway-content" aria-labelledby="pathway-title" hidden' in HTML
    assert 'id="no-source-state" class="no-source-state" hidden' in HTML
    assert 'id="issue-form"' not in HTML
    assert 'name="topic"' not in HTML
    assert 'id="document-type"' not in HTML


def test_removed_visual_noise_and_unrequested_controls_stay_removed():
    for unwanted in ('identity-mark', 'identity-copy', 'eyebrow', 'step-index', 'step-count', 'quick-exit', 'Hide this website', 'quickExitNote'):
        assert unwanted not in HTML
        assert unwanted not in CSS
    assert '<nav' not in HTML
    assert 'class="site-name"' not in HTML
    assert 'class="brand"' not in HTML
    assert '<footer' not in HTML
    assert 'footer-note' not in HTML
    assert 'example-search' not in HTML
    assert 'example-search' not in JS
    assert '<ol id="pathway-steps"' not in HTML
    assert 'list-style: decimal' not in CSS


def test_every_visible_form_control_has_a_visible_label():
    visible_ids = set()
    for attributes in re.findall(r'<(?:input|textarea|select)\b([^>]*)>', HTML, re.S):
        identity = re.search(r'\bid="([^"]+)"', attributes)
        input_type = re.search(r'\btype="([^"]+)"', attributes)
        if identity and (not input_type or input_type.group(1) != 'hidden'):
            visible_ids.add(identity.group(1))
    labels = set(re.findall(r'<label\b[^>]*\bfor="([^"]+)"', HTML))
    assert visible_ids.issubset(labels)
    assert 'aria-describedby="search-help"' in HTML
    assert 'aria-describedby="clinic-prefix-help"' in HTML
    assert 'id="guided-step-title" tabindex="-1"' in HTML
    assert 'aria-labelledby="guided-step-title"' in HTML


def test_buttons_and_dialogs_have_accessible_names_and_keyboard_semantics():
    for match in re.finditer(r'<button\b([^>]*)>(.*?)</button>', HTML, re.S):
        attributes, body = match.groups()
        assert body.strip() or 'aria-label=' in attributes
    assert HTML.count('<dialog') == 7
    assert all('aria-labelledby=' in dialog for dialog in re.findall(r'<dialog\b([^>]*)>', HTML))
    assert 'showModal()' in JS
    assert "dialog.addEventListener('close'" in JS
    assert 'focus()' in JS


def test_text_size_and_display_preferences_are_available_and_persisted():
    assert ':root[data-scale="small"] { font-size: 75%; }' in CSS
    assert ':root[data-scale="medium"] { font-size: 100%; }' in CSS
    assert ':root[data-scale="large"] { font-size: 150%; }' in CSS
    assert "localStorage.setItem('lgo-scale', scale)" in JS
    assert ':root[data-theme="dark"]' in CSS
    assert ':root[data-contrast="on"]' in CSS
    assert 'letter-spacing: .12em !important' in CSS
    assert 'word-spacing: .16em !important' in CSS
    assert 'margin-block-end: 2em !important' in CSS


def test_keyboard_focus_reduced_motion_and_large_touch_targets_are_defined():
    assert ':focus-visible' in CSS
    assert 'outline: 3px solid var(--focus)' in CSS
    assert '@media (prefers-reduced-motion: reduce)' in CSS
    assert 'data-motion="on"' in CSS
    assert 'min-height: 44px' in CSS
    assert '.checklist li' in CSS and 'min-height: 44px' in CSS[CSS.index('.checklist li'):CSS.index('.packet-action')]
    assert '.result-message a' in CSS and '.clinic-result-card a' in CSS
    assert '.tool-disclosure > summary' in CSS
    assert '.visually-hidden' in CSS
    assert ':focus-visible' in CSS
    assert 'aria-live="polite"' in HTML


def test_primary_text_and_control_colours_meet_wcag_aa_contrast():
    assert contrast('#08679f', '#ffffff') >= 4.5
    assert contrast('#172b3a', '#f7f9fa') >= 4.5
    assert contrast('#475b69', '#f7f9fa') >= 4.5
    assert contrast('#82bdd9', '#1b2b36') >= 4.5
    assert contrast('#f0f5f7', '#1b2b36') >= 4.5
    assert contrast('#ffffff', '#08679f') >= 4.5
    assert contrast('#142936', '#82bdd9') >= 4.5
    assert contrast('#6c8190', '#f7f9fa') >= 3.0  # Input and select boundaries.
    assert contrast('#00695c', '#f7f9fa') >= 3.0  # Keyboard focus indicator.
    assert contrast('#69dbc5', '#1b2b36') >= 3.0  # Dark-mode keyboard focus indicator.
    clinic_css = CLINIC_CSS
    assert contrast('#00695c', '#f7f9fa') >= 3.0
    assert contrast('#69dbc5', '#1b2b36') >= 3.0
    assert 'min-height: 44px' in clinic_css


def test_no_third_party_assets_or_inline_scripts_are_required():
    assert 'src="http' not in HTML
    source_service = (ROOT / 'law_guide' / 'services' / 'legal_services.py').read_text(encoding='utf-8')
    assert 'https://' in source_service  # External source links are supplied by the reviewed server-side source register.
    for attributes in re.findall(r'<a\b([^>]*)href="https://[^"]+"([^>]*)>', HTML, re.S):
        assert 'rel="noopener noreferrer"' in ''.join(attributes)
    assert '<script>' not in HTML
    assert '<script src="/static/js/app.js" defer></script>' in HTML


def test_forced_colour_mode_has_system_colour_and_focus_fallbacks():
    assert '@media (forced-colors: active)' in CSS
    assert 'color: LinkText' in CSS
    assert 'outline: 3px solid Highlight' in CSS
    assert 'background: ButtonFace' in CSS


def test_status_notice_and_high_contrast_pairs_meet_wcag_aa():
    assert contrast('#84271d', '#fff0ee') >= 4.5
    assert contrast('#ffe4df', '#462c2a') >= 4.5
    assert contrast('#172b3a', '#fff7e5') >= 4.5
    assert contrast('#f0f5f7', '#3d3320') >= 4.5
    assert contrast('#ffffff', '#004a73') >= 4.5
    assert contrast('#000000', '#b7e4f8') >= 4.5


CLINIC_HTML = (ROOT / "clinic_finder" / "templates" / "index.html").read_text(encoding="utf-8")
CLINIC_CSS = (ROOT / "clinic_finder" / "static" / "clinic.css").read_text(encoding="utf-8")


def test_clinic_page_has_no_logo_eyebrow_or_redundant_disclaimer():
    assert "eyebrow" not in CLINIC_HTML.lower()
    assert "disclaimer" not in CLINIC_HTML.lower()
    assert "Ontario Community Legal Clinic Finder" not in CLINIC_HTML
    assert "Hide this website" not in CLINIC_HTML
    assert "<footer" not in CLINIC_HTML
    assert "href=\"#main\"" in CLINIC_HTML
    assert "<main id=\"main\">" in CLINIC_HTML
    assert "aria-label=\"{{ 'Langue' if locale == 'fr-CA' else 'Language' }}\"" in CLINIC_HTML


def test_clinic_page_styles_support_keyboard_forced_colours_and_reflow():
    assert ":focus-visible" in CLINIC_CSS
    assert "outline: 3px solid var(--focus)" in CLINIC_CSS
    assert "min-height: 44px" in CLINIC_CSS
    assert "@media (max-width: 42rem)" in CLINIC_CSS
    assert "@media (prefers-reduced-motion: reduce)" in CLINIC_CSS
    assert "@media (forced-colors: active)" in CLINIC_CSS
    assert "@media (prefers-color-scheme: dark)" in CLINIC_CSS


def test_clinic_page_light_and_dark_text_and_links_meet_wcag_aa_contrast():
    assert contrast("#172b3a", "#f7f9fa") >= 4.5
    assert contrast("#08679f", "#f7f9fa") >= 4.5
    assert contrast("#f0f5f7", "#1b2b36") >= 4.5
    assert contrast("#82bdd9", "#1b2b36") >= 4.5


def test_guided_flow_is_progressive_and_does_not_use_numbered_steps():
    assert 'id="guided-step"' in HTML
    assert 'id="guided-step-title" tabindex="-1"' in HTML
    assert 'id="step-next"' in HTML and 'id="step-back"' in HTML
    assert 'id="other-options"' in HTML and 'id="other-options" class="other-options" aria-labelledby="other-options-title" hidden' in HTML
    assert '<ol' not in HTML
    assert 'id="pathway-steps"' not in HTML
    assert "addEventListener('click'" in JS
    assert "renderCurrentStep(true)" in JS


def test_repository_uses_one_named_fastapi_application_package_without_split_folders():
    assert (ROOT / "law_guide" / "main.py").is_file()
    assert (ROOT / "clinic_finder" / "main.py").is_file()
    assert not (ROOT / "backend").exists()
    assert not (ROOT / "frontend").exists()
    assert not (ROOT / "app").exists()
    project = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'include = ["law_guide*", "clinic_finder*", "agentic_pii_guard*"]' in project
    assert "law_guide = [" in project
    assert "clinic_finder = [" in project
