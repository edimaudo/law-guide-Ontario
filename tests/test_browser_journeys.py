from __future__ import annotations

import json
import os
from pathlib import Path
from urllib.parse import urlparse

import pytest
from fastapi.testclient import TestClient
from playwright.sync_api import sync_playwright

from law_guide.main import app as main_app
from clinic_finder.main import app as clinic_app

ROOT = Path(__file__).resolve().parents[1]


def _rendered_page(client: TestClient, locale: str) -> str:
    return client.get(f"/?lang={locale}").text


def _install_actual_app(page, locale: str, main_client: TestClient, peer_client: TestClient, main_origin: str, peer_origin: str, mock_model: bool = False, mock_scenario: str = "peer"):
    """Run real Jinja, CSS, browser runtime and FastAPI routes through a two-origin bridge."""
    html = _rendered_page(main_client, locale)
    html = html.replace('<link rel="stylesheet" href="/static/css/site.css">', f"<style>{(ROOT / 'law_guide/static/css/site.css').read_text(encoding='utf-8')}</style>")
    html = html.replace('<script src="/static/js/agent-runtime.js" defer></script>', '')
    html = html.replace('<script src="/static/js/app.js" defer></script>', '')
    page.set_content(html, wait_until="load")

    def api_bridge(url: str, method: str, body: str | None, request_headers: dict | None = None):
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}" if parsed.scheme else main_origin
        client = peer_client if origin == peer_origin else main_client
        headers = dict(request_headers or {})
        if body is not None and "Content-Type" not in headers:
            headers["Content-Type"] = "application/json"
        if client is peer_client:
            headers["Origin"] = main_origin
        response = client.request(method, (parsed.path or url) + (f"?{parsed.query}" if parsed.query else ""), headers=headers, content=body)
        response_headers = {key: value for key, value in response.headers.items() if key.lower() in {
            "content-type", "content-disposition", "access-control-allow-origin", "access-control-allow-credentials",
            "access-control-allow-methods", "access-control-allow-headers", "cache-control", "content-security-policy"
        }}
        return {"status": response.status_code, "headers": response_headers, "body": response.content.decode("utf-8", errors="replace")}

    page.expose_function("lgoApiBridge", api_bridge)
    page.evaluate(f"""() => {{
      window.LawGuideAgentRuntimeConfig = {{baseUrl: {json.dumps(main_origin + '/')}}};
      const store = window.__lgoStore || (window.__lgoStore = new Map());
      Object.defineProperty(window, 'localStorage', {{ configurable: true, value: {{
        getItem: key => store.has(String(key)) ? store.get(String(key)) : null,
        setItem: (key, value) => store.set(String(key), String(value)),
        removeItem: key => store.delete(String(key)),
        clear: () => store.clear(),
      }}}});
      window.__apiRequests = [];
      window.__apiResponses = [];
      window.__peerRequests = [];
      window.__modelRequests = [];
      window.__redirectedFetches = [];
      let modelRequestNumber = 0;
      const mockScenario = {json.dumps(mock_scenario)};
      const nativeFetch = window.fetch.bind(window);
      window.fetch = async (input, init = {{}}) => {{
        const url = typeof input === 'string' ? input : input.url;
        const target = new URL(url, window.LawGuideAgentRuntimeConfig.baseUrl);
        if ((mockScenario === 'peer-redirect' || mockScenario === 'peer-redirect-cors-deny') && target.origin === 'https://peer.example' && target.pathname.endsWith('/clinic_finder.network.json')) {{
          // The browser harness cannot intercept Chromium's automatic second request after a 302.
          // Fetch the final CORS-enabled artifact with native Fetch and expose its final response URL,
          // matching the response shape produced by browser redirect following.
          const finalUrl = 'https://cdn.example/agent-networks/clinic_finder.network.json';
          window.__redirectedFetches.push({{from: target.href, to: finalUrl}});
          const redirectedResponse = await nativeFetch(finalUrl, {{ ...init, redirect: 'follow' }});
          if (mockScenario === 'peer-redirect-cors-deny') {{
            // Playwright route.fulfill bypasses Chromium's CORS enforcement; explicitly model the
            // TypeError a browser Fetch exposes when a real CDN response fails its CORS check.
            throw new TypeError('Failed to fetch: redirected artifact blocked by CORS.');
          }}
          Object.defineProperty(redirectedResponse, 'url', {{ configurable: true, value: finalUrl }});
          return redirectedResponse;
        }}
        const isModelOrigin = target.origin === "https://model.example";
        const isAppOrigin = target.origin === {json.dumps(main_origin)} || target.origin === {json.dumps(peer_origin)};
        const method = (init.method || 'GET').toUpperCase();
        const requestHeaders = new Headers(init.headers || (input instanceof Request ? input.headers : undefined));
        if (isModelOrigin && {str(mock_model).lower()}) {{
          const requestBody = init.body || null;
          window.__modelRequests.push({{url: target.href, method, authorization: requestHeaders.get('Authorization'), body: requestBody ? JSON.parse(requestBody) : null}});
          const callNumber = modelRequestNumber++;
          const toolCall = (name, args, id) => ({{choices:[{{delta:{{tool_calls:[{{index:0,id,type:'function',function:{{name,arguments:JSON.stringify(args)}}}}]}}}}]}});
          let answer;
          if (mockScenario === 'oversized') {{
            answer = {{choices:[{{delta:{{content:'x'.repeat(110000)}}}}]}};
          }} else if (mockScenario === 'internal') {{
            const internalAnswers = [
              toolCall('ontario_law_researcher', {{question:'My landlord gave me an N12 notice. What should I check?',locale:'en-CA'}}, 'root-research-call'),
              toolCall('search_legal_qa', {{question:'What information does Ontario provide about an N12 notice?',locale:'en-CA'}}, 'research-search-call'),
              {{choices:[{{delta:{{content:'The source search returned Ontario N12 notice information and official references.'}}}}]}},
              toolCall('intake_packet_builder', {{pathway_title:'N12 notice review',required_docs:['Copy of the N12 notice'],next_steps:['Check the reason and dates on the notice'],locale:'en-CA'}}, 'root-packet-call'),
              toolCall('update_intake_checklist', {{pathway_title:'N12 notice review',required_docs:['Copy of the N12 notice'],next_steps:['Check the reason and dates on the notice'],locale:'en-CA'}}, 'packet-write-call'),
              {{choices:[{{delta:{{content:'I updated your action checklist using the local workspace.'}}}}]}},
              {{choices:[{{delta:{{content:'I found Ontario source material and updated your local N12 action checklist. Review the source links and confirm the rules for your situation.'}}}}]}}
            ];
            answer = internalAnswers[callNumber] || {{choices:[{{delta:{{content:'No further action is available.'}}}}]}};
          }} else if (mockScenario === 'peer-deny') {{
            answer = callNumber === 0
              ? toolCall('clinic_directory', {{postal_prefix:'M3J',legal_topic:'housing',locale:'en-CA'}}, 'root-clinic-call')
              : {{choices:[{{delta:{{content:'The clinic directory was not contacted because you declined the request.'}}}}]}};
          }} else if (mockScenario === 'peer-redirect' || mockScenario === 'peer-redirect-cors-deny') {{
            answer = callNumber === 0
              ? toolCall('clinic_directory', {{legal_topic:'housing',locale:'en-CA'}}, 'root-clinic-call')
              : {{choices:[{{delta:{{content:'The peer network definition was loaded from its redirected CDN location and executed in this browser.'}}}}]}};
          }} else if (mockScenario === 'packet') {{
            const packetAnswers = [
              toolCall('intake_packet_builder', {{pathway_title:'N12 notice review',required_docs:['Copy of the N12 notice'],next_steps:['Check the reason and dates on the notice'],locale:'en-CA'}}, 'root-packet-call'),
              toolCall('prepare_printable_packet', {{pathway_title:'N12 notice review',summary:'General information summary for an N12 notice review. No personal information is included.',locale:'en-CA'}}, 'packet-export-call'),
              {{choices:[{{delta:{{content:'I prepared the printable information packet locally.'}}}}]}},
              {{choices:[{{delta:{{content:'Your printable N12 information packet is ready. It was not sent to a clinic.'}}}}]}}
            ];
            answer = packetAnswers[callNumber] || {{choices:[{{delta:{{content:'No further action is available.'}}}}]}};
          }} else {{
            answer = callNumber === 0
              ? toolCall('clinic_directory', {{postal_prefix:'M3J',legal_topic:'housing',locale:'en-CA'}}, 'root-clinic-call')
              : callNumber === 1
                ? toolCall('mcp_search_legal_clinics', {{postal_prefix:'M3J',legal_topic:'housing',locale:'en-CA'}}, 'peer-mcp-call')
                : {{choices:[{{delta:{{content: callNumber === 2
                  ? 'The directory returned office entries. Confirm catchment, eligibility and intake directly.'
                  : 'The directory returned matching office entries for the M3J prefix. This does not confirm catchment, eligibility or current intake.'}}}}]}};
          }}
          const stream = `data: ${{JSON.stringify(answer)}}\n\ndata: [DONE]\n\n`;
          return new Response(stream, {{status:200, headers:{{'Content-Type':'text/event-stream','Cache-Control':'no-store'}}}});
        }}
        if (!isAppOrigin) return nativeFetch(input, init);
        const body = init.body || null;
        const headers = {{}};
        const sourceHeaders = requestHeaders;
        sourceHeaders.forEach((value, key) => headers[key] = value);
        if (target.origin === {json.dumps(peer_origin)}) {{
          let peerBody = null;
          if (body) {{ try {{ peerBody = JSON.parse(body); }} catch (_) {{ peerBody = '[non-json]'; }} }}
          window.__peerRequests.push({{url: target.pathname, method, authorization: headers['authorization'] || null, mcp_session_id: headers['mcp-session-id'] || null, body: peerBody}});
        }}
        if (target.pathname.startsWith('/api/')) {{
          let parsedBody = null;
          if (body) {{ try {{ parsedBody = JSON.parse(body); }} catch (_) {{ parsedBody = '[non-json]'; }} }}
          window.__apiRequests.push({{url: target.pathname, method, body: parsedBody}});
        }}
        const result = await window.lgoApiBridge(target.href, method, body, headers);
        if (target.pathname.startsWith('/api/')) window.__apiResponses.push({{url: target.pathname, status: result.status, body: result.body}});
        const responseHeaders = new Headers(result.headers);
        if (target.origin === {json.dumps(peer_origin)} && target.pathname === '/agents/mcp' && body) {{
          try {{ if (JSON.parse(body).method === 'initialize') responseHeaders.set('Mcp-Session-Id', 'browser-mcp-session'); }} catch (_) {{}}
        }}
        return new Response(result.body, {{status: result.status, headers: responseHeaders}});
      }};
    }}""")
    page.add_script_tag(content=(ROOT / "law_guide/static/js/agent-runtime.js").read_text(encoding="utf-8"))
    page.add_script_tag(content=(ROOT / "law_guide/static/js/app.js").read_text(encoding="utf-8"))


