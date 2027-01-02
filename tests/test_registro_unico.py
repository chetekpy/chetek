"""Registro único (2/1/2027): qué guarda la planilla y qué ve quien ya había dejado sus datos. Lo demás, en olfita/pruebas/registro.test.mjs."""
from test_salidas import navegador, planilla  # noqa: F401
from test_visitas import abrir  # noqa: F401

FILA = {"nombre": "Ana Prueba", "celular": "595981000111", "acepto": "si", "correo": "ana@ejemplo.com"}


def test_solo_olfita_puede_decir_que_el_numero_esta_confirmado():
    d = planilla({**FILA, "id": "a"}, {**FILA, "id": "b", "clave": "otra"}, {**FILA, "id": "c", "clave": "clave-prueba"})
    h = d["hojas"]["Registros"]
    i, j = h[0].index("Confirmó por WhatsApp"), h[0].index("Correo") if "Correo" in h[0] else 9
    assert [(f[i], f[j]) for f in h[1:]] == [("", ""), ("", ""), ("Sí", "ana@ejemplo.com")]
    assert "clave-prueba" not in str(h)


def test_quien_dejo_sus_datos_antes_confirma_una_vez(abrir):  # noqa: F811
    pag, _, _ = abrir("?q=Samsung+A17+128GB", guardado={"chetek_registro_v1": '{"t":1,"cel":"595981000111"}'})
    pag.click("#ver")
    pag.wait_for_selector("#modal.on #form")
    assert pag.inner_text("#mtit") == "Confirmá tu registro" and pag.input_value("#form [name=celular]") == "0981 000 111"
