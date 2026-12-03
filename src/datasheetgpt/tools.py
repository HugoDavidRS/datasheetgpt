"""Herramientas deterministas: no usan el modelo, así que su resultado no se puede inventar."""
import json
import math

from . import DATA

REGISTERS = DATA / "registros.json"
E12 = [1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2]


def ohm(v: float | None = None, i: float | None = None, r: float | None = None) -> dict:
    """Ley de Ohm: con dos de V (volts), I (amperes) y R (ohms) calcula el tercero y la potencia."""
    if sum(x is not None for x in (v, i, r)) != 2:
        raise ValueError("da exactamente dos de: v, i, r")
    if v is None:
        v = i * r
    elif i is None:
        if r == 0:
            raise ValueError("r no puede ser 0")
        i = v / r
    else:
        if i == 0:
            raise ValueError("i no puede ser 0")
        r = v / i
    return {"v": v, "i": i, "r": r, "p": v * i}


def divider(vin: float, r1: float, r2: float) -> dict:
    """Divisor de voltaje: Vout = Vin * R2 / (R1 + R2), con R2 hacia tierra."""
    if r1 < 0 or r2 < 0 or r1 + r2 == 0:
        raise ValueError("r1 y r2 deben ser positivas")
    i = vin / (r1 + r2)
    return {"vout": vin * r2 / (r1 + r2), "i": i, "p_r1": i * i * r1, "p_r2": i * i * r2}


def next_e12(value: float) -> float:
    """El valor comercial E12 igual o mayor (más resistencia = menos corriente, del lado seguro)."""
    decade = 10 ** math.floor(math.log10(value))
    return next(round(b * decade, 9) for b in E12 + [10.0] if round(b * decade, 9) >= round(value, 9))


def led_resistor(vs: float, vf: float, i: float) -> dict:
    """Resistencia en serie para un LED: R = (Vs - Vf) / I."""
    if i <= 0 or vs <= vf:
        raise ValueError("necesitas i > 0 y vs > vf")
    r = (vs - vf) / i
    e12 = next_e12(r)
    return {"r": r, "r_e12": e12, "i_e12": (vs - vf) / e12, "p": (vs - vf) * i}


def load_registers() -> dict:
    return json.loads(REGISTERS.read_text(encoding="utf-8"))


def decode_register(component: str, address: str, value: int) -> dict:
    """Separa un valor de registro en sus campos según la tabla del datasheet, con la cita de cada campo."""
    regs = {k.lower(): v for k, v in load_registers().items()}
    comp = regs.get(component.lower())
    if comp is None:
        raise ValueError(f"sin registros para {component}; hay: {', '.join(load_registers())}")
    address = f"0x{int(address, 16):02X}"
    reg = comp.get(address)
    if reg is None:
        raise ValueError(f"{component} no tiene el registro {address} en la tabla; hay: {', '.join(comp)}")
    if not 0 <= value < 2 ** reg["bits"]:
        raise ValueError(f"el valor no cabe en {reg['bits']} bits")
    fields = []
    for f in reg["campos"]:
        width = f["msb"] - f["lsb"] + 1
        raw = (value >> f["lsb"]) & ((1 << width) - 1)
        bits = format(raw, f"0{width}b")
        fields.append({"campo": f["nombre"], "bits": f"[{f['msb']}:{f['lsb']}]" if width > 1 else f"[{f['msb']}]",
                       "valor": bits, "significado": f["valores"].get(bits, "reservado"),
                       "descripcion": f["descripcion"], "cita": f.get("cita", reg["cita"])})
    return {"componente": component.upper(), "registro": address, "nombre": reg["nombre"], "bits": reg["bits"],
            "valor": f"0x{value:0{reg['bits'] // 4}X}", "binario": format(value, f"0{reg['bits']}b"),
            "cita": reg["cita"], "campos": fields}


def compare(question: str, components: list[str], idx, reranker=None) -> list[dict]:
    """Misma pregunta para cada componente: el mejor fragmento de su datasheet, con su cita."""
    from .search import search

    known = {c["component"].lower(): c["component"] for c in idx.chunks}
    rows = []
    for name in components:
        comp = known.get(name.lower())
        if comp is None:
            rows.append({"componente": name, "hit": None})
            continue
        hits = search(f"{comp} {question}", idx, top_k=1, components={comp}, reranker=reranker)
        rows.append({"componente": comp, "hit": hits[0] if hits else None})
    return rows