@pytest.mark.browser
def test_real_bilingual_journeys_accessibility_and_clinic_consent(live_services):
    configured_browser = os.getenv("CHROMIUM_PATH")
    if not configured_browser and Path("/usr/bin/chromium").is_file():
        configured_browser = "/usr/bin/chromium"

    main_origin = live_services["main"].rstrip("/")
    peer_origin = live_services["peer"].rstrip("/")
    os.environ["CLINIC_FINDER_URL"] = peer_origin
    main_client = TestClient(main_app, base_url=main_origin)
    peer_client = TestClient(clinic_app, base_url=peer_origin)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=configured_browser)
        context = browser.new_context(accept_downloads=True, viewport={"width": 1440, "height": 1000})
        page = context.new_page()
        page.set_default_timeout(5000)
        errors: list[str] = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        _install_actual_app(page, "en-CA", main_client, peer_client, main_origin, peer_origin)
        page.wait_for_function("() => document.querySelector('#inspector-network').textContent.includes('browser-executed Ontario')", timeout=5000)
        page.locator("#agent-inspector > summary").click()
        assert "Not configured" in page.locator("#inspector-router").inner_text()

        # The search is the only starting point; the page has no logo mark, eyebrows or numbered panels.
        assert page.locator("html").get_attribute("lang") == "en-CA"
        assert page.get_by_role("heading", name="What happened?").is_visible()
        assert page.locator("#search-input").is_visible()
        assert page.locator("#guided").is_hidden()
        assert page.locator(".identity-mark").count() == 0
        assert page.get_by_text("Hide this website", exact=True).count() == 0
        assert page.locator(".eyebrow, .step-index, .step-count").count() == 0
        assert page.locator("#example-search").count() == 0
        assert page.locator("footer").count() == 0
        assert page.locator(".logo, .identity-mark, svg[aria-label*=logo]").count() == 0

        # 1. English search -> matching pathway -> plain-language guidance and sources.
        page.locator("#search-input").fill("My landlord says a family member wants to move in.")
        page.locator("#search-form button[type=submit]").click()
        try:
            page.locator("#pathway-content").wait_for(state="visible", timeout=5000)
        except Exception as error:
            raise AssertionError({
                "status": page.locator("#triage-status").inner_text(),
                "requests": page.evaluate("window.__apiRequests"),
                "responses": page.evaluate("window.__apiResponses"),
                "page_errors": errors,
            }) from error
        assert page.locator("#guided-step").is_visible()
        assert page.locator("#guided-step-title").inner_text() == "Check your notice"
        assert page.locator("#guided-step-summary").is_visible()
        assert page.locator("#step-back").is_hidden()
        assert page.get_by_role("button", name="Next").is_visible()
        assert page.locator("#other-options").is_hidden()
        page.set_viewport_size({"width": 1440, "height": 1000})
        page.screenshot(path=str(ROOT / "screenshots" / "law-guide-ontario-fastapi-guided-step.png"), full_page=True)
        # The guidance moves one action at a time; the user does not need to interpret numbered steps.
        page.locator("#step-next").focus()
        page.keyboard.press("Enter")
        assert page.locator("#guided-step-title").inner_text() == "Check for a signed statement"
        assert page.locator("#guided-step-title").evaluate("el => document.activeElement === el")
        assert page.locator("#step-back").is_visible()
        page.locator("#step-back").focus()
        page.keyboard.press("Enter")
        assert page.locator("#guided-step-title").inner_text() == "Check your notice"
        page.locator("#step-next").click()
        page.locator("#step-next").click()
        assert page.locator("#guided-step-title").inner_text() == "Keep messages and records"
        assert page.get_by_role("button", name="More options").is_visible()
        assert page.locator("#other-options").is_hidden()
        page.locator("#step-next").click()
        assert page.locator("#guided-step").is_hidden()
        assert page.locator("#other-options").is_visible()
        assert page.locator("#other-options-title").evaluate("el => document.activeElement === el")
        for width in [320, 360, 390, 640, 768, 1024, 1440]:
            page.set_viewport_size({"width": width, "height": 950})
            document_width = page.locator("body").evaluate("element => element.scrollWidth")
            viewport_width = page.locator("html").evaluate("element => element.clientWidth")
            assert document_width <= viewport_width, f"Horizontal overflow in guided results at {width}px"
        page.set_viewport_size({"width": 1440, "height": 1000})
        assert page.locator(".site-name, .brand, .logo, .identity-mark").count() == 0
        assert page.locator(".eyebrow, .step-index, .step-count").count() == 0
        assert page.get_by_text("Hide this website", exact=True).count() == 0
        assert page.locator("footer").count() == 0
        assert page.locator("#pathway-description").count() == 0
        assert page.locator("#next-steps-block").count() == 0
        assert page.locator("#triage-status").evaluate("el => el.classList.contains('visually-hidden')")
        assert page.locator("#sources-section").is_visible()
        assert page.locator("#sources-section").evaluate("el => !el.open")
        assert page.get_by_role("link", name="Can I be evicted if my landlord wants to move in?").count() == 0
        page.screenshot(path=str(ROOT / "screenshots" / "law-guide-ontario-fastapi-options.png"), full_page=True)
        page.locator("#sources-section > summary").click()
        source_titles = page.locator("#source-list a").all_text_contents()
        assert source_titles and all(not title.strip().startswith(("1.", "2.", "3.")) for title in source_titles)
        page.locator("#sources-section > summary").click()
        page.locator("#review-steps").click()
        assert page.locator("#guided-step-title").inner_text() == "Check your notice"
        assert page.locator("#guided-step-title").evaluate("el => document.activeElement === el")
        page.locator("#step-next").click()
        page.locator("#step-next").click()
        page.locator("#step-next").click()

        # 2. Document checklist is available on demand and remains local to this browser.
        page.locator("#checklist-section > summary").click()
        page.locator("#pathway-documents input[type=checkbox]").first.check()
        page.locator("#save-checklist").click()
        assert "saved in this browser" in page.locator("#checklist-status").inner_text().lower()
        saved = page.evaluate("localStorage.getItem('lgo-checklist-v1')")
        assert saved and "complete copy of the n12 notice" in saved.lower()

        # 3. Date check appears only as a disclosure and returns the limited preliminary calculation.
        page.locator("#date-tool > summary").click()
        page.locator("#received-date").fill("2026-10-01")
        page.locator("#termination-date").fill("2026-12-01")
        page.locator("#n12-reason").select_option("landlord_personal_use")
        page.locator("#date-form button[type=submit]").click()
        page.wait_for_function("() => document.querySelector('#deadline-result').innerText.includes('61 calendar days')", timeout=5000)
        assert "61 calendar days" in page.locator("#deadline-result").inner_text()
        assert "not a tenant deadline" in page.locator("#deadline-result").inner_text().lower()
        assert page.locator("#deadline-result a").is_visible()

        # 4. Printable summary is generated locally; personal intake and search text are excluded by default.
        page.locator("#open-packet").click()
        assert page.locator("#packet-dialog").is_visible()
        page.locator("#packet-dialog [data-close-dialog=packet-dialog]").first.click()
        page.locator("#action-workspace > summary").click()
        page.locator("#intake-full-name").fill("Private Test Person")
        page.locator("#case-vault > summary").click()
        page.locator("#case-vault-passphrase").fill("a-long-example-passphrase")
        page.locator("#unlock-case-vault").click()
        assert "secure https" in page.locator("#case-vault-status").inner_text().lower()
        page.locator("#open-packet").click()
        page.locator("#create-packet").click()
        try:
            page.wait_for_function("() => document.querySelector('#packet-status').innerText.includes('ready')", timeout=5000)
        except Exception as error:
            raise AssertionError({"packet_status": page.locator("#packet-status").inner_text(), "requests": page.evaluate("window.__apiRequests"), "responses": page.evaluate("window.__apiResponses"), "page_errors": errors}) from error
        assert page.get_by_text("Your summary is ready.", exact=True).is_visible()
        packet_responses = [item for item in page.evaluate("window.__apiResponses") if item["url"] == "/api/packet.pdf"]
        assert packet_responses and packet_responses[-1]["status"] == 200

        # 5. Clinic search is not sent until approval; the consent screen uses ordinary language.
        page.locator("#legal-help > summary").click()
        page.locator("#clinic-postal-prefix").fill("M3J")
        page.locator("#clinic-form button[type=submit]").click()
        assert page.locator("#clinic-dialog").is_visible()
        consent_text = page.locator("#clinic-request").inner_text()
        assert "Postal prefix: M3J" in consent_text
        assert "Topic: Housing" in consent_text
        assert "Language: English" in consent_text
        assert "{" not in consent_text
        proposed_requests = [item for item in page.evaluate("window.__apiRequests") if "lookup" in item["url"]]
        assert not proposed_requests
        page.locator("#approve-clinic").click()
        page.get_by_role("heading", name="Jane Finch Community Legal Services").wait_for(timeout=5000)
        assert "does not establish" in page.locator("#clinic-results").inner_text().lower() or "not a catchment" in page.locator("#clinic-results").inner_text().lower()
        peer_requests = [item for item in page.evaluate("window.__apiRequests") if "lookup" in item["url"]]
        assert peer_requests
        assert peer_requests[-1]["body"] == {"postal_prefix": "M3J", "legal_topic": "housing", "locale": "en-CA"}

        # Province-wide city/clinic search uses the same three-field consent boundary.
        page.locator("#clinic-search-mode").select_option("location")
        page.locator("#clinic-location-query").fill("Ottawa")
        page.locator("#clinic-form button[type=submit]").click()
        assert "Search: Ottawa" in page.locator("#clinic-request").inner_text()
        page.locator("#approve-clinic").click()
        page.wait_for_function("() => document.querySelectorAll('#clinic-results .clinic-result-card').length > 0", timeout=5000)
        location_request = [item for item in page.evaluate("window.__peerRequests") if item["url"] == "/api/search"][-1]
        assert location_request["body"] == {"location_query": "Ottawa", "legal_topic": "housing", "locale": "en-CA"}

        # 6. Declining a second clinic search does not send another request.
        page.locator("#clinic-form button[type=submit]").click()
        before_decline = len([item for item in page.evaluate("window.__peerRequests") if item["url"] == "/api/search"])
        page.locator("#clinic-dialog [data-close-dialog=clinic-dialog]").first.click()
        after_decline = len([item for item in page.evaluate("window.__peerRequests") if item["url"] == "/api/search"])
        assert after_decline == before_decline

        # 7. The PII guard blocks a phone number before the browser sends an API request.
        request_count = len([item for item in page.evaluate("window.__apiRequests") if item["url"].startswith("/api/")])
        page.locator("#search-input").fill("N12 notice: call me at 416-555-0134.")
        page.locator("#search-form button[type=submit]").click()
        assert "personal details" in page.locator("#triage-status").inner_text().lower()
        after_count = len([item for item in page.evaluate("window.__apiRequests") if item["url"].startswith("/api/")])
        assert after_count == request_count

        # 8. Employment unpaid-wages search now opens its source-backed pathway.
        page.locator("#search-input").fill("My employer has not paid my wages.")
        page.locator("#search-form button[type=submit]").click()
        page.locator("#pathway-content").wait_for(state="visible", timeout=5000)
        assert page.locator("#guided-step-title").inner_text() == "Gather your pay records"
        assert page.locator("#guided-step-source").is_visible()
        assert "pay stubs" in page.locator("#guided-step-summary").inner_text().lower()

        # 9. When search intent is vague, topic options guide the user without assuming a legal issue.
        page.locator("#search-input").fill("I need help with a legal problem.")
        page.locator("#search-form button[type=submit]").click()
        page.locator("#clarification-state").wait_for(state="visible", timeout=5000)
        assert page.locator("#clarification-options button").count() == 5
        page.get_by_role("button", name="Work", exact=True).click()
        page.locator("#clarification-text").filter(has_text="What happened at work?").wait_for(timeout=5000)
        assert page.locator("#clarification-state").is_visible()
        page.get_by_role("button", name="I have not been paid").click()
        page.locator("#pathway-content").wait_for(state="visible", timeout=5000)
        assert page.locator("#guided-step-title").inner_text() == "Gather your pay records"

        # 10. Keyboard operation and display preferences.
        page.locator("#access-open").focus()
        page.keyboard.press("Enter")
        assert page.locator("#access-dialog").is_visible()
        assert page.evaluate("document.activeElement.closest('#access-dialog') !== null")
        page.keyboard.press("Escape")
        assert page.locator("#access-dialog").is_hidden()
        assert page.evaluate("document.activeElement.id") == "access-open"
        page.locator("#access-open").click()
        page.locator('button[data-scale="small"]').click()
        assert page.locator("html").evaluate("el => getComputedStyle(el).fontSize") == "12px"
        page.locator('button[data-scale="large"]').click()
        assert page.locator("html").evaluate("el => getComputedStyle(el).fontSize") == "24px"
        page.locator("#theme-toggle").click()
        assert page.locator("html").get_attribute("data-theme") == "dark"
        page.locator("#high-contrast").check()
        page.locator("#spacing").check()
        page.locator("#underline").check()
        page.locator("#motion").check()
        assert page.locator("html").get_attribute("data-contrast") == "on"
        assert page.locator("html").get_attribute("data-spacing") == "on"
        assert page.locator("html").get_attribute("data-underline") == "on"
        assert page.locator("html").get_attribute("data-motion") == "on"
        page.locator("#close-access").click()
        assert page.locator("html").get_attribute("data-scale") == "large"

        # 10. Reflow at compact, tablet and desktop widths with large text enabled.
        for width in [320, 360, 390, 640, 768, 1024, 1440]:
            page.set_viewport_size({"width": width, "height": 950})
            document_width = page.locator("body").evaluate("element => element.scrollWidth")
            viewport_width = page.locator("html").evaluate("element => element.clientWidth")
            assert document_width <= viewport_width, f"Horizontal overflow at {width}px: {document_width}>{viewport_width}"

        # Screenshot the unmodified entry view and the preferences dialog.
        page.set_viewport_size({"width": 1440, "height": 1000})
        clean_page = context.new_page()
        _install_actual_app(clean_page, "en-CA", main_client, peer_client, main_origin, peer_origin)
        clean_page.screenshot(path=str(ROOT / "screenshots" / "law-guide-ontario-fastapi-desktop.png"), full_page=True)
        clean_page.locator("#access-open").click()
        clean_page.screenshot(path=str(ROOT / "screenshots" / "law-guide-ontario-fastapi-accessibility.png"), full_page=False)

        # 11. The separate clinic information page uses the same plain-language and accessible approach.
        clinic_page = context.new_page()
        clinic_css = (ROOT / "clinic_finder/static/clinic.css").read_text(encoding="utf-8")
        clinic_html = peer_client.get("/?lang=en-CA").text.replace(
            '<link rel="stylesheet" href="/static/clinic.css">', f"<style>{clinic_css}</style>"
        )
        clinic_page.set_content(clinic_html, wait_until="load")
        assert clinic_page.get_by_role("heading", name="Find free legal help").is_visible()
        assert clinic_page.locator(".eyebrow, .brand, footer, .disclaimer").count() == 0
        assert clinic_page.locator("a[href^='tel:']").count() == 4
        for width in [320, 375, 768, 1440]:
            clinic_page.set_viewport_size({"width": width, "height": 900})
            clinic_body_width = clinic_page.locator("body").evaluate("el => el.scrollWidth")
            clinic_view_width = clinic_page.locator("html").evaluate("el => el.clientWidth")
            assert clinic_body_width <= clinic_view_width, f"Clinic page horizontal overflow at {width}px"
        clinic_page.set_viewport_size({"width": 1440, "height": 1000})
        clinic_page.screenshot(path=str(ROOT / "screenshots" / "clinic-finder-fastapi-desktop.png"), full_page=True)
        clinic_page.emulate_media(color_scheme="dark")
        assert clinic_page.locator("body").evaluate("el => getComputedStyle(el).backgroundColor") == "rgb(17, 29, 38)"

        # 12. French uses its independently maintained source content and matching UI labels.
        french_context = browser.new_context(accept_downloads=True, viewport={"width": 1440, "height": 1000})
        french_page = french_context.new_page()
        french_page.set_default_timeout(5000)
        french_errors: list[str] = []
        french_page.on("pageerror", lambda error: french_errors.append(str(error)))
        _install_actual_app(french_page, "fr-CA", main_client, peer_client, main_origin, peer_origin)
        assert french_page.locator("html").get_attribute("lang") == "fr-CA"
        assert french_page.get_by_role("heading", name="Que s’est-il passé?").is_visible()
        french_page.locator("#search-input").fill("Mon propriétaire veut emménager dans mon logement.")
        french_page.locator("#search-form button[type=submit]").click()
        french_page.locator("#pathway-content").wait_for(state="visible", timeout=5000)
        assert french_page.locator("#pathway-title").inner_text() == "Votre propriétaire dit qu’une personne veut emménager"
        assert french_page.locator("#guided-step-title").inner_text() == "Vérifiez votre avis"
        assert french_page.get_by_role("link", name="En savoir plus").is_visible()
        french_page.locator("#step-next").click()
        assert french_page.locator("#guided-step-title").inner_text() == "Vérifiez si la déclaration est signée"
        french_page.locator("#step-next").click()
        assert french_page.locator("#guided-step-title").inner_text() == "Gardez les messages et les preuves"
        french_page.locator("#step-next").click()
        assert french_page.locator("#other-options").is_visible()
        assert french_page.locator("#sources-section").evaluate("el => !el.open")
        french_page.locator("#sources-section > summary").click()
        assert "Justice pas-à-pas" in french_page.locator("#sources-section").inner_text()
        french_page.locator("#sources-section > summary").click()
        french_page.screenshot(path=str(ROOT / "screenshots" / "law-guide-ontario-fastapi-french.png"), full_page=True)
        french_page.set_viewport_size({"width": 320, "height": 900})
        french_page.locator("#access-open").click()
        french_page.locator('button[data-scale="large"]').click()
        french_page.locator("#close-access").click()
        french_page.screenshot(path=str(ROOT / "screenshots" / "law-guide-ontario-fastapi-mobile-320-large.png"), full_page=True)

        assert not errors, f"English browser JavaScript errors: {errors}"
        assert not french_errors, f"French browser JavaScript errors: {french_errors}"
        clinic_page.close()
        clean_page.close()
        french_context.close()
        context.close()
        browser.close()


