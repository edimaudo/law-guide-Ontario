from __future__ import annotations

import json
import os
from pathlib import Path
from urllib.parse import urlparse

import pytest
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright

from law_guide.main import app as main_app

ROOT = Path(__file__).resolve().parents[1]


def _browser_path() -> str | None:
    configured = os.getenv("CHROMIUM_PATH")
    if not configured and Path("/usr/bin/chromium").is_file():
        configured = "/usr/bin/chromium"
    return configured


def _install_actual_app(page, locale: str, client: TestClient, origin: str, scenario: str = "none") -> None:
    """Execute the actual rendered application, browser runtime and app JavaScript.

    Browser-origin API calls are bridged to the real FastAPI TestClient. Only the
    selected model endpoint is controlled, so protocol journeys do not rely on a
    live provider account.
    """
    html = client.get(f"/?lang={locale}").text
    css = (ROOT / "law_guide/static/css/site.css").read_text(encoding="utf-8")
    html = html.replace('<link rel="stylesheet" href="/static/css/site.css">', f"<style>{css}</style>")
    html = html.replace('<script src="/static/js/agent-runtime.js" defer></script>', "")
    html = html.replace('<script src="/static/js/app.js" defer></script>', "")
    page.set_content(html, wait_until="load")

    def api_bridge(url: str, method: str, body: str | None, request_headers: dict | None = None):
        parsed = urlparse(url)
        headers = dict(request_headers or {})
        if body is not None and not any(key.lower() == "content-type" for key in headers):
            headers["Content-Type"] = "application/json"
        response = client.request(
            method,
            (parsed.path or "/") + (f"?{parsed.query}" if parsed.query else ""),
            headers=headers,
            content=body,
        )
        response_headers = {
            key: value for key, value in response.headers.items()
            if key.lower() in {"content-type", "content-disposition", "cache-control", "content-security-policy", "access-control-allow-origin"}
        }
        return {"status": response.status_code, "headers": response_headers, "body": response.content.decode("utf-8", errors="replace")}

    page.expose_function("lgoApiBridge", api_bridge)
    page.evaluate(f"""() => {{
      window.LawGuideAgentRuntimeConfig = {{baseUrl: {json.dumps(origin + '/')}}};
      const store = window.__lgoStore || (window.__lgoStore = new Map());
      Object.defineProperty(window, 'localStorage', {{ configurable: true, value: {{
        getItem: key => store.has(String(key)) ? store.get(String(key)) : null,
        setItem: (key, value) => store.set(String(key), String(value)),
        removeItem: key => store.delete(String(key)),
        clear: () => store.clear(),
      }}}});
      window.__apiRequests = [];
      window.__apiResponses = [];
      window.__modelRequests = [];
      window.__externalRequests = [];
      let modelRequestNumber = 0;
      const scenario = {json.dumps(scenario)};
      const nativeFetch = window.fetch.bind(window);
      window.fetch = async (input, init = {{}}) => {{
        const url = typeof input === 'string' ? input : input.url;
        const target = new URL(url, window.LawGuideAgentRuntimeConfig.baseUrl);
        const method = (init.method || (input instanceof Request ? input.method : 'GET')).toUpperCase();
        const sourceHeaders = new Headers(init.headers || (input instanceof Request ? input.headers : undefined));
        if (target.origin === 'https://model.example' && scenario !== 'none') {{
          const requestBody = init.body || null;
          window.__modelRequests.push({{url: target.href, method, authorization: sourceHeaders.get('Authorization'), body: requestBody ? JSON.parse(requestBody) : null}});
          const callNumber = modelRequestNumber++;
          const toolCall = (name, args, id) => ({{choices:[{{delta:{{tool_calls:[{{index:0,id,type:'function',function:{{name,arguments:JSON.stringify(args)}}}}]}}}}]}});
          let answer;
          if (scenario === 'unauthorized') {{
            return new Response(JSON.stringify({{error:{{message:'Invalid API key'}}}}), {{status:401,headers:{{'Content-Type':'application/json'}}}});
          }} else if (scenario === 'oversized') {{
            answer = {{choices:[{{delta:{{content:'x'.repeat(110000)}}}}]}};
          }} else if (scenario === 'internal') {{
            const answers = [
              toolCall('ontario_law_researcher', {{question:'My landlord gave me an N12 notice. What should I check?',locale:'en-CA'}}, 'root-research-call'),
              toolCall('website_search_legal_qa', {{question:'What information does Ontario provide about an N12 notice?',locale:'en-CA'}}, 'research-search-call'),
              {{choices:[{{delta:{{content:'The source search returned Ontario N12 notice information and official references.'}}}}]}},
              toolCall('intake_packet_builder', {{pathway_title:'N12 notice review',required_docs:['Copy of the N12 notice'],next_steps:['Check the reason and dates on the notice'],locale:'en-CA'}}, 'root-packet-call'),
              toolCall('website_update_intake_checklist', {{pathway_title:'N12 notice review',required_docs:['Copy of the N12 notice'],next_steps:['Check the reason and dates on the notice'],locale:'en-CA'}}, 'packet-write-call'),
              {{choices:[{{delta:{{content:'I updated your action checklist using the local workspace.'}}}}]}},
              {{choices:[{{delta:{{content:'I found Ontario source material and updated your local N12 action checklist. Review the source links and confirm the rules for your situation.'}}}}]}}
            ];
            answer = answers[callNumber] || {{choices:[{{delta:{{content:'No further action is available.'}}}}]}};
          }} else if (scenario === 'directory') {{
            answer = callNumber === 0
              ? toolCall('website_search_clinic_directory', {{postal_prefix:'M3J',legal_topic:'housing',locale:'en-CA'}}, 'root-directory-call')
              : {{choices:[{{delta:{{content:'The local directory returned office listings. This does not confirm catchment, eligibility or current intake; contact an organization directly to confirm.'}}}}]}};
          }} else if (scenario === 'packet') {{
            const answers = [
              toolCall('intake_packet_builder', {{pathway_title:'N12 notice review',required_docs:['Copy of the N12 notice'],next_steps:['Check the reason and dates on the notice'],locale:'en-CA'}}, 'root-packet-call'),
              toolCall('website_prepare_printable_packet', {{pathway_title:'N12 notice review',summary:'General information summary for an N12 notice review. No personal information is included.',locale:'en-CA'}}, 'packet-export-call'),
              {{choices:[{{delta:{{content:'I prepared the printable information packet locally.'}}}}]}},
              {{choices:[{{delta:{{content:'Your printable N12 information packet is ready. It was not sent outside this website.'}}}}]}}
            ];
            answer = answers[callNumber] || {{choices:[{{delta:{{content:'No further action is available.'}}}}]}};
          }} else {{
            answer = {{choices:[{{delta:{{content:'The assistant completed the request.'}}}}]}};
          }}
          const stream = `data: ${{JSON.stringify(answer)}}\n\ndata: [DONE]\n\n`;
          return new Response(stream, {{status:200, headers:{{'Content-Type':'text/event-stream','Cache-Control':'no-store'}}}});
        }}
        if (target.origin !== new URL(window.LawGuideAgentRuntimeConfig.baseUrl).origin) {{
          window.__externalRequests.push({{url:target.href,method}});
          return nativeFetch(input, init);
        }}
        const body = init.body || null;
        const headers = {{}};
        sourceHeaders.forEach((value, key) => headers[key] = value);
        if (target.pathname.startsWith('/api/')) {{
          let parsedBody = null;
          if (body) {{ try {{ parsedBody = JSON.parse(body); }} catch (_) {{ parsedBody = '[non-json]'; }} }}
          window.__apiRequests.push({{url:target.pathname,method,body:parsedBody}});
        }}
        const result = await window.lgoApiBridge(target.href, method, body, headers);
        if (target.pathname.startsWith('/api/')) window.__apiResponses.push({{url:target.pathname,status:result.status,body:result.body}});
        return new Response(result.body, {{status:result.status,headers:new Headers(result.headers)}});
      }};
    }}""")
    page.add_script_tag(content=(ROOT / "law_guide/static/js/agent-runtime.js").read_text(encoding="utf-8"))
    page.add_script_tag(content=(ROOT / "law_guide/static/js/app.js").read_text(encoding="utf-8"))


