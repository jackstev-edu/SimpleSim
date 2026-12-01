"""The assistant chat bar in the shared GUI, driven in a browser against the real server and a fake model.

Set SIMPLESIM_CHROME to a Chrome executable (Playwright's own Chromium works) to run these; they skip
otherwise, like the other browser checks. No API key, no openai package, no ANSYS and no network.
"""

import os
from threading import Thread

import pytest

from launch_gui import build_server
from src.pydiscovery.assistant_server import AssistantAPI
from src.pydiscovery.demo_part import write_demo_part
from src.pydiscovery.server import PyDiscoveryAPI
from tests.test_assistant_api import FakeAgent, FakeOpenAI, FakeWorkbench, call, reply, say


@pytest.fixture(scope="module")
def browser():
    executable = os.environ.get("SIMPLESIM_CHROME")
    if not executable:
        pytest.skip("set SIMPLESIM_CHROME to run the optional browser checks")
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as tools:
        with tools.chromium.launch(executable_path=executable) as chrome:
            yield chrome


@pytest.fixture
def open_gui(browser, tmp_path, monkeypatch):
    """The real GUI and both APIs; the assistant talks to a scripted fake model."""
    from playwright.sync_api import expect

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    servers, pages = [], []

    def open_page(*script, assistant=True, shared_setup=False, **api_kwargs):
        client = FakeOpenAI(*script)
        api = AssistantAPI(tmp_path, make_client=lambda: client, **api_kwargs) if assistant else None
        server = build_server(PyDiscoveryAPI(tmp_path, predictor="power_law"), assistant=api, shared_setup=shared_setup)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        servers.append((server, thread))
        page = browser.new_page(viewport={"width": 1600, "height": 900})
        pages.append(page)
        errors = []  # script errors; a 404 for an API the server does not serve is expected and logged by the browser as a resource error
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        if shared_setup:
            expect(page.locator("#pydFile")).to_be_attached()
        else:
            expect(page.locator("#pydTab")).to_be_visible()
        return page, expect, client, errors

    yield open_page
    for page in pages:
        page.close()
    for server, thread in servers:
        server.shutdown()
        server.server_close()
        thread.join()


def test_chat_bar_lives_under_the_agent_tab_and_keeps_the_four_tabs(open_gui):
    page, expect, _, errors = open_gui()
    expect(page.locator("#winAgent").get_by_role("tab")).to_have_text(["PyDiscovery", "Recommendations", "Graphs", "Agent"])
    expect(page.locator("#achat")).to_be_hidden()  # the page opens on PyDiscovery
    page.get_by_role("tab", name="Agent", exact=True).click()
    expect(page.locator("#achat")).to_be_visible()
    expect(page.locator("#astStatus")).to_contain_text("engine fitted")
    expect(page.locator("#astStatus")).to_contain_text("No part uploaded yet")
    expect(page.locator("#astStop")).to_be_disabled()
    assert errors == []


def test_upload_then_optimize_lands_in_the_variations_table(open_gui, tmp_path):
    page, expect, client, errors = open_gui(
        reply(say("I see an L-bracket. What safety factor do you want?")),
        reply(call("record_study_inputs", {"safety_factor": 1.5, "objective": "mass_kg", "direction": "minimize"}, "a")),
        reply(call("confirm_setup", {}, "b"), call("optimize_design", {}, "c")),
        reply(say("The recommended design is lighter than the baseline.")),  # the explanation step's own model call
        reply(say("The lighter design is in the table.")))
    page.get_by_role("tab", name="Agent", exact=True).click()
    page.locator("#astFile").set_input_files(str(write_demo_part(tmp_path / "l_bracket.dsco")))
    expect(page.locator("#log")).to_contain_text("Fast search")
    expect(page.locator("#log")).to_contain_text("What safety factor do you want?")
    expect(page.locator("#astStatus")).to_contain_text("Part l_bracket.dsco on the fast search")
    page.fill("#astText", "1.5, minimize mass, the setup is right")
    page.click("#astSend")
    expect(page.locator("#log")).to_contain_text("Assistant tool: optimize_design")
    expect(page.locator("#log")).to_contain_text("The lighter design is in the table.")
    expect(page.locator("#log")).to_contain_text("The result is in the Variations table")
    expect(page.locator("#loaded")).to_contain_text("assistant result")
    expect(page.locator("#pane-variations")).to_be_visible()
    assert page.locator("#pane-variations tbody tr").count() > 1
    assert page.evaluate("() => S.res.spec.bracket_family") == "l_bracket_v0"
    assert len(client.sent) == 6 and errors == []  # the sixth call writes the verdict that rides with the run
    page.get_by_role("tab", name="Agent", exact=True).click()
    page.click("#astReset")
    expect(page.locator("#astStatus")).to_contain_text("No part uploaded yet")
    expect(page.locator("#log")).not_to_contain_text("Assistant tool")


