"""The GUI's assistant API (src/pydiscovery/assistant_server.py): handle() as a pure dispatcher over Role 3's
AssistantSession, plus one real server from launch_gui streaming newline-delimited JSON.

Everything runs with the root requirements only. A small fake OpenAI client stands in for the real one
(no key, no openai package, no network), the fitted engine stands in for ANSYS, and the session's own
ANSYS imports are lazy, so a hand-off on a laptop without ANSYS ends in the session's error event.
"""

import json
import threading
import urllib.request
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.llm import PRICES
from src.pydiscovery.assistant_server import PREFIX, AssistantAPI, ndjson
from src.pydiscovery.demo_part import write_demo_part

MODEL = next(iter(PRICES))


# ---------------------------------------------------------------- a fake OpenAI client


class _Item(SimpleNamespace):
    """An output item of the Responses API: attribute access plus model_dump, which the front agent calls."""

    def model_dump(self, **_):
        def conv(v):
            if isinstance(v, SimpleNamespace):
                return {k: conv(x) for k, x in vars(v).items()}
            if isinstance(v, list):
                return [conv(x) for x in v]
            return v
        return conv(self)


def say(text):
    return _Item(type="message", role="assistant", content=[_Item(type="output_text", text=text, annotations=[])])


def call(name, args=None, call_id="c1"):
    return _Item(type="function_call", call_id=call_id, name=name, arguments=json.dumps(args or {}))


def reply(*items, tokens=(100, 0, 50), status="completed"):
    usage = SimpleNamespace(input_tokens=tokens[0], input_tokens_details=SimpleNamespace(cached_tokens=tokens[1]), output_tokens=tokens[2])
    text = "".join(c.text for i in items if i.type == "message" for c in i.content)  # output_text, which the explanation step reads
    return SimpleNamespace(output=list(items), status=status, usage=usage, incomplete_details=None, output_text=text)


class FakeOpenAI:
    """responses.create returns the scripted replies in order, then 'done'; every request's kwargs are kept."""

    def __init__(self, *script, tokens=(100, 0, 50)):
        self.script, self.sent, self.tokens = list(script), [], tokens
        self.responses = self

    def create(self, **kwargs):
        self.sent.append(kwargs)
        return self.script.pop(0) if self.script else reply(say("done"), tokens=self.tokens)


# ---------------------------------------------------------------- helpers


@pytest.fixture
def make(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)  # the fake client never needs it

    def _make(*script, **kwargs):
        client = FakeOpenAI(*script, tokens=kwargs.pop("tokens", (100, 0, 50)))
        api = AssistantAPI(tmp_path, engine="fitted", make_client=lambda: client, **kwargs)
        return api, client
    return _make


def get(api, path=PREFIX):
    return api.handle("GET", path, {}, b"")


def post(api, rest, body=None, query=None):
    raw = body if isinstance(body, bytes) else json.dumps(body or {}).encode("utf-8")
    return api.handle("POST", f"{PREFIX}/{rest}", query or {}, raw)


def upload(api, tmp_path, name="l_bracket.dsco", **kwargs):
    raw = write_demo_part(tmp_path / "src.dsco", **kwargs).read_bytes()
    status, events = post(api, "upload", raw, query={"name": [name]})
    assert status == 200, events
    return list(events)


def types(events):
    return [e["type"] for e in events]


# ---------------------------------------------------------------- status and availability