@pytest.mark.browser
def test_agentic_web_runtime_byok_peer_consent_and_mcp(live_services):
    configured_browser = os.getenv("CHROMIUM_PATH")
    if not configured_browser and Path("/usr/bin/chromium").is_file():
        configured_browser = "/usr/bin/chromium"

    main_origin = live_services["main"].rstrip("/")
    peer_origin = live_services["peer"].rstrip("/")
    os.environ["CLINIC_FINDER_URL"] = peer_origin
    main_client = TestClient(main_app, base_url=main_origin)
    peer_client = TestClient(clinic_app, base_url=peer_origin)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=configured_browser)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(7000)
        page_errors: list[str] = []
        page.on("pageerror", lambda error: page_errors.append(str(error)))
        _install_actual_app(page, "en-CA", main_client, peer_client, main_origin, peer_origin, mock_model=True)
        page.wait_for_function("() => document.querySelector('#inspector-network').textContent.includes('browser-executed Ontario')")

        # Configure a visitor-owned router. The provider endpoint is deliberately mocked;
        # the runtime still constructs and sends the normal OpenAI-compatible streaming request.
        page.locator("#assistant-open").click()
        page.locator("#inference-provider").select_option("custom")
        page.locator("#inference-endpoint").fill("https://model.example/v1")
        page.locator("#inference-model").fill("browser-test-model")
        page.locator("#inference-key").fill("browser-test-secret")
        page.locator("#save-inference").click()
        assert "saved" in page.locator("#inference-status").inner_text().lower()
        page.locator("#assistant-dialog [data-close-dialog=assistant-dialog]").first.click()

        # Follow a real search-first path until optional tools are available.
        page.locator("#search-input").fill("My landlord says a family member wants to move in.")
        page.locator("#search-form button[type=submit]").click()
        page.locator("#pathway-content").wait_for(state="visible")
        for _ in range(3):
            page.locator("#step-next").click()
        page.locator("#action-workspace > summary").click()
        page.locator("#intake-full-name").fill("Sensitive Person Example")
        page.locator("#assistant-section > summary").click()
        page.locator("#assistant-question").fill("Find housing legal clinic directory entries for postal prefix M3J.")
        page.locator("#assistant-form button[type=submit]").click()

        # No peer request is made until the origin-specific consent is explicitly approved.
        try:
            page.locator("#peer-consent-dialog").wait_for(state="visible")
        except Exception as error:
            raise AssertionError({"assistant_status": page.locator("#assistant-status").inner_text(), "answer": page.locator("#assistant-answer").inner_text(), "model_requests": page.evaluate("window.__modelRequests"), "peer_requests": page.evaluate("window.__peerRequests"), "page_errors": page_errors}) from error
        assert peer_origin in page.locator("#peer-consent-origin").inner_text()
        assert not page.evaluate("window.__peerRequests.length")
        page.locator("#peer-consent-approve").click()
        try:
            page.wait_for_function("() => document.querySelector('#assistant-answer').textContent.includes('matching office entries')")
        except Exception as error:
            raise AssertionError({
                "status": page.locator("#assistant-status").inner_text(),
                "answer": page.locator("#assistant-answer").inner_text(),
                "model_requests": page.evaluate("window.__modelRequests"),
                "peer_requests": page.evaluate("window.__peerRequests"),
                "log": page.locator("#inspector-log").inner_text(),
                "page_errors": page_errors,
            }) from error

        model_requests = page.evaluate("window.__modelRequests")
        peer_requests = page.evaluate("window.__peerRequests")
        assert len(model_requests) == 4
        assert all(item["authorization"] == "Bearer browser-test-secret" for item in model_requests)
        for item in model_requests:
            serialized = json.dumps(item["body"])
            assert "browser-test-secret" not in serialized
            assert "Sensitive Person Example" not in serialized
        assert any(item["url"] == "/agents/agent-manifest.json" for item in peer_requests)
        assert any(item["url"] == "/agents/clinic_finder.network.json" for item in peer_requests)
        assert any(item["url"] == "/agents/mcp" and item["body"].get("method") == "initialize" for item in peer_requests)
        assert any(item["url"] == "/agents/mcp" and item["body"].get("method") == "tools/list" for item in peer_requests)
        initialize_request = next(item for item in peer_requests if item["url"] == "/agents/mcp" and item["body"].get("method") == "initialize")
        assert initialize_request["mcp_session_id"] is None
        session_requests = [item for item in peer_requests if item["url"] == "/agents/mcp" and item["body"].get("method") in {"notifications/initialized", "tools/list", "tools/call"}]
        assert session_requests and all(item["mcp_session_id"] == "browser-mcp-session" for item in session_requests)
        mcp_call = next(item for item in peer_requests if item["url"] == "/agents/mcp" and item["body"].get("method") == "tools/call")
        assert mcp_call["body"]["params"]["name"] == "search_legal_clinics"
        assert set(mcp_call["body"]["params"]["arguments"]) == {"postal_prefix", "legal_topic", "locale"}
        assert all(item["authorization"] is None for item in peer_requests)
        assert "Sensitive Person Example" not in json.dumps(peer_requests)
        assert "browser-test-secret" not in json.dumps(peer_requests)
        page.locator("#agent-inspector > summary").click()
        log_text = page.locator("#inspector-log").inner_text()
        assert "peer_consent" in log_text
        assert "peer_network_loaded" in log_text
        assert "mcp_discovered" in log_text
        assert "browser-test-secret" not in log_text
        assert not page_errors, page_errors
        browser.close()