def test_without_the_assistant_api_the_bar_stays_hidden(open_gui):
    page, expect, _, errors = open_gui(assistant=False)
    page.get_by_role("tab", name="Agent", exact=True).click()
    expect(page.locator("#log")).to_be_visible()
    expect(page.locator("#achat")).to_be_hidden()
    assert errors == []


def test_unified_agent_uploads_once_confirms_then_chats(open_gui, tmp_path):
    page, expect, client, errors = open_gui(
        reply(call("describe_setup", {}, "setup")),
        reply(say("Which dimensions should the search vary?")),
        reply(call("record_study_inputs", {
            "safety_factor": 1.5, "objective": "mass_kg", "direction": "minimize", "vary": ["thickness_mm", "flange_length_mm"],
        }, "goal")),
        reply(call("optimize_design", {}, "optimize")),
        reply(say("The recommended design is lighter than the baseline.")),
        reply(say("Here are the results.")),
        reply(say("Use the reported margins for comparison.")),
        shared_setup=True,
    )
    expect(page.locator("#winAgent").get_by_role("tab")).to_have_text(["Agent", "Recommendations", "Graphs"])
    expect(page.locator("#studySetup")).to_be_visible()
    expect(page.locator("#astUploadLabel")).to_be_hidden()
    expect(page.locator("#astSend")).to_be_disabled()
    expect(page.locator("#log")).to_have_text("Confirm the part setup above to start chatting.")
    expect(page.locator("#log .msg")).to_have_count(0)
    starter = page.locator("#log").get_by_role("button", name="Reduce weight")
    expect(starter).to_have_count(0)
    expect(page.locator("#astQuick")).to_be_hidden()
    recs = page.get_by_role("tab", name="Recommendations", exact=True)
    graphs = page.get_by_role("tab", name="Graphs", exact=True)
    agent = page.get_by_role("tab", name="Agent", exact=True)
    for tab, pane in [(recs, "#recs"), (graphs, "#graphs")]:
        tab.click()
        expect(page.locator(pane)).to_have_text("Run an optimization to see results here.")
    agent.click()
    uploads = []
    page.on("request", lambda request: uploads.append(request.url) if "/upload?" in request.url else None)

    part = write_demo_part(tmp_path / "one-part.dsco")
    page.locator("#pydFile").set_input_files(str(part))
    expect(page.locator("#pyd .pname")).to_have_text("one-part.dsco")
    expect(page.locator("#pyd").get_by_role("checkbox")).to_have_count(0)
    expect(page.locator('#sharedSetupForm input[name="thickness_mm"]')).to_have_count(1)
    expect(page.get_by_role("spinbutton", name="Load (N)")).to_have_value("500")
    expect(page.locator("#astSend")).to_be_disabled()
    page.get_by_role("spinbutton", name="Load (N)").fill("450")
    page.get_by_role("spinbutton", name="Thickness (mm)").fill("7")
    assert page.locator("#log").bounding_box()["height"] <= 172
    page.get_by_role("button", name="Save and confirm setup").click()
    expect(page.locator("#log")).to_contain_text("What would you like to optimize?")
    expect(page.locator("#log .starter-goals button")).to_have_text(["Reduce weight", "Reduce deflection", "Increase safety factor"])
    expect(page.locator("#astSend")).to_be_enabled()
    setup = page.locator("#studySetup")
    assert setup.get_attribute("open") is None
    expect(page.locator(".study-reopen")).to_be_visible()
    expect(page.locator("#astText")).to_have_attribute("placeholder", "What do you want to optimize?")
    field = page.locator("#astText").bounding_box()
    send = page.locator("#astSend").bounding_box()
    stop = page.locator("#astStop").bounding_box()
    assert field["width"] > 200 and send["x"] > field["x"] and stop["y"] > field["y"]
    expect(starter).to_be_enabled()
    starter.click()
    expect(page.locator("#astText")).to_have_attribute("placeholder", "Your reply…")
    question = page.locator("#log .msg").filter(has_text="Which dimensions should the search vary?")
    picker = question.locator(".dimension-reply")
    expect(page.locator("#astQuick")).to_be_hidden()
    expect(picker).to_be_visible()
    picker.locator("summary").click()
    expect(picker.get_by_role("checkbox")).to_have_count(5)
    apply = picker.get_by_role("button", name="Use selected dimensions")
    expect(apply).to_be_disabled()
    picker.get_by_role("checkbox", name="Thickness", exact=True).check()
    picker.get_by_role("checkbox", name="Flange length", exact=True).check()
    apply.click()
    expect(page.locator("#log")).to_contain_text("Vary only these dimensions: Thickness, Flange length.")
    expect(page.locator("#loaded")).to_contain_text("assistant result")
    expect(page.locator("#log")).to_contain_text("Here are the results.")
    expect(page.locator("#log .msg").filter(has_text="The result is in the Variations table").get_by_role("button", name="Why this design?")).to_be_visible()
    before = setup.bounding_box()["y"]
    page.locator("#log").evaluate("(log) => { log.scrollTop = log.scrollHeight; }")
    assert setup.bounding_box()["y"] == before
    assert setup.get_attribute("open") is None
    page.locator("#studySetupTitle").click()
    expect(setup).to_have_attribute("open", "")
    expect(page.locator(".study-reopen")).to_be_hidden()
    expect(page.locator("#log")).to_contain_text("Minimize mass while meeting my requirements.")
    expect(page.locator("#astSend")).to_be_enabled()
    assert len(uploads) == 1 and "/api/pydiscovery/upload?" in uploads[0]
    assert page.evaluate("() => S.res.spec.load.force_n") == 450
    assert page.evaluate("() => S.res.baseline.design.thickness_mm") == 7
    assert page.evaluate("() => S.res.spec.parameters.filter(p => p.low_mm < p.high_mm).map(p => p.name)") == [
        "thickness_mm", "flange_length_mm",
    ]
    assert "confirmed the physical setup" in str(client.sent[0]["input"])
    recs.click()
    cards = page.locator("#recs .rec-card")
    expect(cards).to_have_count(3)
    accents = cards.evaluate_all("cards => cards.map(card => getComputedStyle(card).borderLeftColor)")
    assert len(set(accents)) == 3
    graphs.click()
    expect(page.locator("#graphs .charts")).to_be_visible()
    agent.click()
    page.locator("#pydFile").set_input_files(str(write_demo_part(tmp_path / "new-part.dsco")))
    expect(page.locator("#pyd .pname")).to_have_text("new-part.dsco")
    for tab, pane in [(recs, "#recs"), (graphs, "#graphs")]:
        tab.click()
        expect(page.locator(pane)).to_have_text("Run an optimization to see results here.")
    assert not errors


