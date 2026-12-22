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
    assert 'aria-describedby="search-help"' not in HTML
    assert 'class="visually-hidden" for="search-input"' in HTML
    assert 'id="search-help"' not in HTML
    assert 'aria-describedby="clinic-prefix-help"' in HTML
    assert 'id="guided-step-title" tabindex="-1"' in HTML
    assert 'aria-labelledby="guided-step-title"' in HTML


def test_buttons_and_dialogs_have_accessible_names_and_keyboard_semantics():
    for match in re.finditer(r'<button\b([^>]*)>(.*?)</button>', HTML, re.S):
        attributes, body = match.groups()
        assert body.strip() or 'aria-label=' in attributes
    assert HTML.count('<dialog') == 6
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
    assert ':root[data-contrast="on"] .topic-card' in CSS and 'background: var(--surface)' in CSS[CSS.index(':root[data-contrast="on"] .topic-card'):CSS.index(':root[data-contrast="on"] .topic-card') + 260]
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
    assert contrast('#00695c', '#f7f9fa') >= 3.0
    assert contrast('#69dbc5', '#1b2b36') >= 3.0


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


def test_read_only_directory_is_embedded_in_the_main_application():
    assert 'id="legal-help"' in HTML
    assert 'class="legal-help-card" id="legal-help"' in HTML
    assert 'class="legal-help-section" aria-labelledby="legal-help-heading"' in HTML
    assert 'data-i18n="legalHelpAction"' in HTML
    assert HTML.index('class="topic-grid"') < HTML.index('class="legal-help-section"')
    assert 'id="clinic-status" role="status" aria-live="polite" aria-atomic="true" hidden' in HTML
    assert 'support-section' not in HTML and 'support-section' not in CSS
    assert '.legal-help-card[open] { grid-column: 1 / -1; }' not in CSS
    assert '#clinic-status.error { border: 0; background: transparent;' in CSS
    assert 'id="clinic-form"' in HTML
    assert 'id="clinic-search-mode"' in HTML
    assert 'id="clinic-results"' in HTML
    assert 'Nothing is sent to a clinic.' in HTML
    assert 'directoryDestination' in JS
    assert '/api/clinic-directory/lookup' in JS
    assert '/api/clinic-directory/search' in JS
    assert 'referral' not in HTML.lower()


def test_repository_is_a_single_application_without_a_clinic_peer_package():
    assert (ROOT / "law_guide" / "main.py").is_file()
    assert (ROOT / "law_guide" / "data" / "ontario_clinics.json").is_file()
    assert (ROOT / "law_guide" / "services" / "clinic_directory.py").is_file()
    assert not (ROOT / "clinic_finder").exists()
    assert not (ROOT / "backend").exists()
    assert not (ROOT / "frontend").exists()
    assert not (ROOT / "app").exists()
    project = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'include = ["law_guide*", "agentic_pii_guard*"]' in project
    assert "law_guide = [" in project
    assert "clinic_finder" not in project


def test_no_clinic_referral_configuration_or_peer_endpoint_remains():
    env_example = (ROOT / ".env.example").read_text(encoding="utf-8").lower()
    workflow = (ROOT / ".github" / "workflows" / "clinic-directory-weekly-check.yml").read_text(encoding="utf-8")
    launcher = (ROOT / "scripts" / "run_local.py").read_text(encoding="utf-8")
    assert "referral" not in env_example
    assert "clinic_finder" not in env_example
    assert "clinic_finder" not in workflow
    assert "clinic_finder" not in launcher


def test_guided_flow_is_progressive_and_does_not_use_numbered_steps():
    assert 'id="guided-step"' in HTML
    assert 'id="guided-step-title" tabindex="-1"' in HTML
    assert 'id="step-next"' in HTML and 'id="step-back"' in HTML
    assert 'id="other-options"' in HTML and 'id="other-options" class="other-options" aria-labelledby="other-options-title" hidden' in HTML
    assert '<ol' not in HTML
    assert 'id="pathway-steps"' not in HTML
    assert "addEventListener('click'" in JS
    assert "renderCurrentStep(true)" in JS




def test_homepage_has_five_accessible_topic_starters_with_working_examples():
    assert 'class="topic-explorer"' in HTML
    assert 'class="header-actions" role="group" aria-label=' in HTML
    assert HTML.count('class="topic-card topic-') == 5
    assert 'data-example-query=' in HTML
    assert "document.querySelectorAll('[data-example-query]')" in JS
    assert "searchInput.value = button.dataset.exampleQuery" in JS
    assert "window.matchMedia?.('(prefers-reduced-motion: reduce)')" in JS
    assert 'id="search-input"' in HTML


