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
    pag.wait_for_selector("#modal.on #entrar:visible")
    assert pag.inner_text("#alta") == "Confirmar mi registro"
    pag.click("#alta")
    assert pag.inner_text("#mtit") == "Confirmá tu registro" and pag.input_value("#form [name=celular]") == "0981 000 111"


def test_primero_se_entra_con_el_correo_y_el_nuevo_sigue_al_formulario(abrir):  # noqa: F811
    """Stefan, 2/1/2027: quien ya se registró solo pone el correo; quien es nuevo tiene un botón grande."""
    pag, _, ctx = abrir("?q=Samsung+A17+128GB")
    ctx.route("**/entrar", lambda r: r.fulfill(status=200, body='{"estado":"nuevo"}', headers={"Access-Control-Allow-Origin": "*"}))
    pag.click("#ver")
    pag.wait_for_selector("#modal.on #entrar:visible")
    assert not pag.is_visible("#form") and pag.inner_text("#alta") == "Registrarme gratis"
    pag.fill("#entrar [name=correo]", "nueva@ejemplo.com")
    pag.click("#entrar [type=submit]")
    pag.wait_for_selector("#form:visible")
    assert pag.input_value("#form [name=correo]") == "nueva@ejemplo.com" and "todavía no está registrado" in pag.inner_text("#err")