def test_unified_agent_hands_a_new_part_to_the_ansys_search(open_gui):
    """A part that is none of the known brackets: no bracket is picked for the user, and the chat opens on ANSYS."""
    made = []
    page, expect, client, errors = open_gui(shared_setup=True, make_workbench=lambda out: FakeWorkbench(out, made),
                                            make_agent=FakeAgent)
    page.locator("#pydFile").set_input_files(
        {"name": "new-part.step", "mimeType": "model/step", "buffer": b"ISO-10303-21;\nEND-ISO-10303-21;"})
    expect(page.locator("#pyd .pname")).to_have_text("new-part.step")
    picker = page.get_by_role("combobox", name="Which bracket?")
    expect(picker).to_have_value("")  # the placeholder, not the L-bracket
    expect(page.locator('[data-pyd="family"]')).to_be_disabled()
    expect(page.get_by_role("button", name="Save and confirm setup")).to_be_disabled()
    expect(page.locator("#astSend")).to_be_disabled()
    handoff = page.get_by_role("button", name="None of these: use the ANSYS search")
    handoff.click()
    expect(page.locator("#log")).to_contain_text("ANSYS search: the user says this part is none of the known brackets")
    expect(page.locator("#log")).to_contain_text("ANSYS agent here. Which face is fixed?")
    expect(page.locator("#astStatus")).to_contain_text("Part new-part.step on the ANSYS search")
    expect(page.locator("#studySetupTitle")).to_have_text("Part setup · ANSYS search")
    expect(page.locator("#scenebox")).to_contain_text("Geometry preview unavailable")
    expect(page.locator("#scenebox svg")).to_have_count(0)  # never the L-bracket drawing for another shape
    expect(page.locator("#astSend")).to_be_enabled()
    page.fill("#astText", "The back face is bolted to a wall.")
    page.click("#astSend")
    expect(page.locator("#log .msg.user")).to_have_count(2)
    expect(page.locator("#astSend")).to_be_enabled()
    assert made[0].loaded == ["new-part.step"] and not client.sent  # ANSYS got the part; the fast model was never asked
    page.click("#astReset")
    expect(page.locator("#astSend")).to_be_disabled()
    expect(handoff).to_be_visible()  # the card is back, with the way to ANSYS still offered
    expect(page.locator("#scenebox")).not_to_contain_text("Geometry preview unavailable")
    picker.select_option("l_bracket_v0")  # or the user says it is a known bracket after all
    page.locator('[data-pyd="family"]').click()
    expect(page.locator('#sharedSetupForm input[name="thickness_mm"]')).to_have_count(1)
    assert errors == []