def _configure_custom_router(page) -> None:
    if page.locator("#conversation-entry").evaluate("el => el.classList.contains('is-collapsed')"):
        page.locator("#conversation-reopen").click()
    page.locator("#conversation-configure-provider").click()
    assert page.locator("#inference-status").is_hidden()
    assert page.locator("#assistant-dialog [data-close-dialog=assistant-dialog]").count() == 1
    page.locator("#inference-provider").select_option("custom")
    page.locator("#inference-endpoint").fill("https://model.example/v1")
    page.locator("#inference-model").fill("browser-test-model")
    page.locator("#inference-key").fill("browser-test-secret")
    page.locator("#save-inference").click()
    assert page.locator("#inference-status").is_visible()
    assert "Router saved" in page.locator("#inference-status").inner_text()
    assert page.locator("#conversation-provider-setup").is_hidden()
    assert page.locator("#conversation-active").is_visible()
    page.locator("#assistant-dialog [data-close-dialog=assistant-dialog]").click()


def _complete_guided_pathway(page) -> None:
    page.locator("#search-input").fill("My landlord says a family member wants to move in.")
    page.locator("#search-form button[type=submit]").click()
    page.locator("#pathway-content").wait_for(state="visible")
    for _ in range(3):
        page.locator("#step-next").click()
    page.locator("#action-workspace > summary").click()


