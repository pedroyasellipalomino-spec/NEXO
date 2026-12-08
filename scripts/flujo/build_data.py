"""Arma data/flujogramas.json a partir de lo extraído de los flujogramas y regenera js/flujo.js.
Uso: python3 scripts/flujo/extract_flujogramas.py <carpeta_pdf> raw.json
     python3 scripts/flujo/build_data.py raw.json"""
import json, re, sys, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE_URL = "https://www.unimet.edu.ve"

# clave del archivo -> (id, nombre, facultad, ruta en la web)
CARRERAS = [
  ("flujograma-ingenieria-de-sistemas-2026", "ing-sistemas", "Ingeniería de Sistemas", "Ingeniería", "/facultad_ingenieria/ingenieria-de-sistemas/flujograma-ingenieria-de-sistemas-2026/"),
  ("flujograma-ing-civil-mayo-2026", "ing-civil", "Ingeniería Civil", "Ingeniería", "/facultad_ingenieria/ingenieria-civil/flujograma-ing-civil-mayo-2026/"),
  ("flujograma-ingenieria-de-produccion-marzo-2026", "ing-produccion", "Ingeniería de Producción", "Ingeniería", "/facultad_ingenieria/ingenieria-de-produccion/flujograma-ingenieria-de-produccion-marzo-2026/"),
  ("flujograma-ingenieria-electrica-mayo-2026", "ing-electrica", "Ingeniería Eléctrica", "Ingeniería", "/facultad_ingenieria/ingenieria-electrica/flujograma-ingenieria-electrica-mayo-2026/"),
  ("flujograma-ingenieria-mecanica-marzo-2026", "ing-mecanica", "Ingeniería Mecánica", "Ingeniería", "/facultad_ingenieria/ingenieria-mecanica/flujograma-ingenieria-mecanica-marzo-2026/"),
  ("flujograma-ingenieria-quimica-marzo-2026", "ing-quimica", "Ingeniería Química", "Ingeniería", "/facultad_ingenieria/ingenieria-quimica/flujograma-ingenieria-quimica-marzo-2026/"),
  ("2026-flujograma-tsu-en-desarrollo-de-sistemas-inteligentes", "tsu-sistemas-inteligentes", "TSU en Desarrollo de Sistemas Inteligentes", "Ingeniería", "/facultad_ingenieria/tsu-sistemas-inteligentes/2026-flujograma-tsu-en-desarrollo-de-sistemas-inteligentes/"),
  ("flujograma-escuela-ciencias-administrativas-enero-2026", "ciencias-administrativas", "Ciencias Administrativas", "Ciencias Económicas y Sociales", "/faces/ciencias-administrativas/flujograma-escuela-ciencias-administrativas-enero-2026/"),
  ("flujograma-contaduria-publica-dic-2025", "contaduria", "Contaduría Pública", "Ciencias Económicas y Sociales", "/faces/contaduria-publica/flujograma-contaduria-publica-dic-2025/"),
  ("flujograma-economia-empresarial-2025", "economia-empresarial", "Economía Empresarial", "Ciencias Económicas y Sociales", "/faces/economia-empresarial/flujograma-economia-empresarial-2025/"),
  ("flujograma-matematicas-industriales-julio-2026", "matematicas-industriales", "Matemáticas Industriales", "Ciencias", "/facultad_ciencias/matematicas-industriales/flujograma-matematicas-industriales-julio-2026/"),
  ("flujograma-psicologia-2026", "psicologia", "Psicología", "Ciencias", "/facultad_ciencias/psicologia/flujograma-psicologia-2026/"),
  ("flujograma-comunicacion-social-y-empresarial-2025", "comunicacion-social", "Comunicación Social y Empresarial", "Humanidades", "/facultad_humanidades/comunicacion-social-y-empresarial/flujograma-comunicacion-social-y-empresarial-2025/"),
  ("flujograma-educacion-mencion-gerencia-2026", "educacion-gerencia", "Educación — Mención Gerencia", "Humanidades", "/facultad_humanidades/educacion/flujograma-educacion-mencion-gerencia-2026/"),
  ("flujograma-educacion-mencion-inicial-2026", "educacion-inicial", "Educación — Mención Inicial", "Humanidades", "/facultad_humanidades/educacion/flujograma-educacion-mencion-inicial-2026/"),
  ("flujograma-educacion-mencion-integral-2026", "educacion-integral", "Educación — Mención Integral", "Humanidades", "/facultad_humanidades/educacion/flujograma-educacion-mencion-integral-2026/"),
  ("flujograma-idiomas-modernos-septiembre-2025-2", "idiomas-modernos", "Idiomas Modernos", "Humanidades", "/facultad_humanidades/idiomas-modernos/flujograma-idiomas-modernos-septiembre-2025-2/"),
  ("flujograma-turismo-sostenible-2026", "turismo-sostenible", "Turismo Sostenible", "Humanidades", "/facultad_humanidades/turismo-sostenible/flujograma-turismo-sostenible-2026/"),
  ("flujograma-derecho-2026", "derecho", "Derecho", "Estudios Jurídicos y Políticos", "/faejp/derecho/flujograma-derecho-2026/"),
  ("flujograma-estudios-internacionales-2026-mencion-economia", "internacionales-economia", "Estudios Internacionales — Mención Economía", "Estudios Jurídicos y Políticos", "/faejp/estudios-internacionales/flujograma-estudios-internacionales-2026-mencion-economia/"),
  ("flujograma-estudios-internacionales-mencion-derecho", "internacionales-derecho", "Estudios Internacionales — Mención Derecho", "Estudios Jurídicos y Políticos", "/faejp/estudios-internacionales/flujograma-estudios-internacionales-mencion-derecho/"),
  ("flujograma-estudios-liberales-2026-color", "estudios-liberales", "Estudios Liberales", "Estudios Jurídicos y Políticos", "/faejp/estudios-liberales/flujograma-estudios-liberales-2026-color/"),
]

