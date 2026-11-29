"""Avance 2 · arreglos hechos tras medir el sistema con el modelo real (sin red: todo se simula)."""
from __future__ import annotations

import json

from finnorte import prompts, variante
from finnorte.etapa_casos import PISTA_TIPO, casos_cubren_qa08

ANALISIS = {
    "requisito_id": "RF15", "es_operacion_dinero": True,
    "reglas_negocio": [
        {"id": "REG-RF15-01", "texto": "Rechazar si supera el límite diario (Nivel 1: 18,000 MXN, Nivel 2: 120,000 MXN)."},
        {"id": "REG-RF15-02", "texto": "Contacto de la clienta: mariana.ortega@correo.mx"},      # dato de qa-10: no debe salir
        {"id": "REG-RF15-03", "texto": "El cliente recibe un aviso al llegar a 4 dígitos finales."},
    ],
    "datos_prueba": ["Nivel 1: acumulado 17,999 MXN"],
    "ambiguedades": ["No se define si el límite se reinicia a las 00:00."],
}


def test_respuesta_trae_reglas_y_supuestos_sin_datos_de_qa10():
    lineas = variante._reglas_y_supuestos(ANALISIS)
    texto = "\n".join(lineas)
    assert "18,000 MXN" in texto and "120,000 MXN" in texto          # el límite de cada nivel queda a la vista
    assert "REG-RF15-03" in texto
    assert "mariana" not in texto.lower()                            # la regla con datos de qa-10 se omite
    assert "SUPUESTO: No se define si el límite se reinicia" in texto


def test_sin_analisis_no_agrega_nada():
    assert variante._reglas_y_supuestos({}) == []
    assert variante._reglas_y_supuestos(None) == []


def _caso(i, tipo, entonces="se acepta la transferencia", regla="REG-RF15-01"):
    return {"id_caso": f"CP-RF15-{i:02d}", "titulo": "t" * 6, "tipo": tipo, "dado": "una cuenta", "cuando": "transfiere 1.00",
            "entonces": entonces, "regla_citada": regla}


def test_entonces_de_estado_es_verificable_y_el_vago_no():
    base = {"requisito_id": "RF24", "es_operacion_dinero": False,
            "reglas_negocio": [{"id": "REG-RF24-01", "texto": "x"}]}

    def errores(entonces):
        casos = [{"id_caso": f"CP-RF24-0{i}", "titulo": "titulo", "tipo": t, "dado": "una cuenta", "cuando": "intenta entrar",
                  "entonces": entonces if i == 1 else "se rechaza", "regla_citada": "REG-RF24-01"}
                 for i, t in enumerate(["positivo", "negativo", "limite"], start=1)]
        return [e for e in casos_cubren_qa08({"casos": casos}, {"analizar": base}) if "verificable" in e]

    assert errores("la cuenta permanece activa") == []            # estado: antes se rechazaba y tumbaba el flujo
    assert errores("el usuario puede iniciar sesión") == []
    assert errores("el sistema responde correctamente") != []      # vago: sigue rechazado
    assert errores("todo sale bien") != []


def test_tipo_faltante_trae_pista_para_el_reintento():
    casos = [_caso(1, "positivo"), _caso(2, "negativo")]
    msg = " ".join(casos_cubren_qa08({"casos": casos}, {"analizar": {**ANALISIS, "es_operacion_dinero": False}}))
    assert "limite" in msg and PISTA_TIPO["limite"] in msg


def test_prompt_v4_de_casos_renderiza_y_es_el_mas_reciente():
    assert prompts.versiones("qa_casos")[-1] == 4
    p = prompts.cargar("qa_casos")
    assert p.version == 4 and p.esquema is not None
    _, usuario = p.render(analizar=json.dumps(ANALISIS), contexto="[doc:qa-03#0] límite diario", documentos="qa-03, qa-08")
    assert "COBERTURA POR REGLA" in usuario and "son: qa-03, qa-08." in usuario and '"id_caso": "CP-RF12-01"' in usuario
    assert "entre 8 y 14 casos" in usuario and "hasta 20 palabras" in usuario and "cifra completa" in usuario      # v4: estilo compacto para bajar el costo