@pytest.mark.browser
@pytest.mark.parametrize("cdn_cors_allowed", [True, False], ids=["cors-allowed", "cors-denied"])
def test_peer_network_definition_follows_cross_origin_redirect_per_mvp(live_services, cdn_cors_allowed):
    """Exercise peer artifact redirect handling and CORS on the final CDN response in Chromium."""
    configured_browser = os.getenv("CHROMIUM_PATH")
    if not configured_browser and Path("/usr/bin/chromium").is_file():
        configured_browser = "/usr/bin/chromium"

    main_origin = live_services["main"].rstrip("/")
    # The published peer points at this origin. The CDN is intentionally a second origin.
    peer_origin = "https://peer.example"
    cdn_url = "https://cdn.example/agent-networks/clinic_finder.network.json"
    os.environ["CLINIC_FINDER_URL"] = peer_origin
    main_client = TestClient(main_app, base_url=main_origin)
    unused_peer_client = TestClient(clinic_app, base_url=live_services["peer"])

    peer_manifest = {
        "version": 1,
        "site": {"name": "Redirect test peer", "description": "Browser redirect integration fixture."},
        "networks": [{"name": "clinic_finder", "front_man": "clinic_finder_front_man", "hocon": "clinic_finder.network.json"}],
        "peer_policy": {"allow_origins": []},
    }
    peer_network = {
        "metadata": {"description": "A minimal peer agent network served from a redirected CDN URL."},
        "max_steps": 5,
        "max_execution_seconds": 20,
        "tools": [{
            "name": "clinic_finder_front_man",
            "function": {
                "description": "Responds to a clinic directory request.",
                "parameters": {"type": "object", "properties": {"legal_topic": {"type": "string", "enum": ["housing"]}, "locale": {"type": "string", "enum": ["en-CA"]}}, "required": ["legal_topic", "locale"], "additionalProperties": False},
            },
            "instructions": "Answer the directory request using the available published information.",
            "tools": [],
            "allow": {
                "to_downstream": {"sly_data": []},
                "from_downstream": {"sly_data": []},
                "to_upstream": {"sly_data": []},
                "to_tracing": {"sly_data": []},
            },
        }],
        "sly_data_schema": {"type": "object", "properties": {}, "additionalProperties": False},
    }
    fetched_urls: list[str] = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=configured_browser)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(7000)
        page_errors: list[str] = []
        page.on("pageerror", lambda error: page_errors.append(str(error)))

        def peer_route(route):
            url = route.request.url
            fetched_urls.append(url)
            if url.endswith("/agents/agent-manifest.json"):
                route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"}, body=json.dumps(peer_manifest))
            elif url.endswith("/agents/clinic_finder.network.json"):
                route.fulfill(status=500, headers={"Access-Control-Allow-Origin": "*"}, body="The browser test bridge should resolve the redirect before this request.")
            else:
                route.fulfill(status=404, headers={"Access-Control-Allow-Origin": "*"}, body="not found")

        def cdn_route(route):
            fetched_urls.append(route.request.url)
            headers = {"Cache-Control": "no-store"}
            if cdn_cors_allowed:
                headers["Access-Control-Allow-Origin"] = "*"
            route.fulfill(status=200, content_type="application/json", headers=headers, body=json.dumps(peer_network))

        page.route("https://peer.example/**", peer_route)
        page.route("https://cdn.example/**", cdn_route)
        # The peer manifest is fetched from the peer origin. The bridge emulates the final Response.url
        # and runs a native fetch to the CDN fixture; Playwright route.fulfill bypasses browser CORS enforcement.
        scenario = "peer-redirect" if cdn_cors_allowed else "peer-redirect-cors-deny"
        _install_actual_app(page, "en-CA", main_client, unused_peer_client, main_origin, live_services["peer"], mock_model=True, mock_scenario=scenario)
        page.wait_for_function("() => document.querySelector('#inspector-network').textContent.includes('browser-executed Ontario')")

        page.locator("#assistant-open").click()
        page.locator("#inference-provider").select_option("custom")
        page.locator("#inference-endpoint").fill("https://model.example/v1")
        page.locator("#inference-model").fill("browser-test-model")
        page.locator("#inference-key").fill("redirect-test-secret")
        page.locator("#save-inference").click()
        page.locator("#assistant-dialog [data-close-dialog=assistant-dialog]").first.click()
        page.locator("#search-input").fill("My landlord says a family member wants to move in.")
        page.locator("#search-form button[type=submit]").click()
        page.locator("#pathway-content").wait_for(state="visible")
        for _ in range(3):
            page.locator("#step-next").click()
        page.locator("#assistant-section > summary").click()
        page.locator("#assistant-question").fill("Use the clinic directory peer network to explain available directory information.")
        page.locator("#assistant-form button[type=submit]").click()

        page.locator("#peer-consent-dialog").wait_for(state="visible")
        assert peer_origin in page.locator("#peer-consent-origin").inner_text()
        assert fetched_urls == []
        page.locator("#peer-consent-approve").click()
        if cdn_cors_allowed:
            try:
                page.wait_for_function("() => document.querySelector('#assistant-answer').textContent.includes('redirected CDN location')")
            except Exception as error:
                raise AssertionError({"status": page.locator("#assistant-status").inner_text(), "answer": page.locator("#assistant-answer").inner_text(), "fetched_urls": fetched_urls, "model_requests": page.evaluate("window.__modelRequests"), "page_errors": page_errors, "redirected_fetches": page.evaluate("window.__redirectedFetches"), "log": page.locator("#inspector-log").inner_text() if page.locator("#inspector-log").count() else "no inspector"}) from error
        else:
            page.wait_for_function("() => document.querySelector('#assistant-status').textContent !== 'Working on your question…'")
            assert page.locator("#assistant-answer").inner_text() == ""
            assert "fetch" in page.locator("#assistant-status").inner_text().lower() or "network" in page.locator("#assistant-status").inner_text().lower()

        assert f"{peer_origin}/agents/agent-manifest.json" in fetched_urls
        assert cdn_url in fetched_urls
        assert page.evaluate("window.__redirectedFetches") == [{"from": f"{peer_origin}/agents/clinic_finder.network.json", "to": cdn_url}]
        page.locator("#agent-inspector > summary").click()
        log_text = page.locator("#inspector-log").inner_text()
        if cdn_cors_allowed:
            assert "published_resource_redirect" in log_text
            assert "cdn.example" in log_text
            assert "peer_network_loaded" in log_text
            assert "definition_origin" in log_text
        else:
            assert "peer_network_loaded" not in log_text
            assert "request_failed" in log_text
        assert not page_errors, page_errors
        browser.close()