@pytest.mark.browser
def test_bilingual_search_and_read_only_directory_stay_inside_law_guide(live_services):
    origin = live_services["main"].rstrip("/")
    client = TestClient(main_app, base_url=origin)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=_browser_path())
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(6000)
        errors: list[str] = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        _install_actual_app(page, "en-CA", client, origin)
        page.wait_for_function("() => document.querySelector('#inspector-network').textContent.includes('browser-executed Ontario')")

        assert page.locator("#search-input").is_visible()
        assert page.locator("#guided").is_hidden()
        assert page.locator("#legal-help").evaluate("el => el.parentElement.classList.contains('legal-help-section')")
        assert page.locator(".legal-help-section").evaluate("el => el.parentElement.classList.contains('landing-content-column')")
        assert page.locator(".legal-help-section").evaluate("el => el.previousElementSibling.classList.contains('topic-explorer')")
        assert page.locator("#clinic-status").is_hidden()
        assert page.locator("#clinic-status").inner_text() == ""
        topic_bottom = page.locator(".topic-grid").evaluate("el => el.getBoundingClientRect().bottom")
        help_top = page.locator(".legal-help-section").evaluate("el => el.getBoundingClientRect().top")
        assert help_top > topic_bottom + 20
        page.locator(".topic-card.topic-housing").click()
        assert page.locator("#search-input").input_value() == "My landlord says they want to move in"
        page.locator("#search-input").fill("My landlord says a family member wants to move in.")
        page.locator("#search-form button[type=submit]").click()
        page.locator("#pathway-content").wait_for(state="visible")
        assert page.locator("#guided-step-title").inner_text() == "Check your notice"
        assert page.locator("#guided-step-summary").inner_text()

        page.locator("#legal-help > summary").click()
        page.locator("#clinic-postal-prefix").fill("M3J")
        page.locator("#clinic-form button[type=submit]").click()
        page.locator("#clinic-dialog").wait_for(state="visible")
        assert "this Law Guide Ontario website" in page.locator("#clinic-consent-intro").inner_text()
        assert "Nothing is sent to a clinic" in page.locator("#clinic-consent-intro").inner_text()
        assert "Law Guide Ontario" in page.locator("#directory-destination").inner_text()
        page.locator("#approve-clinic").click()
        page.wait_for_function("() => document.querySelector('#clinic-results').textContent.includes('does not establish')")
        request = next(item for item in page.evaluate("window.__apiRequests") if item["url"] == "/api/clinic-directory/lookup")
        assert set(request["body"]) == {"postal_prefix", "legal_topic", "locale"}
        assert request["body"]["postal_prefix"] == "M3J"
        assert page.locator("#clinic-result-card").count() == 0  # Cards are created as articles, not a fixed template node.
        assert page.locator("#clinic-results article").count() == 2
        assert page.evaluate("window.__externalRequests") == []

        french_page = browser.new_page(viewport={"width": 1440, "height": 1000})
        _install_actual_app(french_page, "fr-CA", client, origin)
        french_page.wait_for_function("() => document.querySelector('#inspector-network').textContent.includes('browser-executed Ontario')")
        assert french_page.locator("html").get_attribute("lang") == "fr-CA"
        assert french_page.locator("#search-input").is_visible()
        assert french_page.locator("#clinic-status").is_hidden()
        assert french_page.locator("#legal-help").evaluate("el => el.parentElement.classList.contains('legal-help-section')")
        assert french_page.locator(".legal-help-section").evaluate("el => el.parentElement.classList.contains('landing-content-column')")
        assert french_page.locator("#legal-help-heading").inner_text() == "Trouver de l’aide juridique gratuite"
        french_page.locator(".topic-card.topic-family").click()
        assert french_page.locator("#search-input").input_value() == "Je me sépare de mon conjoint"
        assert not errors, errors
        browser.close()