CRED = re.compile(r'(\d{2,3})\s*(?:cr[eé]d(?:itos)?|CR[EÉ]D(?:ITOS)?|cr|CR|Cr|Cré\w*)\.?(\s*BP)?')

def min_creditos(nota, prereqs):
    """Créditos totales exigidos. Se ignora la alternativa '57 cr BP' (bloque profesional)."""
    for m in CRED.finditer(nota or ''):
        if not m.group(2): return int(m.group(1))
    return None

def limpiar(m, codigos):
    pre = []
    for p in m['prereqs']:
        if p != m['codigo'] and p in codigos and p not in pre: pre.append(p)
    nota = re.sub(r'\s+', ' ', m.get('nota') or '').strip()
    return {
        "codigo": m['codigo'], "nombre": m['nombre'].strip(),
        "periodo": m['periodo'], "creditos": m['creditos'] if m['creditos'] is not None else 0,
        "prereqs": pre, "minCreditos": min_creditos(nota, pre), "nota": nota,
        **({"verificar": True} if m.get('verificar') else {}),
        **({"alternativas": m['alternativas']} if m.get('alternativas') else {}),
    }

def main(raw_path):
    raw = json.load(open(raw_path, encoding='utf-8'))
    mec = json.load(open(os.path.join(ROOT, 'data', 'mecanica_manual.json'), encoding='utf-8'))
    raw['flujograma-ingenieria-mecanica-marzo-2026'] = [
        dict(codigo=c, nombre=n, periodo=p, creditos=(0 if p == 99 else 3), prereqs=pr, nota=no) for c, n, p, pr, no in mec]
    out = []
    for key, cid, nombre, fac, ruta in CARRERAS:
        ms = raw[key]
        # descartar ruido: entradas sin créditos legibles que en realidad vienen de notas o tablas del PDF
        basura = re.compile(r'aprobado|universitario|acad[eé]mico|cambio|minor|\(M[A-Z]*\)', re.I)
        ms = [m for m in ms if not (m.get('verificar') and (re.match(r'^(FGE|FPS)', m['codigo']) or basura.search(m['nombre'])))]
        # materias a elegir (p. ej. "Alemán ó Francés I"): mismo nombre y trimestre -> una sola entrada
        alias = {}; unicas = []
        for m in sorted(ms, key=lambda m: (m['periodo'], m.get('_y', 0), m.get('_x', 0))):
            gem = next((u for u in unicas if u['periodo'] == m['periodo'] and u['nombre'].lower() == m['nombre'].lower()
                        and re.search(r'\s[oó]\s', m['nombre'])), None)
            if gem: alias[m['codigo']] = gem['codigo']; gem.setdefault('alternativas', []).append(m['codigo'])
            else: unicas.append(m)
        for m in unicas: m['prereqs'] = [alias.get(p, p) for p in m['prereqs']]
        ms = unicas
        codigos = {m['codigo'] for m in ms}
        mats = [limpiar(m, codigos) for m in sorted(ms, key=lambda m: (m['periodo'], m.get('_y', 0)))]
        out.append({"id": cid, "nombre": nombre, "facultad": fac, "fuente": BASE_URL + ruta, "materias": mats})
        print(f"{nombre:46} {len(mats):3} materias  {sum(m['creditos'] for m in mats):4} UC")
    data_path = os.path.join(ROOT, 'data', 'flujogramas.json')
    json.dump(out, open(data_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    import build_flujo; build_flujo.main()

if __name__ == '__main__':
    main(sys.argv[1])