@pytest.mark.browser
def test_three_agent_internal_delegation_and_confirmed_local_write(live_services):
    configured_browser = os.getenv("CHROMIUM_PATH")
    if not configured_browser and Path("/usr/bin/chromium").is_file():
        configured_browser = "/usr/bin/chromium"

    main_origin = live_services["main"].rstrip("/")
    peer_origin = live_services["peer"].rstrip("/")
    os.environ["CLINIC_FINDER_URL"] = peer_origin
    main_client = TestClient(main_app, base_url=main_origin)
    peer_client = TestClient(clinic_app, base_url=peer_origin)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=configured_browser)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(7000)
        page_errors: list[str] = []
        page.on("pageerror", lambda error: page_errors.append(str(error)))
        _install_actual_app(page, "en-CA", main_client, peer_client, main_origin, peer_origin, mock_model=True, mock_scenario="internal")
        page.wait_for_function("() => document.querySelector('#inspector-network').textContent.includes('browser-executed Ontario')")

        page.locator("#assistant-open").click()
        page.locator("#inference-provider").select_option("custom")
        page.locator("#inference-endpoint").fill("https://model.example/v1")
        page.locator("#inference-model").fill("browser-test-model")
        page.locator("#inference-key").fill("browser-test-secret")
        page.locator("#save-inference").click()
        page.locator("#assistant-dialog [data-close-dialog=assistant-dialog]").first.click()

        page.locator("#search-input").fill("My landlord says a family member wants to move in.")
        page.locator("#search-form button[type=submit]").click()
        page.locator("#pathway-content").wait_for(state="visible")
        for _ in range(3):
            page.locator("#step-next").click()
        page.locator("#action-workspace > summary").click()
        page.locator("#intake-full-name").fill("Sensitive Person Example")
        page.locator("#assistant-section > summary").click()
        page.locator("#assistant-question").fill("What should I check on this N12 notice and what documents should I gather?")
        page.locator("#assistant-form button[type=submit]").click()

        # This tests the action's write effect: nothing updates until the user approves it.
        page.locator("#action-confirm-dialog").wait_for(state="visible")
        confirmation_text = page.locator("#action-confirm-description").inner_text()
        assert "Update the action plan" in confirmation_text
        assert "write" in confirmation_text
        assert "Sensitive Person Example" not in page.locator("#action-confirm-arguments").inner_text()
        assert not page.locator("#action-plan-list").inner_text().strip() or "Copy of the N12 notice" not in page.locator("#action-plan-list").inner_text()
        page.locator("#action-confirm-approve").click()
        page.wait_for_function("() => document.querySelector('#assistant-answer').textContent.includes('updated your local N12 action checklist')")

        requests = page.evaluate("window.__modelRequests")
        api_requests = page.evaluate("window.__apiRequests")
        assert len(requests) == 7
        assert all(item["authorization"] == "Bearer browser-test-secret" for item in requests)
        for item in requests:
            body = json.dumps(item["body"])
            assert "Sensitive Person Example" not in body
            assert "browser-test-secret" not in body
        search_requests = [item for item in api_requests if item["url"] == "/api/search"]
        assert any("N12 notice" in item["body"]["query"] for item in search_requests)
        action_plan = page.locator("#action-plan-list").inner_text()
        assert "N12 notice review" in action_plan
        assert "Copy of the N12 notice" in action_plan
        assert "Check the reason and dates on the notice" in action_plan
        assert "Private Person" not in action_plan
        page.locator("#agent-inspector > summary").click()
        log_text = page.locator("#inspector-log").inner_text()
        assert "site_action" in log_text
        assert "returned" in log_text
        assert "browser-test-secret" not in log_text
        assert not page_errors, page_errors
        browser.close()