@pytest.mark.browser
def test_byok_internal_agent_delegation_and_directory_action_use_first_party_api(live_services):
    origin = live_services["main"].rstrip("/")
    client = TestClient(main_app, base_url=origin)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=_browser_path())
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(7000)
        errors: list[str] = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        _install_actual_app(page, "en-CA", client, origin, scenario="internal")
        page.wait_for_function("() => document.querySelector('#inspector-network').textContent.includes('browser-executed Ontario')")
        _configure_custom_router(page)
        _complete_guided_pathway(page)
        page.locator("#intake-full-name").fill("Private Packet Person")
        page.locator("#assistant-question").fill("Research the N12 rules and update my action checklist.")
        page.locator("#assistant-form button[type=submit]").click()
        page.locator("#action-confirm-dialog").wait_for(state="visible")
        assert "write" in page.locator("#action-confirm-description").inner_text().lower()
        page.locator("#action-confirm-approve").click()
        page.wait_for_function("() => document.querySelector('#assistant-answer').textContent.includes('updated your local N12 action checklist')")
        model_requests = page.evaluate("window.__modelRequests")
        assert len(model_requests) >= 6
        assert all(item["authorization"] == "Bearer browser-test-secret" for item in model_requests)
        offered_tools = {
            tool.get("function", {}).get("name")
            for request in model_requests
            for tool in (request.get("body") or {}).get("tools", [])
        }
        assert {"website_search_legal_qa", "website_update_intake_checklist"}.issubset(offered_tools)
        assert "search_legal_qa" not in offered_tools
        assert "update_intake_checklist" not in offered_tools
        request_bodies = json.dumps([item["body"] for item in page.evaluate("window.__modelRequests")])
        assert "Private Packet Person" not in request_bodies
        assert "Private Packet Person" not in json.dumps(page.evaluate("window.__apiRequests"))
        assert page.evaluate("window.__externalRequests") == []
        assert page.locator("#assistant-empty").is_hidden()
        assert page.locator("#assistant-answer .chat-message-user").count() == 1
        assert page.locator("#assistant-answer .chat-message-assistant").count() == 1
        page.locator("#assistant-question").fill("What should I do next?")
        page.locator("#assistant-submit").click()
        page.wait_for_function("() => document.querySelector('#assistant-answer').textContent.includes('No further action is available.')")
        assert page.locator("#assistant-answer .chat-message-user").count() == 2
        assert page.locator("#assistant-answer .chat-message-assistant").count() == 2
        latest_request = page.evaluate("window.__modelRequests[window.__modelRequests.length - 1]")
        assert "Previous conversation (for context only)" in latest_request["body"]["messages"][1]["content"]

        directory_page = browser.new_page(viewport={"width": 1440, "height": 1000})
        _install_actual_app(directory_page, "en-CA", client, origin, scenario="directory")
        directory_page.wait_for_function("() => document.querySelector('#inspector-network').textContent.includes('browser-executed Ontario')")
        _configure_custom_router(directory_page)
        _complete_guided_pathway(directory_page)
        directory_page.locator("#assistant-question").fill("Find legal clinics for postal prefix M3J.")
        directory_page.locator("#assistant-form button[type=submit]").click()
        directory_page.wait_for_function("() => document.querySelector('#assistant-answer').textContent.includes('local directory returned')")
        directory_request = next(item for item in directory_page.evaluate("window.__apiRequests") if item["url"] == "/api/clinic-directory/lookup")
        assert set(directory_request["body"]) == {"postal_prefix", "legal_topic", "locale"}
        directory_tools = {
            tool.get("function", {}).get("name")
            for request in directory_page.evaluate("window.__modelRequests")
            for tool in (request.get("body") or {}).get("tools", [])
        }
        assert "website_search_clinic_directory" in directory_tools
        assert directory_page.evaluate("window.__externalRequests") == []
        assert not errors, errors
        browser.close()


