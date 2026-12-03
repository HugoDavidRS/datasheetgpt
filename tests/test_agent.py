import json
from types import SimpleNamespace

from datasheetgpt import agent
from test_search import _fake_index as _search_index


def _fake_index():
    idx = _search_index()
    for c in idx.chunks:
        c["file"] = c["component"].lower() + ".pdf"
    return idx


class Msg(SimpleNamespace):
    def model_dump(self, **_):
        return {"role": "assistant", "content": self.content,
                "tool_calls": [{"id": c.id, "type": "function",
                                "function": {"name": c.function.name, "arguments": c.function.arguments}}
                               for c in self.tool_calls or []]}


def call(i, name, args):
    return SimpleNamespace(id=f"c{i}", function=SimpleNamespace(name=name, arguments=json.dumps(args)))


class FakeClient:
    """Devuelve los mensajes del guion en orden y guarda lo que recibió en cada vuelta."""

    def __init__(self, script):
        self.script, self.seen = iter(script), []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kw):
        self.seen.append([dict(m) for m in kw["messages"]])
        assert kw["tools"] == agent.TOOLS
        return SimpleNamespace(choices=[SimpleNamespace(message=next(self.script))])


def test_agent_calls_tools_and_returns_cited_answer():
    client = FakeClient([
        Msg(content=None, tool_calls=[call(1, "buscar_datasheet", {"consulta": "slave address", "componente": "bme280"}),
                                      call(2, "calcular", {"tipo": "ohm", "valores": {"v": 5, "r": 250}})]),
        Msg(content="0x76 [bme280.pdf p. 1], 20 mA", tool_calls=None),
    ])
    steps = []
    out = agent.run("BME280 address and current?", _fake_index(), client, "fake", on_step=lambda n, a: steps.append(n))
    assert steps == ["buscar_datasheet", "calcular"] and out["answer"].startswith("0x76")
    assert [h["component"] for h in out["hits"]] == ["BME280"]  # el filtro por componente se respetó
    tool_msgs = [m for m in client.seen[1] if m["role"] == "tool"]
    assert json.loads(tool_msgs[0]["content"])[0] == {"cita": "[bme280.pdf p. 1]", "componente": "BME280",
                                                     "texto": "slave address 0x76"}
    assert json.loads(tool_msgs[1]["content"])["i"] == 0.02  # el cálculo lo hizo la herramienta, no el modelo


def test_bad_tool_arguments_go_back_to_the_model():
    client = FakeClient([
        Msg(content=None, tool_calls=[call(1, "decodificar_registro", {"componente": "BME280", "registro": "0x00", "valor": "1"})]),
        Msg(content="No lo encontré en el datasheet", tool_calls=None),
    ])
    out = agent.run("decode", _fake_index(), client, "fake")
    assert out["steps"][0]["error"]
    assert "ValueError" in [m for m in client.seen[1] if m["role"] == "tool"][0]["content"]


def test_agent_stops_after_max_steps():
    loop = Msg(content=None, tool_calls=[call(1, "calcular", {"tipo": "led", "valores": {"vs": 5, "vf": 2, "i": 0.02}})])
    out = agent.run("loop", _fake_index(), FakeClient([loop] * agent.MAX_STEPS), "fake")
    assert "límite de pasos" in out["answer"] and len(out["steps"]) == agent.MAX_STEPS


def test_register_tables_count_as_sources():
    client = FakeClient([
        Msg(content=None, tool_calls=[call(1, "decodificar_registro", {"componente": "INA219", "registro": "0x00", "valor": "0x399F"})]),
        Msg(content="32 V FSR [ina219.pdf p. 19]", tool_calls=None),
    ])
    out = agent.run("INA219 0x399F?", _fake_index(), client, "fake")
    assert [(h["file"], h["page"]) for h in out["hits"]] == [("ina219.pdf", 19), ("ina219.pdf", 20)]