@pytest.mark.browser
def test_irreversible_packet_action_requires_confirmation_and_stays_local(live_services):
    configured_browser = os.getenv("CHROMIUM_PATH")
    if not configured_browser and Path("/usr/bin/chromium").is_file():
        configured_browser = "/usr/bin/chromium"

    main_origin = live_services["main"].rstrip("/")
    peer_origin = live_services["peer"].rstrip("/")
    os.environ["CLINIC_FINDER_URL"] = peer_origin
    main_client = TestClient(main_app, base_url=main_origin)
    peer_client = TestClient(clinic_app, base_url=peer_origin)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=configured_browser)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(7000)
        page_errors: list[str] = []
        page.on("pageerror", lambda error: page_errors.append(str(error)))
        _install_actual_app(page, "en-CA", main_client, peer_client, main_origin, peer_origin, mock_model=True, mock_scenario="packet")
        page.wait_for_function("() => document.querySelector('#inspector-network').textContent.includes('browser-executed Ontario')")

        page.locator("#assistant-open").click()
        page.locator("#inference-provider").select_option("custom")
        page.locator("#inference-endpoint").fill("https://model.example/v1")
        page.locator("#inference-model").fill("browser-test-model")
        page.locator("#inference-key").fill("browser-test-secret")
        page.locator("#save-inference").click()
        page.locator("#assistant-dialog [data-close-dialog=assistant-dialog]").first.click()

        page.locator("#search-input").fill("My landlord says a family member wants to move in.")
        page.locator("#search-form button[type=submit]").click()
        page.locator("#pathway-content").wait_for(state="visible")
        for _ in range(3):
            page.locator("#step-next").click()
        page.locator("#action-workspace > summary").click()
        page.locator("#intake-full-name").fill("Private Packet Person")
        page.locator("#assistant-section > summary").click()
        page.locator("#assistant-question").fill("Prepare a printable summary of the N12 information.")
        page.locator("#assistant-form button[type=submit]").click()

        page.locator("#action-confirm-dialog").wait_for(state="visible")
        assert "irreversible" in page.locator("#action-confirm-description").inner_text()
        assert "Private Packet Person" not in page.locator("#action-confirm-arguments").inner_text()
        assert "No personal information" in page.locator("#action-confirm-arguments").inner_text()
        with page.expect_popup() as popup_info:
            page.locator("#action-confirm-approve").click()
        print_page = popup_info.value
        print_page.wait_for_load_state("domcontentloaded")
        assert "N12 notice review" in print_page.locator("h1").inner_text()
        assert "Private Packet Person" not in print_page.locator("body").inner_text()
        assert "general information, not legal advice" in print_page.locator("body").inner_text().lower()
        page.wait_for_function("() => document.querySelector('#assistant-answer').textContent.includes('not sent to a clinic')")
        page.locator("#agent-inspector > summary").click()
        log_text = page.locator("#inspector-log").inner_text()
        assert "site_action" in log_text and "prepare_printable_packet" in log_text and "returned" in log_text
        assert not page.evaluate("window.__peerRequests.length")
        assert not [item for item in page.evaluate("window.__apiRequests") if item["url"] == "/api/packet"]
        assert not page_errors, page_errors
        print_page.close()
        browser.close()