@pytest.mark.browser
def test_packet_action_requires_confirmation_and_remains_local(live_services):
    origin = live_services["main"].rstrip("/")
    client = TestClient(main_app, base_url=origin)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=_browser_path())
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(7000)
        errors: list[str] = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        _install_actual_app(page, "en-CA", client, origin, scenario="packet")
        page.wait_for_function("() => document.querySelector('#inspector-network').textContent.includes('browser-executed Ontario')")
        _configure_custom_router(page)
        _complete_guided_pathway(page)
        page.locator("#assistant-question").fill("Prepare a printable summary of the N12 information.")
        page.locator("#assistant-form button[type=submit]").click()
        page.locator("#action-confirm-dialog").wait_for(state="visible")
        assert "irreversible" in page.locator("#action-confirm-description").inner_text()
        packet_tools = {
            tool.get("function", {}).get("name")
            for request in page.evaluate("window.__modelRequests")
            for tool in (request.get("body") or {}).get("tools", [])
        }
        assert "website_prepare_printable_packet" in packet_tools
        with page.expect_popup() as popup:
            page.locator("#action-confirm-approve").click()
        print_page = popup.value
        print_page.wait_for_load_state("domcontentloaded")
        assert "N12 notice review" in print_page.locator("h1").inner_text()
        assert page.evaluate("window.__externalRequests") == []
        assert not errors, errors
        print_page.close()
        browser.close()


@pytest.mark.browser
def test_model_stream_response_size_is_bounded(live_services):
    origin = live_services["main"].rstrip("/")
    client = TestClient(main_app, base_url=origin)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=_browser_path())
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(7000)
        _install_actual_app(page, "en-CA", client, origin, scenario="oversized")
        page.wait_for_function("() => document.querySelector('#inspector-network').textContent.includes('browser-executed Ontario')")
        _configure_custom_router(page)
        _complete_guided_pathway(page)
        page.locator("#assistant-question").fill("Explain the general Ontario legal information workflow.")
        page.locator("#assistant-form button[type=submit]").click()
        page.wait_for_function("() => document.querySelector('#assistant-status').textContent.includes('response-size limit')")
        assert len(page.locator("#assistant-answer").inner_text()) <= 12000
        assert page.evaluate("window.__externalRequests") == []
        browser.close()