def test_status_without_openai_or_key_says_what_is_missing(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    api = AssistantAPI(tmp_path)  # the real client would be used, so the checks apply
    status, out = get(api)
    assert status == 200 and out["ok"] is True and out["available"] is False
    assert out["api_key_set"] is False and "OPENAI_API_KEY" in out["message"]
    if not out["openai_installed"]:
        assert "openai package" in out["message"]
    assert out["engine"] == "fitted" and out["model"] == MODEL and out["budget_left_usd"] == out["budget_usd"] > 0
    assert out["path"] is None and out["part"] is None and out["busy"] is False
    assert "sk-" not in json.dumps(out)  # never the key, only whether it is set
    status, out = post(api, "upload", b"x", query={"name": ["l.dsco"]})
    assert status == 503 and "can't run" in out["message"]


def test_status_with_a_key_but_no_openai_package_still_names_the_package(tmp_path, monkeypatch):
    pytest.importorskip("sys")
    import src.pydiscovery.assistant_server as mod

    monkeypatch.setenv("OPENAI_API_KEY", "not-a-real-key")
    monkeypatch.setattr(mod, "_openai_installed", lambda: False)
    status, out = get(AssistantAPI(tmp_path))
    assert out["available"] is False and out["api_key_set"] is True and "openai package" in out["message"]
    monkeypatch.setattr(mod, "_openai_installed", lambda: True)
    assert get(AssistantAPI(tmp_path))[1]["available"] is True


def test_unknown_engine_is_refused(tmp_path):
    with pytest.raises(ValueError, match="warp_drive"):
        AssistantAPI(tmp_path, engine="warp_drive")


# ---------------------------------------------------------------- upload and send


def test_upload_streams_the_fast_path_then_done(make, tmp_path):
    api, client = make(reply(say("I see an L-bracket. Which safety factor?")))
    events = upload(api, tmp_path)
    assert types(events) == ["path", "text", "done"]
    assert events[0]["path"] == "fast" and "L-bracket" in events[0]["reason"]
    assert events[1]["text"].startswith("I see an L-bracket")
    done = events[-1]
    assert done["path"] == "fast" and done["part"] == "l_bracket.dsco" and done["table"] == []
    assert done["spent_usd"] == pytest.approx((100 * 0.10 + 50 * 0.50) / 1e6, rel=1e-6)
    assert (tmp_path / "data" / "raw" / "uploads" / "l_bracket.dsco").exists()
    assert "already open" in client.sent[0]["input"][0]["content"] and client.sent[0]["model"] == MODEL
    status, out = get(api)
    assert out["path"] == "fast" and out["part"] == "l_bracket.dsco" and out["busy"] is False
    assert out["spent_usd"] == done["spent_usd"] and out["budget_left_usd"] == pytest.approx(out["budget_usd"] - done["spent_usd"])


def test_send_runs_tools_and_streams_each_step(make, tmp_path):
    api, client = make(reply(say("ok")),
                       reply(call("record_study_inputs", {"safety_factor": 1.5}, "a"), call("confirm_setup", {}, "b")),
                       reply(say("Setup confirmed. Shall I optimize?")))
    upload(api, tmp_path)
    status, events = post(api, "send", {"text": "1.5 is fine, the setup is right"})
    events = list(events)
    assert types(events) == ["tool", "tool_result", "tool", "tool_result", "text", "done"]
    assert events[0]["name"] == "record_study_inputs" and events[0]["input"] == {"safety_factor": 1.5}
    assert events[1]["is_error"] is False and json.loads(events[1]["content"])["inputs"]["safety_factor"] == 1.5
    assert events[2]["name"] == "confirm_setup" and events[3]["is_error"] is False
    assert json.loads(events[3]["content"])["state"]["confirmed"] is True
    assert events[4]["text"].startswith("Setup confirmed")
    assert api.session.front.tools.part.confirmed is True
    outputs = [m for m in client.sent[-1]["input"] if isinstance(m, dict) and m.get("type") == "function_call_output"]
    assert [m["call_id"] for m in outputs] == ["a", "b"]  # the model saw both tool results


def test_fast_path_optimize_comes_back_in_the_done_event_once(make, tmp_path):
    """The front agent runs optimize_design through its own tools; the done event carries the three contract files."""
    from contracts.models import Prediction, Result, StudySpec

    api, client = make(reply(say("ok")),
                  reply(call("record_study_inputs", {"safety_factor": 1.5, "objective": "mass_kg", "direction": "minimize"}, "a")),
                  reply(call("confirm_setup", {}, "b"), call("optimize_design", {}, "c")),
                  reply(say("The recommended design is lighter than the baseline and sits on the deflection limit.")),  # the explanation step's call
                  reply(say("Here is the lighter design.")),
                  reply(say("Adopt it: it is lighter and meets every limit. The numbers are a fitted estimate. Next, solve it once in Ansys.")))  # the verdict's call
    upload(api, tmp_path)
    events = list(post(api, "send", {"text": "safety factor 1.5, minimize mass, the setup is right, go"})[1])  # the loop runs on after each tool
    tools = [e["name"] for e in events if e["type"] == "tool"]
    assert tools == ["record_study_inputs", "confirm_setup", "optimize_design"] and all(not e["is_error"] for e in events if e["type"] == "tool_result")
    optimize = [e for e in events if e["type"] == "tool_result" and e["name"] == "optimize_design"][0]
    assert "Explanation for the user:\nThe recommended design is lighter" in optimize["content"]  # the model's explanation, numbers checked
    assert events[-2] == {"type": "text", "text": "Here is the lighter design."}
    done = events[-1]
    assert done["type"] == "done" and "run" in done
    spec, pred, res = StudySpec.model_validate(done["run"]["study_spec"]), Prediction.model_validate(done["run"]["prediction"]), Result.model_validate(done["run"]["result"])
    assert res.recommended is not None and res.recommended.feasible and res.spec == spec and len(pred.shortlist) > 0
    assert [c.value for c in spec.constraints if c.metric == "safety_factor"] == [1.5]  # the user's safety factor, never a default
    verdict = done["run"]["verdict"]
    assert verdict["source"] == "model" and verdict["text"].startswith("Adopt it:") and verdict["warnings"] == []
    assert '"finalist_numbers": "estimated by the fitted model only' in client.sent[-1]["input"][0]["content"]
    events = list(post(api, "send", {"text": "thanks"})[1])
    assert "run" not in events[-1]  # the same result is not sent twice


def test_verdict_with_invented_numbers_falls_back_to_the_template(make, tmp_path):
    from src.assistant.numbers import unknown_numbers

    api, client = make(reply(say("ok")),
                       reply(call("record_study_inputs", {"safety_factor": 1.5, "objective": "mass_kg", "direction": "minimize"}, "a")),
                       reply(call("confirm_setup", {}, "b"), call("optimize_design", {}, "c")),
                       reply(say("Lighter than the baseline.")),  # explanation
                       reply(say("Done.")),
                       reply(say("Adopt it: 73% lighter.")), reply(say("It holds 9000 N.")))  # the verdict twice invents a number
    upload(api, tmp_path)
    done = list(post(api, "send", {"text": "safety factor 1.5, minimize mass, the setup is right, go"})[1])[-1]
    v = done["run"]["verdict"]
    assert v["source"] == "template" and "9000" in v["warnings"][0] and v["text"].startswith("Adopt it")
    assert unknown_numbers(v["text"], done["run"]["result"]) == []
    assert len(client.sent) == 7  # one retry, then the template: no third call


def test_send_before_upload_and_bad_bodies(make):
    api, _ = make()
    assert post(api, "send", {"text": "hello"}) == (200, {"ok": False, "message": "Upload a part first."})
    assert post(api, "send", {"text": "   "})[0] == 400
    assert post(api, "send", b"not json")[0] == 400
    assert post(api, "send", {"text": 5})[0] == 400


def test_upload_checks_name_type_and_size(make):
    api, _ = make()
    assert post(api, "upload", b"x")[0] == 400  # no name
    assert post(api, "upload", b"x", query={"name": ["notes.txt"]})[0] == 400
    assert post(api, "upload", b"", query={"name": ["l.dsco"]})[0] == 400
    assert post(api, "upload", b"\0" * (50 * 1024 * 1024 + 1), query={"name": ["big.dsco"]})[0] == 400
    assert api.session is None  # nothing started for a refused upload


def test_upload_names_stay_inside_the_uploads_folder(make, tmp_path):
    api, _ = make(reply(say("ok")))
    upload(api, tmp_path, name="../../evil.dsco")
    assert (tmp_path / "data" / "raw" / "uploads" / "evil.dsco").exists()
    assert not (tmp_path / "evil.dsco").exists() and not (tmp_path.parent / "evil.dsco").exists()


def test_tool_errors_are_streamed_not_raised(make, tmp_path):
    api, _ = make(reply(say("ok")), reply(call("set_dimensions", {"values": {"Thickness": 99.0}}, "a")), reply(say("too thick")))
    upload(api, tmp_path)
    events = list(post(api, "send", {"text": "make it 99 mm thick"})[1])
    assert types(events) == ["tool", "tool_result", "text", "done"]
    assert events[1]["is_error"] is True and "outside" in events[1]["content"]


# ---------------------------------------------------------------- budget, concurrency, stop and reset


def test_budget_cap_ends_the_turn_with_an_error_event(make, tmp_path):
    api, _ = make(reply(say("ok"), tokens=(1_000_000, 0, 1_000_000)), budget_usd=0.01)
    events = upload(api, tmp_path)  # the first call is allowed (nothing spent yet) and blows the cap
    assert types(events) == ["path", "text", "done"] and events[-1]["budget_left_usd"] == 0
    events = list(post(api, "send", {"text": "hello"})[1])
    assert types(events) == ["error", "done"]
    assert events[0]["budget_exceeded"] is True and "budget cap reached" in events[0]["text"] and "SIMPLESIM_SESSION_BUDGET_USD" in events[0]["text"]
    assert get(api)[1]["budget_left_usd"] == 0 and get(api)[1]["busy"] is False


class AuthenticationError(Exception):
    """Stands in for openai.AuthenticationError, which the server matches by name."""


class _Refusing(FakeOpenAI):
    """A client whose every call fails the way OpenAI fails for a bad or empty key."""

    def __init__(self, exc):
        super().__init__()
        self.exc = exc

    def create(self, **kwargs):
        raise self.exc


@pytest.mark.parametrize("exc, phrase", [
    (AuthenticationError("Error code: 401 - Incorrect API key provided: sk-ab****yz."), "rejected the API key"),
    (RuntimeError("Error code: 429 - You exceeded your current quota (insufficient_quota)"), "out of credit"),
])
def test_a_rejected_or_empty_key_is_said_in_plain_words(tmp_path, monkeypatch, exc, phrase):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    api = AssistantAPI(tmp_path, engine="fitted", make_client=lambda: _Refusing(exc))
    events = upload(api, tmp_path)
    error = next(e for e in events if e["type"] == "error")
    assert phrase in error["text"] and "Manual optimization" in error["text"]
    assert "Server error" not in error["text"] and "sk-" not in error["text"]  # no raw exception, no key fragment
    assert types(events)[-1] == "done" and get(api)[1]["busy"] is False


def test_a_second_turn_while_one_runs_is_refused(make, tmp_path):
    api, _ = make(reply(say("ok")))
    upload(api, tmp_path)
    status, stream = post(api, "send", {"text": "first"})
    assert status == 200 and get(api)[1]["busy"] is True  # the lock is held until the stream is consumed
    assert post(api, "send", {"text": "second"})[0] == 409
    assert post(api, "upload", b"x" * 10, query={"name": ["l.dsco"]})[0] == 409
    list(stream)
    assert get(api)[1]["busy"] is False and post(api, "send", {"text": "third"})[0] == 200


def test_closing_the_stream_early_releases_the_turn(make, tmp_path):
    api, _ = make(reply(say("ok")), reply(say("a")))
    upload(api, tmp_path)
    stream = post(api, "send", {"text": "x"})[1]
    next(stream)  # the browser read one event, then went away
    stream.close()
    assert get(api)[1]["busy"] is False


def test_stop_and_reset(make, tmp_path):
    api, _ = make(reply(say("ok")))
    status, out = post(api, "stop")
    assert status == 200 and out["message"] == "Nothing is running."
    upload(api, tmp_path)
    status, out = post(api, "stop")
    assert status == 200 and out["message"] == "Stop requested." and api.session is not None  # fast path: nothing to stop
    spent = get(api)[1]["spent_usd"]
    status, out = post(api, "reset")
    assert status == 200 and out["path"] is None and out["part"] is None and api.session is None
    assert out["spent_usd"] == spent > 0  # the cap keeps counting across resets
    assert post(api, "send", {"text": "hi"})[1]["message"] == "Upload a part first."
    assert api.shutdown() == spent


def test_unknown_routes_and_methods(make):
    api, _ = make()
    assert api.handle("POST", PREFIX, {}, b"")[0] == 405
    assert api.handle("GET", PREFIX + "/send", {}, b"")[0] == 405
    assert api.handle("POST", PREFIX + "/nothing", {}, b"")[0] == 404
    assert api.handle("GET", "/api/elsewhere", {}, b"")[0] == 404


# ---------------------------------------------------------------- the hand-off on a laptop without ANSYS


@pytest.mark.skipif(pytest.importorskip("importlib").util.find_spec("ansys") is not None, reason="ANSYS packages are installed here")
def test_handoff_without_ansys_is_an_error_event_not_a_crash(make, tmp_path):
    api, _ = make(reply(say("ok")), reply(call("switch_to_ansys", {"reason": "the user asked for ANSYS"})))
    upload(api, tmp_path)
    events = list(post(api, "send", {"text": "use ANSYS"})[1])
    assert types(events) == ["tool", "tool_result", "path", "text", "error", "done"]
    assert events[2]["path"] == "slow" and "Starting ANSYS" in events[3]["text"]
    assert "ANSYS is not installed" in events[4]["text"] and "ModuleNotFoundError" in events[4]["text"]
    assert "Upload the part again" in events[4]["text"] and "retry" not in events[4]["text"]  # a retry cannot help
    assert events[-1]["path"] is None  # the session reset itself; the next upload starts over
    assert list(post(api, "send", {"text": "hi"})[1])[0] == {"type": "error", "text": "Upload a part first."}


# ---------------------------------------------------------------- the real server


def test_launch_gui_streams_ndjson_next_to_the_pydiscovery_routes(tmp_path, monkeypatch):
    import launch_gui
    from src.pydiscovery.server import PyDiscoveryAPI

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    client = FakeOpenAI(reply(say("Hello from the fake model.")))
    assistant = AssistantAPI(tmp_path, make_client=lambda: client)
    server = launch_gui.build_server(PyDiscoveryAPI(tmp_path), port=0, assistant=assistant)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        status = json.loads(urllib.request.urlopen(base + "/api/assistant", timeout=10).read())
        assert status["available"] is True and status["engine"] == "fitted"
        assert json.loads(urllib.request.urlopen(base + "/api/pydiscovery", timeout=10).read())["ok"] is True  # untouched
        raw = write_demo_part(tmp_path / "src.dsco").read_bytes()
        req = urllib.request.Request(base + "/api/assistant/upload?name=l_bracket.dsco", data=raw, method="POST")
        with urllib.request.urlopen(req, timeout=30) as r:
            assert r.headers["Content-Type"].startswith("application/x-ndjson")
            lines = [json.loads(line) for line in r.read().decode("utf-8").splitlines()]
        assert types(lines) == ["path", "text", "done"] and lines[1]["text"] == "Hello from the fake model."
        req = urllib.request.Request(base + "/api/assistant/send", data=json.dumps({"text": "thanks"}).encode(), method="POST")
        lines = [json.loads(line) for line in urllib.request.urlopen(req, timeout=30).read().decode("utf-8").splitlines()]
        assert types(lines) == ["text", "done"] and lines[0]["text"] == "done"
        req = urllib.request.Request(base + "/api/assistant/reset", data=b"", method="POST")
        assert json.loads(urllib.request.urlopen(req, timeout=10).read())["part"] is None
    finally:
        server.shutdown()
        server.server_close()


def test_launch_gui_without_the_assistant_answers_404(tmp_path):
    import launch_gui

    server = launch_gui.build_server(None, port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with pytest.raises(urllib.error.HTTPError) as err:
            urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/api/assistant", timeout=10)
        assert err.value.code == 404
    finally:
        server.shutdown()
        server.server_close()


def test_launch_gui_main_takes_the_assistant_engine_flag(monkeypatch, tmp_path):
    import launch_gui

    seen = {}

    class Stop(Exception):
        pass

    monkeypatch.setattr(launch_gui, "load_api", lambda engine, predictor: None)
    monkeypatch.setattr(launch_gui, "load_assistant", lambda engine: seen.setdefault("engine", engine) and None)
    monkeypatch.setattr(launch_gui, "build_server", lambda api, assistant=None, **kwargs: (_ for _ in ()).throw(Stop()))
    with pytest.raises(Stop):
        launch_gui.main(["--no-browser", "--assistant-engine", "calculix"])
    assert seen["engine"] == "calculix"
    assert launch_gui.load_assistant("warp_drive") is None  # a bad engine prints one line and leaves the route off


def test_ndjson_is_one_line_per_event():
    assert ndjson({"type": "text", "text": "a\nb"}) == b'{"type": "text", "text": "a\\nb"}\n'


def _optimize_turn(make, tmp_path, *verdict_replies):
    api, client = make(reply(say("ok")),
                       reply(call("record_study_inputs", {"safety_factor": 1.5, "objective": "mass_kg", "direction": "minimize"}, "a")),
                       reply(call("confirm_setup", {}, "b"), call("optimize_design", {}, "c")),
                       reply(say("Lighter than the baseline.")), reply(say("Done.")), *verdict_replies)
    upload(api, tmp_path)
    return api, list(post(api, "send", {"text": "safety factor 1.5, minimize mass, the setup is right, go"})[1])[-1]


def test_done_spend_includes_the_verdict_call(make, tmp_path):
    from src.llm import cost

    api, done = _optimize_turn(make, tmp_path, reply(say("Adopt it: it is lighter."), tokens=(5000, 0, 2000)))
    assert done["run"]["verdict"]["source"] == "model"
    assert done["spent_usd"] == round(cost(api.usage), 6)  # counted after the verdict's paid call, not before


def test_a_failing_verdict_never_loses_the_run(make, tmp_path, monkeypatch):
    import src.assistant.verdict as V

    def boom(*a, **k):
        raise KeyError("binding")
    monkeypatch.setattr(V, "verdict", boom)
    monkeypatch.setattr(V, "template_verdict", boom)  # the fallback fails too
    _, done = _optimize_turn(make, tmp_path)
    assert done["type"] == "done" and done["run"]["result"]["recommended"] is not None
    assert "verdict" not in done["run"]  # the GUI shows the run without a verdict box


def test_shared_setup_requires_confirmation_and_uses_the_same_part(make, tmp_path):
    from src.pydiscovery.server import PyDiscoveryAPI

    study = PyDiscoveryAPI(tmp_path, predictor="power_law")
    api, client = make(
        reply(call("describe_setup", {}, "setup")),
        reply(call("record_study_inputs", {
            "safety_factor": 1.5, "objective": "mass_kg", "direction": "minimize",
        }, "goal")),
        reply(call("optimize_design", {}, "optimize")),
        reply(say("The recommended design is lighter than the baseline.")),
        reply(say("Here are the results.")),
    )
    api.study_api = study
    goal = {"text": "Minimize mass with a safety factor of at least 1.5."}
    assert post(api, "send", goal)[0] == 409

    status, opened = study.handle("POST", "/api/pydiscovery/demo-part", {}, b"")
    assert status == 200 and opened["ok"]
    assert post(api, "send", goal)[0] == 409
    assert not client.sent
    confirmed = study.tools.call("confirm_setup", {})
    assert confirmed["ok"] and get(api)[1]["confirmed"]

    status, events = post(api, "send", goal)
    assert status == 200
    assert post(api, "send", goal)[0] == 409
    done = list(events)[-1]
    assert done["run"]["result"]["spec"]["bracket_family"] == "l_bracket_v0"
    assert api.session.front.tools.part is study.tools.part
    assert study.tools.part.last_result is not None
    assert "confirmed the physical setup" in str(client.sent[0]["input"])
    assert post(api, "reset")[0] == 200
    assert study.tools.part.confirmed


def test_shared_chat_can_reference_a_previous_manual_run(make, tmp_path):
    from src.pydiscovery.server import PyDiscoveryAPI

    study = PyDiscoveryAPI(tmp_path, predictor="power_law")
    api, client = make(reply(say("The design is lighter than the baseline.")))
    api.study_api = study
    study.handle("POST", "/api/pydiscovery/demo-part", {}, b"")
    assert study.tools.call("confirm_setup", {})["ok"]
    assert study.tools.call("optimize_design", {})["ok"]
    result = study.tools.part.last_result

    status, events = post(api, "send", {"text": "Why this design?"})
    assert status == 200
    assert "run" not in list(events)[-1]
    prompt = str(client.sent[0]["input"])
    assert "Previous manual run" in prompt
    assert result.recommended.design_id in prompt
    assert api.session.front.tools.part.last_result is result


# ---------------------------------------------------------------- shared setup: a part that is no known bracket


class FakeWorkbench:
    """Stands in for Role 3's Workbench: records what the session asks of it."""

    def __init__(self, out_dir, made):
        self.loaded, self.closed = [], 0
        made.append(self)

    def load_part(self, path):
        self.loaded.append(Path(path).name)

    def request_stop(self):
        pass

    def table(self):
        return [["d1"]]

    def close(self):
        self.closed += 1


class FakeAgent:
    def __init__(self, wb, client=None):
        self.wb, self.texts = wb, []

    def run(self, text):
        self.texts.append(text)
        yield {"type": "text", "text": "ANSYS agent here. Which face is fixed?"}


@pytest.fixture
def shared(make, tmp_path):
    """A shared-setup pair (study API, assistant API) with a fake workbench and ANSYS agent."""
    from src.pydiscovery.server import PyDiscoveryAPI

    made = []
    study = PyDiscoveryAPI(tmp_path, predictor="power_law")
    api, client = make(make_workbench=lambda out: FakeWorkbench(out, made), make_agent=FakeAgent)
    api.study_api = study
    return study, api, client, made


def _open(study, path):
    out = study.tools.call("open_part", {"path": str(path)})
    assert out["ok"], out
    return out["state"]


def _odd_part(tmp_path):
    from dataclasses import replace

    from src.pydiscovery.families import L_BRACKET_V0

    odd = replace(L_BRACKET_V0, labels={k: f"Wobble{i}" for i, k in enumerate(L_BRACKET_V0.labels)})
    return write_demo_part(tmp_path / "odd.dsco", family=odd)


def test_shared_setup_hands_an_unknown_part_to_ansys_without_a_confirmed_card(shared, tmp_path):
    study, api, client, made = shared
    assert post(api, "handoff")[0] == 409  # no part open yet
    state = _open(study, write_demo_part(tmp_path / "plain.scdocx", physics=False))  # plain geometry: no parameters
    assert state["family"] is None and not state["confirmed"]
    assert post(api, "send", {"text": "hi"})[0] == 409  # the chat is still locked: nothing is confirmed

    status, events = post(api, "handoff")
    events = list(events)
    assert status == 200 and types(events) == ["path", "text", "text", "done"]
    assert events[0]["path"] == "slow" and "none of the known brackets" in events[0]["reason"]
    assert events[-1]["path"] == "slow" and events[-1]["part"] == "plain.scdocx" and "run" not in events[-1]
    assert made[0].loaded == ["plain.scdocx"]
    out = get(api)[1]
    assert out["path"] == "slow" and out["part"] == "plain.scdocx" and out["confirmed"] is False

    status, events = post(api, "send", {"text": "The back face is bolted to a wall."})  # no confirmed card needed now
    assert status == 200 and types(list(events)) == ["text", "done"]
    agent = api.session.agent
    assert "Nothing is confirmed yet" in agent.texts[0] and agent.texts[1] == "The back face is bolted to a wall."
    assert not client.sent  # the fast path's model was never asked about this part


def test_shared_setup_handoff_takes_unknown_parameters_and_refuses_a_known_bracket(shared, tmp_path):
    study, api, _, made = shared
    state = _open(study, _odd_part(tmp_path))
    assert state["family"] is None and state["problems"]
    status, events = post(api, "handoff")
    events = list(events)
    assert status == 200 and events[0]["path"] == "slow" and "don't match a known bracket" in events[0]["reason"]

    _open(study, write_demo_part(tmp_path / "l.dsco"))  # the file's own parameters say it is the L-bracket
    assert get(api)[1]["path"] is None  # the ANSYS conversation was about the other part
    status, out = post(api, "handoff")
    assert status == 409 and "L-bracket" in out["message"] and len(made) == 1
    assert post(api, "send", {"text": "hi"})[0] == 409  # a known bracket still needs its card confirmed


def test_the_workbench_outlives_resets_and_closes_once_at_exit(shared, tmp_path):
    """Embedded Mechanical starts once per process: a reset that closed it broke every later ANSYS use."""
    study, api, _, made = shared
    _open(study, _odd_part(tmp_path))
    list(post(api, "handoff")[1])
    assert post(api, "reset")[0] == 200 and api.session is None
    assert made[0].closed == 0  # still running for the next part
    assert get(api)[1]["path"] is None and post(api, "send", {"text": "hi"})[0] == 409

    _open(study, write_demo_part(tmp_path / "plain.scdocx", physics=False))
    list(post(api, "handoff")[1])
    assert len(made) == 1 and made[0].loaded == ["odd.dsco", "plain.scdocx"]  # the same workbench took both parts
    api.shutdown()
    assert made[0].closed == 1


def test_the_shared_ansys_engine_borrows_the_servers_workbench(make, tmp_path):
    from src.pydiscovery.server import PyDiscoveryAPI

    made = []
    study = PyDiscoveryAPI(tmp_path, engine="ansys", predictor="power_law")
    api, _ = make(make_workbench=lambda out: FakeWorkbench(out, made))
    api.study_api = study
    backend = study.tools.app.backend
    assert backend.workbench_factory is None
    api.share_workbench()
    lent = backend.workbench_factory(tmp_path)
    lent.close()  # the engine closing its loan must not close ANSYS
    assert made[0].closed == 0 and lent.load_part.__self__ is made[0]
    study.start_session("ansys", "power_law")  # a fresh tools session gets the loan on its next use
    api.share_workbench()
    assert study.tools.app.backend.workbench_factory(tmp_path).load_part.__self__ is made[0] and len(made) == 1


def test_a_manual_run_before_the_handoff_is_not_sent_as_the_ansys_result(shared, tmp_path):
    study, api, _, _ = shared
    _open(study, write_demo_part(tmp_path / "plain.scdocx", physics=False))
    assert study.tools.call("use_family", {"family": "l_bracket_v0"})["ok"]  # the user tried a bracket first
    for name, args in [("set_support", {}), ("set_load", {"force_n": 500}), ("set_material", {"material": "structural_steel"}),
                       ("confirm_setup", {}), ("optimize_design", {})]:
        assert study.tools.call(name, args)["ok"], name
    events = list(post(api, "handoff")[1])  # then says it is none of them after all
    assert events[0]["path"] == "slow" and "run" not in events[-1]


# ---------------------------------------------------------------- a file the reader cannot open at all


def _upload_to_card(study, name, raw):
    return study.handle("POST", "/api/pydiscovery/upload", {"name": [name]}, raw)


def test_shared_setup_hands_an_unreadable_file_to_ansys(shared, tmp_path):
    study, api, client, made = shared
    _open(study, write_demo_part(tmp_path / "l.dsco"))  # an earlier part is open
    status, out = _upload_to_card(study, "broken.dsco", b"not a zip")
    assert status == 200 and out["ok"] is False and "can't be read" in out["message"]
    assert out["unreadable"] == {"part": "broken.dsco"}
    assert study.tools.part is None  # the earlier part's card must not stand in for this file
    state = get(api)[1]
    assert state["part"] == "broken.dsco" and state["path"] is None and state["confirmed"] is False
    assert post(api, "send", {"text": "hi"})[0] == 409

    status, events = post(api, "handoff")
    events = list(events)
    assert status == 200 and events[0]["path"] == "slow" and "cannot read this file" in events[0]["reason"]
    assert made[0].loaded == ["broken.dsco"]  # ANSYS gets the upload itself
    state = get(api)[1]
    assert state["path"] == "slow" and state["part"] == "broken.dsco"
    status, events = post(api, "send", {"text": "The back face is fixed."})
    assert status == 200 and types(list(events)) == ["text", "done"] and not client.sent

    good = write_demo_part(tmp_path / "ok.dsco").read_bytes()  # a readable part afterwards starts over
    assert _upload_to_card(study, "ok.dsco", good)[1]["ok"]
    state = get(api)[1]
    assert study.unread is None and state["part"] == "ok.dsco" and state["path"] is None
    assert post(api, "handoff")[0] == 409  # a known bracket goes through its card


def test_standalone_upload_of_a_damaged_file_hands_off_instead_of_crashing(make):
    made = []
    api, client = make(make_workbench=lambda out: FakeWorkbench(out, made), make_agent=FakeAgent)
    status, events = post(api, "upload", b"not a zip", query={"name": ["broken.dsco"]})
    events = list(events)
    assert status == 200 and types(events)[0] == "path" and "error" not in types(events)
    assert events[0]["path"] == "slow" and "can't be read" in events[0]["reason"]
    assert made[0].loaded == ["broken.dsco"] and not client.sent


def test_a_chat_optimize_is_saved_under_outputs(make, tmp_path):
    """The other half of the P1 check: the assistant's run folder and conversation are on disk after the turn."""
    _, done = _optimize_turn(make, tmp_path)
    assert done["run"]["result"]["recommended"] is not None
    assistant = tmp_path / "outputs" / "assistant"
    runs = [d for d in assistant.iterdir() if d.is_dir()]
    assert len(runs) == 1 and {"study_spec.json", "result.json", "explanation.txt"} <= {f.name for f in runs[0].iterdir()}
    assert list(assistant.glob("conversation-*.md"))  # saved after every turn, however the app is closed later


# ---------------------------------------------------------------- the cost row is written turn by turn


def _ledger_rows(path):
    import csv

    return list(csv.DictReader(path.open(encoding="utf-8")))


def test_the_session_cost_is_in_the_ledger_after_every_turn_not_only_at_exit(make, tmp_path):
    """User test P1: the app was never stopped with Ctrl+C before the results were collected, so no row was written."""
    from src.llm import append_spend, cost

    ledger = tmp_path / "practice" / "spend.csv"
    ledger.parent.mkdir()
    append_spend(ledger, "earlier-run", 2, {MODEL: {"input_tokens": 1_000_000, "cached_tokens": 0, "output_tokens": 0}})
    big = (200_000, 0, 20_000)  # enough tokens for a cost that shows at four decimals
    api, _ = make(reply(say("Which safety factor?"), tokens=big), reply(say("And the objective?"), tokens=big), ledger=ledger)
    assert len(_ledger_rows(ledger)) == 1  # nothing spent yet, so no row

    upload(api, tmp_path)  # one paid turn; the app is still running
    rows = _ledger_rows(ledger)
    assert [r["label"] for r in rows] == ["earlier-run", "gui"]
    first = float(rows[1]["cost_usd"])
    assert first == pytest.approx(cost(api.usage), abs=5e-5) and first > 0
    assert float(rows[1]["total_usd"]) == pytest.approx(0.1 + first, abs=5e-5)

    list(post(api, "send", {"text": "1.5"})[1])  # a second turn updates the same row
    rows = _ledger_rows(ledger)
    assert len(rows) == 2 and float(rows[1]["cost_usd"]) == pytest.approx(cost(api.usage), abs=5e-5)
    assert float(rows[1]["cost_usd"]) > first
    assert api.ledger_total == pytest.approx(0.1 + cost(api.usage), abs=1e-4)

    api.shutdown()  # a clean exit adds nothing on top
    assert _ledger_rows(ledger) == rows


def test_a_ledger_that_cannot_be_written_never_breaks_a_turn(make, tmp_path):
    ledger = tmp_path / "spend.csv"
    ledger.mkdir()  # a folder where the file should be: every write fails
    api, _ = make(reply(say("Which safety factor?"), tokens=(200_000, 0, 20_000)), ledger=ledger)
    events = upload(api, tmp_path)
    assert types(events)[-1] == "done" and "error" not in types(events)
    assert get(api)[1]["busy"] is False  # the turn lock was released


def test_the_launcher_gives_the_assistant_the_ledger(monkeypatch):
    import launch_gui
    from src.llm import LEDGER

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    api = launch_gui.load_assistant("fitted")
    assert api is not None and api._spend.path == LEDGER and api._spend.label == "gui"