def test_unified_agent_offers_ansys_for_a_file_it_cannot_read(open_gui, tmp_path):
    """A damaged upload used to leave the earlier part's card on screen with an error and no way forward."""
    made = []
    page, expect, client, errors = open_gui(shared_setup=True, make_workbench=lambda out: FakeWorkbench(out, made),
                                            make_agent=FakeAgent)
    page.locator("#pydFile").set_input_files(str(write_demo_part(tmp_path / "good.dsco")))
    expect(page.locator("#pyd .pname")).to_have_text("good.dsco")
    expect(page.locator("#sharedSetupForm")).to_have_count(1)
    page.locator("#pydFile").set_input_files(
        {"name": "broken.dsco", "mimeType": "application/octet-stream", "buffer": b"not a zip"})
    expect(page.locator("#pyd .pname")).to_have_text("broken.dsco")
    expect(page.locator("#pyd .perr")).to_contain_text("can't be read")
    expect(page.locator("#sharedSetupForm")).to_have_count(0)  # not the earlier part's card
    expect(page.locator("#astSend")).to_be_disabled()
    page.get_by_role("button", name="Use the ANSYS search for this part").click()
    expect(page.locator("#log")).to_contain_text("ANSYS search: the fast search cannot read this file")
    expect(page.locator("#log")).to_contain_text("ANSYS agent here. Which face is fixed?")
    expect(page.locator("#astStatus")).to_contain_text("Part broken.dsco on the ANSYS search")
    expect(page.locator("#scenebox")).to_contain_text("Geometry preview unavailable")
    expect(page.locator("#astSend")).to_be_enabled()
    assert made[0].loaded == ["broken.dsco"] and not client.sent
    page.click("#astReset")
    expect(page.get_by_role("button", name="Use the ANSYS search for this part")).to_be_visible()
    page.locator("#pydFile").set_input_files(str(write_demo_part(tmp_path / "good-again.dsco")))
    expect(page.locator('#sharedSetupForm input[name="thickness_mm"]')).to_have_count(1)  # a readable part works as before
    assert errors == []