@pytest.mark.browser
def test_redesigned_homepage_reflows_and_keeps_display_controls_working(live_services):
    origin = live_services["main"].rstrip("/")
    client = TestClient(main_app, base_url=origin)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=_browser_path())
        page = browser.new_page(viewport={"width": 320, "height": 860})
        page.set_default_timeout(6000)
        _install_actual_app(page, "en-CA", client, origin)
        page.wait_for_function("() => document.querySelector('#inspector-network').textContent.includes('browser-executed Ontario')")

        assert page.locator(".topic-card").count() == 5
        assert page.locator("#conversation-entry").evaluate("el => el.classList.contains('is-collapsed')")
        assert page.locator(".conversation-panel").is_hidden()
        assert page.locator("#conversation-reopen").is_visible()
        assert page.locator("#conversation-active").is_hidden()
        assert page.locator(".topic-explorer").evaluate("el => el.getBoundingClientRect().top") < page.locator("#conversation-entry").evaluate("el => el.getBoundingClientRect().top")
        page.locator("#conversation-reopen").click()
        assert page.locator("#conversation-provider-setup").is_visible()
        assert page.locator("#conversation-provider-list li").all_inner_texts() == [
            "OpenRouter", "OpenAI", "Mozilla Otari", "Local Ollama", "Custom OpenAI-compatible provider"
        ]
        page.locator("#conversation-configure-provider").click()
        assert page.locator("#assistant-dialog").is_visible()
        page.locator("#assistant-dialog [data-close-dialog=assistant-dialog]").click()
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.locator("#access-open").click()
        page.locator("[data-scale=large]").click()
        assert page.locator("html").get_attribute("data-scale") == "large"
        page.locator("#high-contrast").check()
        assert page.locator("html").get_attribute("data-contrast") == "on"
        page.locator("#theme-toggle").click()
        assert page.locator("html").get_attribute("data-theme") == "dark"
        page.locator("#close-access").click()
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.locator(".topic-card.topic-benefits").click()
        assert page.locator("#search-input").input_value() == "My ODSP benefits were cut off"

        page.set_viewport_size({"width": 1440, "height": 1000})
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        sidebar = page.locator("#conversation-entry")
        content = page.locator(".landing-content-column")
        assert sidebar.evaluate("el => el.getBoundingClientRect().left") > page.evaluate("window.innerWidth / 2")
        assert sidebar.evaluate("el => el.getBoundingClientRect().right") <= page.evaluate("window.innerWidth - 20")
        assert sidebar.evaluate("el => el.getBoundingClientRect().right") <= page.evaluate("window.innerWidth")
        assert sidebar.evaluate("el => getComputedStyle(el).position") == "relative"
        # Keep the original 70rem page shell; the assistant must not widen the site.
        # The 150% accessibility scale intentionally makes the viewport gutters larger.
        expected_shell = page.evaluate("Math.min(70 * parseFloat(getComputedStyle(document.documentElement).fontSize), window.innerWidth - 3 * parseFloat(getComputedStyle(document.documentElement).fontSize))")
        assert page.locator("main").evaluate("el => Math.round(el.getBoundingClientRect().width)") == round(expected_shell)
        assert page.locator(".header-inner").evaluate("el => Math.round(el.getBoundingClientRect().width)") == round(expected_shell)
        assert page.locator("main").evaluate("el => Math.abs(el.getBoundingClientRect().left - (window.innerWidth - el.getBoundingClientRect().width) / 2) < 1")
        assert page.locator(".legal-notice").evaluate("el => Boolean(el.compareDocumentPosition(document.querySelector('#conversation-entry')) & Node.DOCUMENT_POSITION_FOLLOWING)")
        assert page.locator("#conversation-entry").evaluate("el => getComputedStyle(el).position") == "relative"
        assert page.locator(".landing-footer-row").evaluate("el => getComputedStyle(el).display") == "grid"
        page.locator("#conversation-hide").click()
        assert page.locator(".conversation-panel").is_hidden()
        assert page.locator("#conversation-reopen").is_visible()
        page.locator("#conversation-reopen").click()
        assert page.locator(".conversation-panel").is_visible()
        browser.close()