@pytest.mark.browser
def test_peer_contact_decline_stops_before_any_external_request(live_services):
    configured_browser = os.getenv("CHROMIUM_PATH")
    if not configured_browser and Path("/usr/bin/chromium").is_file():
        configured_browser = "/usr/bin/chromium"

    main_origin = live_services["main"].rstrip("/")
    peer_origin = live_services["peer"].rstrip("/")
    os.environ["CLINIC_FINDER_URL"] = peer_origin
    main_client = TestClient(main_app, base_url=main_origin)
    peer_client = TestClient(clinic_app, base_url=peer_origin)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=configured_browser)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(7000)
        page_errors: list[str] = []
        page.on("pageerror", lambda error: page_errors.append(str(error)))
        _install_actual_app(page, "en-CA", main_client, peer_client, main_origin, peer_origin, mock_model=True, mock_scenario="peer-deny")
        page.wait_for_function("() => document.querySelector('#inspector-network').textContent.includes('browser-executed Ontario')")

        page.locator("#assistant-open").click()
        page.locator("#inference-provider").select_option("custom")
        page.locator("#inference-endpoint").fill("https://model.example/v1")
        page.locator("#inference-model").fill("browser-test-model")
        page.locator("#inference-key").fill("browser-test-secret")
        page.locator("#save-inference").click()
        page.locator("#assistant-dialog [data-close-dialog=assistant-dialog]").first.click()
        page.locator("#search-input").fill("My landlord says a family member wants to move in.")
        page.locator("#search-form button[type=submit]").click()
        page.locator("#pathway-content").wait_for(state="visible")
        for _ in range(3):
            page.locator("#step-next").click()
        page.locator("#action-workspace > summary").click()
        page.locator("#assistant-section > summary").click()
        page.locator("#assistant-question").fill("Find a legal clinic for a housing issue near M3J.")
        page.locator("#assistant-form button[type=submit]").click()

        page.locator("#peer-consent-dialog").wait_for(state="visible")
        assert peer_origin in page.locator("#peer-consent-origin").inner_text()
        assert "clinic" in page.locator("#peer-consent-purpose").inner_text().lower()
        page.locator("#peer-consent-deny").click()
        page.wait_for_function("() => document.querySelector('#assistant-status').textContent.includes('not approved')")
        assert page.evaluate("window.__peerRequests.length") == 0
        assert len(page.evaluate("window.__modelRequests")) == 1
        page.locator("#agent-inspector > summary").click()
        log_text = page.locator("#inspector-log").inner_text()
        assert "peer_consent" in log_text and "approved: false" in log_text
        assert "peer_network_loaded" not in log_text
        assert not page_errors, page_errors
        browser.close()