def test_system_visual_language_uses_platform_typography_and_neutral_surfaces():
    assert '-apple-system' in CSS
    assert '"SF Pro Text"' in CSS and '"SF Pro Display"' in CSS
    assert '--page: #f5f5f7' in CSS
    assert '--surface: #ffffff' in CSS
    assert '--ink: #1d1d1f' in CSS
    assert '--muted: #636366' in CSS
    assert '--primary: #0066cc' in CSS
    assert 'fonts.googleapis.com' not in CSS
    assert 'font-face' not in CSS.lower()
    assert contrast('#1d1d1f', '#f5f5f7') >= 7
    assert contrast('#636366', '#f5f5f7') >= 4.5
    assert contrast('#ffffff', '#0066cc') >= 4.5
    assert contrast('#f5f5f7', '#1c1c1e') >= 7
    assert ':root[data-theme="dark"]' in CSS
    assert ':root[data-contrast="on"]' in CSS
    assert ':root[data-contrast="on"] .topic-card' in CSS and 'background: var(--surface)' in CSS[CSS.index(':root[data-contrast="on"] .topic-card'):CSS.index(':root[data-contrast="on"] .topic-card') + 260]
    assert '.topic-card' in CSS and 'background: var(--surface)' in CSS[CSS.index('.topic-card {'):CSS.index('.topic-card {') + 900]
    assert '--topic-tint' not in CSS


def test_homepage_uses_a_single_search_prompt_and_uniform_topic_rows():
    assert 'search-card-heading' not in HTML
    assert 'class="search-input-wrap"' in HTML
    assert 'class="topic-icon"' in HTML
    assert HTML.count('class="topic-card topic-') == 5
    assert 'class="topic-card-copy"' in HTML
    assert 'class="topic-arrow"' in HTML
    assert 'backdrop-filter: saturate(180%) blur(20px)' in CSS
    assert 'border-radius: 12px' in CSS


def test_landing_page_copy_follows_steps_to_justice_reference_without_extra_claims():
    assert 'Free information about legal problems in Ontario.' in HTML
    assert 'Reliable, practical, and easy to understand.' in HTML
    assert 'Tell us what you’re looking for' in HTML
    assert 'class="search-help"' not in HTML
    assert 'id="search-help"' not in HTML
    assert 'class="hero-notes"' not in HTML
    assert 'Ontario law' not in HTML
    assert 'English and French' not in HTML
    assert 'Searches are not saved' not in HTML
    assert 'Clear, Ontario-specific legal information' not in HTML
    assert 'Choose an area to start with an example.' not in HTML
    assert "heroTitle: 'Free information about legal problems in Ontario.'" in JS
    assert "heroDescription: 'Reliable, practical, and easy to understand.'" in JS
    assert "heroTitle: 'Des renseignements gratuits sur les problèmes juridiques en Ontario.'" in JS
    assert "heroDescription: 'Fiables, pratiques et faciles à comprendre.'" in JS
    assert 'searchHelper:' not in JS


def test_assistant_settings_copy_is_accurate_and_dialog_has_no_empty_footer_bar():
    assistant = HTML.split('<dialog class="dialog" id="assistant-dialog"', 1)[1].split('</dialog>', 1)[0]
    assert "Choose the provider, endpoint and model used by the assistant." in assistant
    assert "Any API key you enter is saved in this browser’s local storage and sent with requests to the configured endpoint." in assistant
    assert "Scripts running on this site can access it." in assistant
    assert "Inference is optional." not in assistant
    assert 'id="inference-status" class="status-line" role="status" aria-live="polite" hidden' in assistant
    assert assistant.count('data-close-dialog="assistant-dialog"') == 1
    assert 'class="dialog-actions"><button' not in assistant
    assert 'class="inline-actions"' in assistant



def test_light_mode_interactive_borders_are_visible():
    assert contrast('#88888e', '#ffffff') >= 3.0
    assert contrast('#88888e', '#f5f5f7') >= 3.0
    assert '--border: #88888e;' in CSS
    assert '--border-subtle: #c7c7cc;' in CSS
    assert '.topic-card {' in CSS and 'border: 1px solid var(--border);' in CSS
    assert '.legal-help-summary {' in CSS and 'border: 1px solid var(--border);' in CSS


def test_packet_disclosure_matches_server_and_browser_output_paths():
    assert 'id="packet-confirm-intro"' in HTML
    assert 'id="packet-excludes"' in HTML
    assert 'id="packet-output-hint"' in HTML
    assert "packetConfirmLocalIntro" in JS and "packetConfirmIntro" in JS
    assert "packetPrintHint" in JS and "packetDownloadHint" in JS
    assert "Those fields are sent to Law Guide Ontario for PDF creation." in JS
    assert "not sent to the server, a clinic or an AI provider" in JS
    assert "ne sont transmis ni au serveur, ni à une clinique, ni à un fournisseur d’IA" in JS


def test_general_legal_information_notice_is_present_in_both_locales():
    assert 'class="legal-notice"' in HTML
    assert 'data-i18n="legalNotice"' in HTML
    assert 'general legal information, not legal advice' in JS
    assert 'renseignements juridiques généraux, et non des avis juridiques' in JS