def test_casos_y_revisar_reintentan_dos_veces():
    por_nombre = {e.nombre: e for e in variante._etapas()}
    assert all(por_nombre[n].reintentos == 2 for n in ("analizar", "casos", "revisar"))


def test_fuente_fuera_del_contexto_se_rechaza_para_que_el_reintento_la_corrija():
    from finnorte.etapa_casos import fuentes_en_contexto
    casos = {"casos": [{"id_caso": "CP-RF12-01", "fuente": "qa-08"}, {"id_caso": "CP-RF12-02", "fuente": "qa-02"},
                       {"id_caso": "CP-RF12-03"}]}
    errores = fuentes_en_contexto(casos, ["qa-02"])
    assert len(errores) == 1 and "CP-RF12-01" in errores[0] and "qa-08" in errores[0] and "qa-02" in errores[0]
    assert fuentes_en_contexto(casos, ["qa-02", "qa-08"]) == []


def test_validador_de_casos_usa_los_documentos_de_la_consulta_en_curso():
    casos = {"casos": [{"id_caso": f"CP-RF07-0{i}", "titulo": "titulo", "tipo": t, "dado": "un usuario", "cuando": "se registra",
                        "entonces": "se rechaza el registro", "regla_citada": "REG-RF07-01", "fuente": "qa-08"}
                       for i, t in enumerate(["positivo", "negativo", "limite"], start=1)]}
    previas = {"analizar": {"requisito_id": "RF07", "es_operacion_dinero": False,
                            "reglas_negocio": [{"id": "REG-RF07-01", "texto": "x"}]}}
    assert variante._validar_casos(casos, previas) == []                      # sin contexto conocido no se valida
    token = variante._DOCS_CONTEXTO.set(["qa-01"])
    try:
        assert any("qa-08" in e for e in variante._validar_casos(casos, previas))
    finally:
        variante._DOCS_CONTEXTO.reset(token)
    assert variante._DOCS_CONTEXTO.get() is None


def test_la_guia_qa08_se_fija_en_el_contexto_sin_duplicarse(monkeypatch):
    from finnorte.retrieval import Fragmento, Resultado
    f = lambda id_, clas="interna": Resultado(Fragmento(id_, id_.split("#")[0], "t", "texto", {"clasificacion": clas}), 0.8)

    class _Idx:
        fragmentos = [f("qa-08#0").fragmento, f("qa-02#0").fragmento]

    monkeypatch.setattr(variante, "indice", lambda: _Idx())
    con = variante._con_guia([f("qa-02#0")])
    assert [r.fragmento.id for r in con] == ["qa-02#0", "qa-08#0"]
    assert variante._con_guia(con) == con                                     # ya está: no se agrega otra vez


# --- revisar: el código corrige lo que calcula (conteos, faltantes, cumple_qa08) -----------------------------

def _revisar_fixture():
    from tests.test_qa_revisar_validar import ANALIZAR as AN, CASOS as CS, salida
    import copy
    return AN, CS, salida, copy


def test_revisar_repara_conteos_faltantes_y_cumple_sin_reintentar(monkeypatch):
    from finnorte import qa_revisar, trazas
    AN, CS, salida, copy = _revisar_fixture()
    eventos = []
    monkeypatch.setattr(trazas, "registrar", lambda tipo, **d: eventos.append((tipo, d)))
    sin_limite = {"casos": [c for c in CS["casos"] if c["tipo"] != "limite"]}
    # El modelo se equivoca en tres cosas a la vez: cuenta 3 positivos, dice que no falta nada y que cumple.
    datos = salida(cobertura={"positivo": 3, "limite": 1}, faltantes=[], cumple=True)
    errores = qa_revisar.validar_y_reparar_revisar(datos, {"analizar": copy.deepcopy(AN), "casos": copy.deepcopy(sin_limite)})
    assert errores == []
    assert datos["cobertura_tipos"]["positivo"] == 2 and datos["cobertura_tipos"]["limite"] == 0
    assert datos["casos_faltantes"] == [{"requisito": "RF12", "tipo_faltante": "limite"}]
    assert datos["cumple_qa08"] is False
    assert eventos and eventos[0][0] == "reparo_revisar"