@pytest.mark.browser
def test_assistant_opens_upward_without_changing_page_height(live_services):
    origin = live_services["main"].rstrip("/")
    client = TestClient(main_app, base_url=origin)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=_browser_path())
        page = browser.new_page(viewport={"width": 1440, "height": 810})
        page.set_default_timeout(6000)
        _install_actual_app(page, "en-CA", client, origin)
        page.wait_for_function("() => document.querySelector('#inspector-network').textContent.includes('browser-executed Ontario')")

        original = page.evaluate("""() => ({
          height: document.documentElement.scrollHeight,
          heroTop: document.querySelector('.hero-shell').getBoundingClientRect().top + scrollY,
          heroWidth: document.querySelector('.hero-shell').getBoundingClientRect().width,
          topicsTop: document.querySelector('.topic-grid').getBoundingClientRect().top + scrollY,
          topicsBottom: document.querySelector('.topic-grid').getBoundingClientRect().bottom + scrollY,
          footerHeight: document.querySelector('.landing-footer-row').getBoundingClientRect().height,
          noticeHeight: document.querySelector('.legal-notice').getBoundingClientRect().height
        })""")
        sidebar = page.locator("#conversation-entry")
        assert sidebar.evaluate("el => el.classList.contains('is-collapsed')")
        assert page.locator("#conversation-reopen").is_visible()
        assert page.locator(".conversation-panel").is_hidden()
        assert sidebar.evaluate("el => getComputedStyle(el).position") == "relative"
        assert sidebar.evaluate("el => el.getBoundingClientRect().left > innerWidth / 2")
        assert original["footerHeight"] <= original["noticeHeight"] + 2

        page.locator("#conversation-reopen").click()
        assert page.locator(".conversation-panel").is_visible()
        expanded = page.evaluate("""() => ({
          height: document.documentElement.scrollHeight,
          heroTop: document.querySelector('.hero-shell').getBoundingClientRect().top + scrollY,
          heroWidth: document.querySelector('.hero-shell').getBoundingClientRect().width,
          topicsTop: document.querySelector('.topic-grid').getBoundingClientRect().top + scrollY,
          topicsBottom: document.querySelector('.topic-grid').getBoundingClientRect().bottom + scrollY,
          panelTop: document.querySelector('.conversation-panel').getBoundingClientRect().top + scrollY,
          panelBottom: document.querySelector('.conversation-panel').getBoundingClientRect().bottom,
          launcherTop: document.querySelector('#conversation-reopen').getBoundingClientRect().top,
          sidebarPosition: getComputedStyle(document.querySelector('#conversation-entry')).position,
          panelPosition: getComputedStyle(document.querySelector('.conversation-panel')).position
        })""")
        assert expanded["heroTop"] == original["heroTop"]
        assert expanded["heroWidth"] == original["heroWidth"]
        assert expanded["topicsTop"] == original["topicsTop"]
        assert expanded["topicsBottom"] == original["topicsBottom"]
        assert expanded["height"] == original["height"]
        assert expanded["sidebarPosition"] == "relative"
        assert expanded["panelPosition"] == "absolute"
        assert abs((expanded["launcherTop"] - expanded["panelBottom"]) - 12) < 1

        page.locator("#conversation-hide").click()
        assert page.evaluate("document.documentElement.scrollHeight") == original["height"]

        page.set_viewport_size({"width": 390, "height": 844})
        mobile_before = page.evaluate("document.documentElement.scrollHeight")
        mobile_topics_top = page.locator(".topic-grid").evaluate("el => el.getBoundingClientRect().top + scrollY")
        page.locator("#conversation-reopen").click()
        assert page.locator(".conversation-panel").is_visible()
        mobile_after = page.evaluate("document.documentElement.scrollHeight")
        assert mobile_after == mobile_before
        assert page.locator(".topic-grid").evaluate("el => el.getBoundingClientRect().top + scrollY") == mobile_topics_top
        assert page.locator("#conversation-entry").evaluate("el => getComputedStyle(el).position") == "relative"
        assert page.locator(".conversation-panel").evaluate("el => getComputedStyle(el).position") == "absolute"
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        page.locator("#conversation-hide").click()
        assert page.evaluate("document.documentElement.scrollHeight") == mobile_before
        browser.close()

@pytest.mark.browser
def test_invalid_provider_credentials_show_settings_guidance(live_services):
    origin = live_services["main"].rstrip("/")
    client = TestClient(main_app, base_url=origin)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=_browser_path())
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(7000)
        _install_actual_app(page, "en-CA", client, origin, scenario="unauthorized")
        page.wait_for_function("() => document.querySelector('#inspector-network').textContent.includes('browser-executed Ontario')")
        _configure_custom_router(page)
        page.locator("#assistant-question").fill("Explain the general steps for an Ontario tenant who receives an N12 notice.")
        page.locator("#assistant-submit").click()
        page.wait_for_function("() => document.querySelector('#assistant-status').textContent.includes('API key was rejected')")
        assert "Assistant settings" in page.locator("#assistant-status").inner_text()
        assert page.locator("#conversation-active").is_visible()
        browser.close()

