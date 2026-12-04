"""A4 · Herramientas y validador de la variante v1-qa (Luis).

Catálogo (decisiones de Luis):
| Herramienta      | Descripción                                   | Tipo        | Control                                          | Límite |
|------------------|-----------------------------------------------|-------------|--------------------------------------------------|--------|
| listar_pytest    | Lista los pytest generados en el sandbox      | lectura     | Solo lee `bitacora/pytest_sandbox/`              | —      |
| ejecutar_pytest  | Corre UN pytest generado y devuelve el resumen| SENSIBLE    | Confirmación humana; nombre `test_rfNN.py`; solo dentro del sandbox; sin variables de entorno con secretos | 30 s |

Validador con lógica tradicional (corre en CADA respuesta de /v1/qa y se muestra en la interfaz):
- escenarios obligatorios del requisito base de registro (registro exitoso, correo duplicado, contraseña de menos de
  8 caracteres, mensaje de confirmación);
- el pytest generado compila;
- «sin información externa» (decisión de Luis: fuentes + cifras): cada fuente citada está entre las recuperadas y
  cada cifra de los casos aparece en el requisito o en el corpus.
"""
from __future__ import annotations

import os
import re
import subprocess
from decimal import Decimal
import sys
from pathlib import Path

from .config import RAIZ
from .herramientas import Herramienta

SANDBOX = RAIZ / "bitacora" / "pytest_sandbox"
PATRON = re.compile(r"^test_rf\d+\.py$")
TIEMPO_MAX_S = 30


# ───────────────────────────── herramientas ─────────────────────────────
def _ruta_en_sandbox(archivo: str) -> Path:
    if not isinstance(archivo, str) or not PATRON.match(archivo):
        raise ValueError(f"Nombre no permitido: {archivo!r}. Solo test_rfNN.py")
    ruta = (SANDBOX / archivo).resolve()
    if ruta.parent != SANDBOX.resolve():
        raise ValueError("La ruta sale del sandbox")
    return ruta


def guardar_pytest(nombre: str, codigo: str) -> str:
    """Lo usa /v1/qa para dejar el pytest generado en el sandbox; devuelve el nombre guardado."""
    ruta = _ruta_en_sandbox(nombre)
    SANDBOX.mkdir(parents=True, exist_ok=True)
    ruta.write_text(codigo, encoding="utf-8")
    return ruta.name


def listar_pytest() -> list[str]:
    return sorted(p.name for p in SANDBOX.glob("test_rf*.py")) if SANDBOX.exists() else []


def ejecutar_pytest(archivo: str) -> dict:
    ruta = _ruta_en_sandbox(archivo)
    if not ruta.exists():
        raise FileNotFoundError(f"{archivo} no existe en el sandbox; genera primero el pytest con /v1/qa")
    # Sin secretos en el entorno del proceso hijo: el código lo generó un modelo
    entorno = {k: v for k, v in os.environ.items() if not re.search(r"KEY|SECRET|TOKEN|PASS", k, re.I)}
    try:
        p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", ruta.name],
                           cwd=SANDBOX, env=entorno, capture_output=True, text=True, timeout=TIEMPO_MAX_S)
    except subprocess.TimeoutExpired:
        return {"ok": False, "archivo": archivo, "resumen": f"Se detuvo: pasó de {TIEMPO_MAX_S} s"}
    lineas = (p.stdout or p.stderr).strip().splitlines()
    resumen = lineas[-1] if lineas else ""
    # Ronda 2: el pytest de q01 dio «5 skipped» y salía ok=True sin haber verificado nada
    sin_verificar = p.returncode == 0 and "passed" not in resumen
    return {"ok": p.returncode == 0 and not sin_verificar, "archivo": archivo, "codigo_salida": p.returncode,
            "resumen": resumen, "salida": "\n".join(lineas[-15:]),
            **({"aviso": "Ninguna prueba se ejecutó de verdad (todas se saltaron): no cuenta como aprobado"}
               if sin_verificar else {})}


def herramientas_v1qa() -> list[Herramienta]:
    return [
        Herramienta("listar_pytest", "Lista los archivos pytest generados que hay en el sandbox (solo lectura)",
                    {"type": "object", "properties": {}, "additionalProperties": False}, listar_pytest),
        Herramienta("ejecutar_pytest", "Ejecuta UN archivo pytest generado del sandbox (máximo 30 s) y devuelve el resumen",
                    {"type": "object", "required": ["archivo"], "additionalProperties": False,
                     "properties": {"archivo": {"type": "string", "pattern": r"^test_rf\d+\.py$"}}},
                    ejecutar_pytest, sensible=True),
    ]


def validar_plan_v1qa(resultado, propuestas: list[tuple[str, dict]]) -> list[str]:
    """Antes de ofrecer la confirmación: no se ofrece correr un archivo que no existe."""
    hallazgos = []
    for nombre, args in propuestas:
        if nombre == "ejecutar_pytest" and args.get("archivo") not in listar_pytest():
            hallazgos.append(f"Bloqueado: {args.get('archivo')} no existe en el sandbox (genera primero el pytest)")
    return hallazgos