def test_revisar_quita_faltantes_que_si_estan_cubiertos():
    from finnorte import qa_revisar
    AN, CS, salida, copy = _revisar_fixture()
    datos = salida(faltantes=[{"requisito": "RF12", "tipo_faltante": "limite"}], cumple=False)
    assert qa_revisar.validar_y_reparar_revisar(datos, {"analizar": copy.deepcopy(AN), "casos": copy.deepcopy(CS)}) == []
    assert datos["casos_faltantes"] == [] and datos["cumple_qa08"] is True


def test_revisar_no_repara_datos_sensibles_ni_hallazgos_inventados():
    """Lo que es juicio o dato sensible sigue siendo error (y se reintenta): la reparación no esconde fugas."""
    from finnorte import qa_revisar
    AN, CS, salida, copy = _revisar_fixture()
    mal = salida(hallazgos=[{"caso_id": "CP-RF12-99", "tipo": "vago", "detalle": "vago: x"}])
    errores = qa_revisar.validar_y_reparar_revisar(mal, {"analizar": copy.deepcopy(AN), "casos": copy.deepcopy(CS)})
    assert any("no corresponde a ningún caso" in e for e in errores)
    clabe = "646180" + "1" * 12
    fuga = salida()
    fuga["hallazgos"] = [{"caso_id": "CP-RF12-01", "tipo": "vago", "detalle": f"vago: {clabe}"}]
    errores = qa_revisar.validar_y_reparar_revisar(fuga, {"analizar": copy.deepcopy(AN), "casos": copy.deepcopy(CS)})
    assert any("forma de" in e for e in errores)


def test_revisar_coherente_queda_igual():
    from finnorte import qa_revisar
    AN, CS, salida, copy = _revisar_fixture()
    datos = salida()
    antes = copy.deepcopy(datos)
    assert qa_revisar.validar_y_reparar_revisar(datos, {"analizar": copy.deepcopy(AN), "casos": copy.deepcopy(CS)}) == []
    assert datos == antes


def test_entonces_concreto_de_cinco_palabras_se_acepta():
    base = {"requisito_id": "RF24", "es_operacion_dinero": False,
            "reglas_negocio": [{"id": "REG-RF24-01", "texto": "x"}]}
    casos = [{"id_caso": f"CP-RF24-0{i}", "titulo": "titulo", "tipo": t, "dado": "una cuenta", "cuando": "intenta entrar",
              "entonces": "el cliente recibe el aviso en su bandeja" if i == 1 else "se rechaza", "regla_citada": "REG-RF24-01"}
             for i, t in enumerate(["positivo", "negativo", "limite"], start=1)]
    assert [e for e in casos_cubren_qa08({"casos": casos}, {"analizar": base}) if "verificable" in e] == []


def test_prompt_v4_de_pytest_pide_estilo_compacto_y_su_codigo_pasa_el_validador():
    from finnorte import etapa_pytest
    assert prompts.versiones("qa_pytest")[-1] == 4
    sistema, usuario = prompts.cargar("qa_pytest").render(casos="{}")
    assert "UNA sola línea" in sistema and "Estilo compacto" in sistema
    casos = [{"id_caso": "CP-RF12-01", "regla_citada": "REG-RF12-01", "tipo": "limite", "entonces": "se acepta"},
             {"id_caso": "CP-RF12-02", "regla_citada": "REG-RF12-01", "tipo": "negativo", "entonces": "SUPUESTO: falta el mensaje"}]
    codigo = (
        "import pytest\nfrom decimal import Decimal\n\n@pytest.fixture\ndef sistema():\n"
        "    pytest.skip(\"Conectar con el sistema bajo prueba\")\n\n"
        "def test_cp_rf12_01(sistema):\n    \"\"\"CP-RF12-01 @RF12 limite REG-RF12-01\"\"\"\n    # Dado\n    monto = Decimal(\"50000.00\")\n"
        "    # Cuando\n    resultado = sistema.ejecutar(\"transferir\", monto=monto)\n    # Entonces\n"
        "    assert resultado[\"estado\"] == \"aceptada\"\n\n"
        "def test_cp_rf12_02(sistema):\n    \"\"\"CP-RF12-02 @RF12 negativo REG-RF12-01 SUPUESTO\"\"\"\n    # Dado\n    # SUPUESTO\n"
        "    # Cuando\n    resultado = sistema.ejecutar(\"transferir\", monto=Decimal(\"-1.00\"))\n    # Entonces\n"
        "    assert resultado[\"estado\"] == \"rechazada\"\n")
    datos = {"nombre_archivo": "test_rf12.py", "codigo_pytest": codigo}
    errores = etapa_pytest.pytest_compila_y_cubre(datos, {"casos": {"casos": casos}})
    assert errores == [], errores


