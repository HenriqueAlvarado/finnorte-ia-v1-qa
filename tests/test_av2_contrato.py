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


def test_prompt_v3_de_casos_renderiza_y_es_el_mas_reciente():
    assert prompts.versiones("qa_casos")[-1] == 3
    p = prompts.cargar("qa_casos")
    assert p.version == 3 and p.esquema is not None
    _, usuario = p.render(analizar=json.dumps(ANALISIS), contexto="[doc:qa-03] límite diario")
    assert "COBERTURA POR REGLA" in usuario and "qa-08" in usuario and '"id_caso": "CP-RF12-01"' in usuario


def test_casos_y_revisar_reintentan_dos_veces():
    por_nombre = {e.nombre: e for e in variante._etapas()}
    assert por_nombre["casos"].reintentos == 2 and por_nombre["revisar"].reintentos == 2
