"""Genera js/flujo.js (FLUJO) desde data/flujogramas.json.
Uso: python3 scripts/flujo/build_flujo.py

FLUJO["<carrera como en CARRERAS>"] = { fuente, m: [[código, nombre, trimestre, créditos, [prelaciones], mínimo de créditos, nota, extra]] }
- trimestre 99 = requisitos adicionales (servicio comunitario, pasantías…)
- extra (opcional): { alt: [códigos que también valen], v: 1 si hay que verificarla contra el PDF }"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# id del flujograma -> nombre de la carrera en CARRERAS (js/data.js)
NOMBRES = {
  "ing-sistemas": "Ingeniería de Sistemas", "ing-civil": "Ingeniería Civil", "ing-produccion": "Ingeniería de Producción",
  "ing-electrica": "Ingeniería Eléctrica", "ing-mecanica": "Ingeniería Mecánica", "ing-quimica": "Ingeniería Química",
  "tsu-sistemas-inteligentes": "TSU en Sistemas Inteligentes", "ciencias-administrativas": "Ciencias Administrativas",
  "contaduria": "Contaduría Pública", "economia-empresarial": "Economía Empresarial", "matematicas-industriales": "Matemáticas Industriales",
  "psicologia": "Psicología", "comunicacion-social": "Comunicación Social y Empresarial",
  "educacion-gerencia": "Educación, mención Gerencia", "educacion-inicial": "Educación, mención Educación Inicial",
  "educacion-integral": "Educación, mención Educación Integral", "idiomas-modernos": "Idiomas Modernos",
  "turismo-sostenible": "Turismo Sostenible, mención Gestión de la Hospitalidad", "derecho": "Derecho",
  "internacionales-economia": "Estudios Internacionales, mención Economía Internacional",
  "internacionales-derecho": "Estudios Internacionales, mención Derecho Internacional", "estudios-liberales": "Estudios Liberales",
}

def fila(m):
    extra = {}
    if m.get("alternativas"): extra["alt"] = m["alternativas"]
    if m.get("verificar"): extra["v"] = 1
    f = [m["codigo"], m["nombre"], m["periodo"], m["creditos"], m["prereqs"], m.get("minCreditos") or 0, m.get("nota") or "", extra]
    while f and f[-1] in ({}, "", 0): f.pop()   # recorta lo vacío del final (nunca código, nombre ni trimestre)
    return f

def main():
    data = json.load(open(os.path.join(ROOT, "data", "flujogramas.json"), encoding="utf-8"))
    out = {}
    for c in data:
        out[NOMBRES[c["id"]]] = {"fuente": c["fuente"], "m": [fila(m) for m in c["materias"]]}
    js = ("/* Flujogramas completos de la Unimet (trimestre, créditos y prelaciones), generado por scripts/flujo/build_flujo.py.\n"
          "   No editar a mano: cambiar data/flujogramas.json y volver a generar. */\n"
          "const FLUJO = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";\n")
    open(os.path.join(ROOT, "js", "flujo.js"), "w", encoding="utf-8").write(js)
    print(f"js/flujo.js: {len(out)} carreras, {sum(len(v['m']) for v in out.values())} materias, {len(js)//1024} KB")

if __name__ == "__main__":
    main()