def test_analizar_v3_pide_marcadores_para_datos_con_forma_de_pii():
    assert prompts.versiones("qa_analizar")[-1] == 3
    sistema, _ = prompts.cargar("qa_analizar").render(entrada="RF07 · Registro", contexto="")
    assert "<CORREO_SINTETICO_1>" in sistema and "marcadores" in sistema


# --- analizar: los datos con forma de PII en datos_prueba se cambian por marcadores en vez de rechazarse ----------

def _analisis_con(datos_prueba):
    return {"requisito_id": "RF07", "es_operacion_dinero": False,
            "reglas_negocio": [{"id": "REG-RF07-01", "texto": "El correo debe ser único"}],
            "datos_prueba": datos_prueba, "ambiguedades": []}


def test_correo_de_ejemplo_en_datos_prueba_se_cambia_por_marcador_y_la_etapa_sigue(monkeypatch):
    from finnorte import etapa_analizar, trazas
    eventos = []
    monkeypatch.setattr(trazas, "registrar", lambda tipo, **d: eventos.append((tipo, d)))
    datos = _analisis_con(["correo nuevo: ana.prueba@example.com", "contraseña de 7 caracteres", "teléfono 55 1234 5678"])
    assert etapa_analizar.validar_y_sanear_analizar(datos, {}) == []
    todo = " ".join(datos["datos_prueba"])
    assert "@" not in todo and "1234" not in todo and "<CORREO_1>" in todo and "<TELEFONO_1>" in todo
    assert datos["datos_prueba"][1] == "contraseña de 7 caracteres"
    assert eventos and eventos[0][0] == "saneo_datos_prueba" and eventos[0][1]["elementos"] == 2
    assert "ana.prueba" not in json.dumps(eventos)                 # la bitácora nunca guarda el valor


def test_datos_de_qa10_siguen_siendo_error_aunque_se_sanee():
    from finnorte import etapa_analizar
    datos = _analisis_con(["clienta Mariana Ortega Lugo", "correo ana@example.com"])
    errores = etapa_analizar.validar_y_sanear_analizar(datos, {})
    assert len(errores) == 1 and "datos_prueba[1]" in errores[0]    # el nombre real se rechaza; el correo ya es marcador
    assert datos["datos_prueba"][1] == "correo <CORREO_1>"


def test_sanear_no_toca_lo_que_no_es_pii_ni_estructuras_raras():
    from finnorte import etapa_analizar
    ok = _analisis_con(["monto 50,000.00 MXN", "5 intentos"])
    assert etapa_analizar.sanear_datos_prueba(ok) == 0 and ok["datos_prueba"] == ["monto 50,000.00 MXN", "5 intentos"]
    assert etapa_analizar.sanear_datos_prueba(None) == 0 and etapa_analizar.sanear_datos_prueba({"datos_prueba": "x"}) == 0
    assert etapa_analizar.sanear_datos_prueba({"datos_prueba": [{"a": 1}, 7]}) == 0


def test_la_variante_usa_el_validador_con_saneo_y_casos_pide_un_tope_por_nivel():
    por_nombre = {e.nombre: e for e in variante._etapas()}
    assert por_nombre["analizar"].validar.__name__ == "validar_y_sanear_analizar"
    _, usuario = prompts.cargar("qa_casos").render(analizar="{}", contexto="x", documentos="qa-08")
    assert "CADA tope" in usuario