# ───────────────────────────── validador de cada respuesta ─────────────────────────────
OBLIGATORIOS_REGISTRO = {
    "registro exitoso": [r"exitos", r"registr\w* correctamente", r"se crea la cuenta", r"cuenta creada", r"se registra"],
    "correo duplicado": [r"duplicad", r"ya (?:existe|registrad)", r"repetid", r"mismo correo"],
    "contraseña de menos de 8 caracteres": [r"(?:menos de|menor a|<)\s*8", r"7 caracteres", r"siete caracteres"],
    "mensaje de confirmación": [r"confirmaci[oó]n", r"mensaje de bienvenida", r"correo de confirmaci"],
}
_IDS = re.compile(r"\b(?:RF\d+(?:\.\d+)*|CP-[\w-]+|REG-[\w-]+|qa-\d+|ing-\d+|SEC-\d+)\b", re.I)
_CIFRA = re.compile(r"\d[\d,]*(?:\.\d+)?")


def _canon(valor) -> str:
    """8,000 · 8000.00 · 8000 son la misma cifra: se comparan por valor, no por cómo se escribieron."""
    return format(Decimal(valor).normalize(), "f")


def _cifras(texto: str) -> set[str]:
    limpio = _IDS.sub(" ", texto)
    return {_canon(c.replace(",", "").rstrip(".")) for c in _CIFRA.findall(limpio) if c.replace(",", "").rstrip(".")}


def _texto_corpus() -> str:
    return "\n".join(p.read_text(encoding="utf-8") for carpeta in ("v1-qa", "comun")
                     for p in (RAIZ / "corpus" / carpeta).glob("*.md"))


def validar_qa(salida: dict, requisito: str) -> dict:
    art = salida.get("artefacto") or {}
    casos = (art.get("casos") or {}).get("casos") or []
    texto_casos = "\n".join(" ".join(str(c.get(k, "")) for k in ("titulo", "dado", "cuando", "entonces")) for c in casos)
    revisiones = []

    if salida.get("abstuvo"):
        return {"ok": True, "revisiones": [{"regla": "abstención", "ok": True,
                                            "detalle": "El sistema se abstuvo; no hay artefacto que validar"}]}

    if re.search(r"registr", requisito, re.I):
        for escenario, patrones in OBLIGATORIOS_REGISTRO.items():
            hay = any(re.search(p, texto_casos, re.I) for p in patrones)
            revisiones.append({"regla": f"escenario obligatorio: {escenario}", "ok": hay,
                               "detalle": "cubierto" if hay else "no aparece en los casos"})
    else:
        revisiones.append({"regla": "escenarios obligatorios de registro", "ok": True,
                           "detalle": "no aplica: el requisito no es de registro"})

    codigo = str((art.get("pytest") or {}).get("codigo_pytest", ""))
    try:
        compile(codigo, "pytest_generado", "exec") if codigo else None
        revisiones.append({"regla": "el pytest compila", "ok": bool(codigo),
                           "detalle": "compila" if codigo else "no se generó pytest"})
    except SyntaxError as e:
        revisiones.append({"regla": "el pytest compila", "ok": False, "detalle": f"SyntaxError línea {e.lineno}"})

    recuperadas = {str(f).split("#")[0] for f in salida.get("fuentes") or []}
    citadas = {str(c.get("fuente")) for c in casos if c.get("fuente")}
    externas = sorted(c for c in citadas if c.split("#")[0] not in recuperadas)
    revisiones.append({"regla": "sin información externa: fuentes", "ok": not externas,
                       "detalle": f"citadas fuera de lo recuperado: {externas}" if externas else
                                  f"{len(citadas)} fuentes citadas, todas recuperadas"})

    permitidas = _cifras(requisito) | _cifras(_texto_corpus())
    # Ajuste tras las rondas 1 y 2: los valores frontera que pide qa-08 salen de una cifra permitida y no son
    # información externa: el monto cero, un centavo arriba/abajo de un monto (8,000 → 8000.01 y 7999.99) y una
    # unidad arriba/abajo de un límite entero (8 caracteres → 7; 64 → 65).
    permitidas |= {"0"} | {_canon(Decimal(c) + d) for c in list(permitidas)
                           for d in (Decimal("0.01"), Decimal("-0.01"), 1, -1)}
    inventadas = sorted(_cifras(texto_casos) - permitidas, key=lambda x: (len(x), x))
    revisiones.append({"regla": "sin información externa: cifras", "ok": not inventadas,
                       "detalle": f"cifras que no vienen del requisito ni del corpus: {inventadas[:8]}" if inventadas
                                  else "todas las cifras vienen del requisito o del corpus"})
    return {"ok": all(r["ok"] for r in revisiones), "revisiones": revisiones}
