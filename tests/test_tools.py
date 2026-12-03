import pytest

from datasheetgpt import tools
from datasheetgpt.answer import CITE_RE
from test_search import _fake_index


def test_ohm_solves_the_missing_value():
    assert tools.ohm(v=5, r=250) == {"v": 5, "i": 0.02, "r": 250, "p": 0.1}
    assert tools.ohm(i=0.02, r=250)["v"] == 5
    assert tools.ohm(v=5, i=0.02)["r"] == 250
    with pytest.raises(ValueError):
        tools.ohm(v=5)
    with pytest.raises(ValueError):
        tools.ohm(v=5, r=0)


def test_divider():
    out = tools.divider(12, 10_000, 4_700)
    assert out["vout"] == pytest.approx(3.837, abs=1e-3) and out["i"] == pytest.approx(12 / 14_700)


@pytest.mark.parametrize("value, expected", [(150, 150), (151, 180), (8.3, 10), (0.47, 0.47), (1000, 1000), (9999, 10_000)])
def test_next_e12_rounds_up(value, expected):
    assert tools.next_e12(value) == pytest.approx(expected)


def test_led_resistor():
    out = tools.led_resistor(5, 2, 0.02)
    assert out["r"] == pytest.approx(150) and out["r_e12"] == 150
    with pytest.raises(ValueError):
        tools.led_resistor(2, 3, 0.02)


def test_decode_ina219_reset_value():
    out = tools.decode_register("ina219", "0", 0x399F)  # valor de reinicio según la tabla
    by_name = {f["campo"]: f for f in out["campos"]}
    assert out["registro"] == "0x00" and out["valor"] == "0x399F"
    assert by_name["BRNG"]["significado"] == "32 V FSR"
    assert by_name["PG"]["significado"] == "/8, ±320 mV"
    assert by_name["BADC"]["significado"].startswith("12 bit") and by_name["SADC"]["significado"].startswith("12 bit")
    assert by_name["MODE"]["significado"] == "shunt y bus, continuo"
    assert by_name["MODE"]["cita"] == "[ina219.pdf p. 20]"


def test_decode_bme280_ctrl_meas():
    out = tools.decode_register("BME280", "0xf4", 0b001_101_11)
    assert [f["significado"] for f in out["campos"]] == ["x1", "x16", "normal"]


def test_decode_rejects_unknown_or_too_big():
    with pytest.raises(ValueError):
        tools.decode_register("BME280", "0x00", 1)
    with pytest.raises(ValueError):
        tools.decode_register("BME280", "0xF4", 0x1FF)
    with pytest.raises(ValueError):
        tools.decode_register("LM317", "0x00", 1)


def test_register_table_is_complete_and_cited():
    for comp, regs in tools.load_registers().items():
        for addr, reg in regs.items():
            assert CITE_RE.fullmatch(reg["cita"]), (comp, addr)
            covered = set()
            for f in reg["campos"]:
                width = f["msb"] - f["lsb"] + 1
                assert len(f["valores"]) == 2 ** width, (comp, addr, f["nombre"])  # cada combinación tiene significado
                assert all(len(k) == width for k in f["valores"])
                bits = set(range(f["lsb"], f["msb"] + 1))
                assert not covered & bits, (comp, addr, f["nombre"])
                covered |= bits
            assert max(covered) < reg["bits"]


def test_compare_searches_each_component_separately():
    rows = tools.compare("slave address", ["bme280", "INA219", "LM317"], _fake_index())
    assert [r["componente"] for r in rows] == ["BME280", "INA219", "LM317"]
    assert rows[0]["hit"]["text"] == "slave address 0x76" and rows[1]["hit"]["text"] == "slave address 0x40"
    assert rows[2]["hit"] is None