@pytest.mark.browser
def test_model_stream_response_size_is_bounded(live_services):
    configured_browser = os.getenv("CHROMIUM_PATH")
    if not configured_browser and Path("/usr/bin/chromium").is_file():
        configured_browser = "/usr/bin/chromium"

    main_origin = live_services["main"].rstrip("/")
    peer_origin = live_services["peer"].rstrip("/")
    os.environ["CLINIC_FINDER_URL"] = peer_origin
    main_client = TestClient(main_app, base_url=main_origin)
    peer_client = TestClient(clinic_app, base_url=peer_origin)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=configured_browser)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(7000)
        page_errors: list[str] = []
        page.on("pageerror", lambda error: page_errors.append(str(error)))
        _install_actual_app(page, "en-CA", main_client, peer_client, main_origin, peer_origin, mock_model=True, mock_scenario="oversized")
        page.wait_for_function("() => document.querySelector('#inspector-network').textContent.includes('browser-executed Ontario')")

        page.locator("#assistant-open").click()
        page.locator("#inference-provider").select_option("custom")
        page.locator("#inference-endpoint").fill("https://model.example/v1")
        page.locator("#inference-model").fill("browser-test-model")
        page.locator("#inference-key").fill("browser-test-secret")
        page.locator("#save-inference").click()
        page.locator("#assistant-dialog [data-close-dialog=assistant-dialog]").first.click()
        page.locator("#search-input").fill("My landlord says a family member wants to move in.")
        page.locator("#search-form button[type=submit]").click()
        page.locator("#pathway-content").wait_for(state="visible")
        for _ in range(3):
            page.locator("#step-next").click()
        page.locator("#action-workspace > summary").click()
        page.locator("#assistant-section > summary").click()
        page.locator("#assistant-question").fill("Explain the general Ontario legal information workflow.")
        page.locator("#assistant-form button[type=submit]").click()

        page.wait_for_function("() => document.querySelector('#assistant-status').textContent.includes('response-size limit')")
        assert len(page.locator("#assistant-answer").inner_text()) <= 12000
        assert not page.evaluate("window.__peerRequests.length")
        assert not page_errors, page_errors
        browser.close()


