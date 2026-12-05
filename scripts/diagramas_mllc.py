"""Genera los diagramas "IA en el ciclo de vida de ML": etapas de ai-mllc con las piezas del toolkit.

Uso: python3 scripts/diagramas_mllc.py [--out docs/img]
Escribe un .html por variante y, si encuentra Google Chrome, también el .png. Además escribe
docs/ciclo-mllc.html, la versión interactiva, desde scripts/ciclo_mllc.template.html.
Los conteos de golden rules salen de adapters/mllc/golden-rules/; el resto del mapeo está abajo.
"""
import argparse
import json
import html
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DOMAINS = {
    "ml": {"file": "ml-foundations", "label": "ml-foundations", "color": "#ffffff"},
    "cr": {"file": "credit-scoring", "label": "riesgo de crédito", "color": "#5ec8f2"},
    "fr": {"file": "fraud", "label": "fraude", "color": "#ff7a95"},
    "co": {"file": "collections", "label": "cobranzas", "color": "#c6e86f"},
}

# Columnas del ciclo: (id, etapa de ai-mllc o None, título de la caja, subtítulo)
STAGES = [
    ("discovery", None, "discover-initiative", "/mllc-discovery"),
    ("intake", "intake", "frame-initiative", "intake"),
    ("understand", "understand", "data-explorer", "understand"),
    ("observe", "observe", "training-universe-builder", "observe"),
    ("features", "features", "feature-engineer", "features"),
    ("dataset", "dataset", "modeling-dataset-builder", "dataset"),
    ("model", "model", "ml-modeling-lab", "model"),
    ("deploy", "deploy", "Despliegue", "deploy (opcional)"),
    ("monitor", None, "Monitoreo y reentrenamiento", "después de ai-mllc · toolkit"),
]

PHASES = [
    ("Problemática, ideación e impacto", "#2f8f94", "#1f5d61", ["discovery", "intake"]),
    ("Datos", "#9b7fe0", "#2a1f3d", ["understand", "observe", "features"]),
    ("Modelado y validación", "#e8a33d", "#6b4a22", ["dataset", "model"]),
    ("Despliegue y operación", "#8fc46a", "#3f5a30", ["deploy", "monitor"]),
]

# Chequeos (helper, línea de guiones) por etapa y dominio
CHECKS = {
    "ml": {
        "understand": ["check_traceability"],
        "observe": ["target_profile", "check_universe"],
        "features": ["check_leakage", "check_feature_names"],
        "dataset": ["check_dataset"],
        "model": ["check_concentration", "psi"],
        "monitor": ["check_inputs", "psi", "promotion"],
    },
    "cr": {
        "observe": ["roll_rate"],
        "features": ["forbidden_columns"],
        "model": ["check_woe_bins", "check_ratings"],
    },
    "fr": {
        "observe": ["check_label_sources", "label_maturity"],
        "features": ["check_point_in_time", "forbidden_columns"],
        "model": ["fraud_metrics"],
        "monitor": ["check_exploration"],
    },
    "co": {
        "observe": ["check_training_population"],
        "model": ["check_ratings · control"],
        "deploy": ["check_control_group"],
    },
}

# Plantillas (complementario, línea punteada) por etapa y dominio
TEMPLATES = {
    "ml": {
        "discovery": ["discovery"],
        "features": ["feature-handoff"],
        "dataset": ["dataset-contract"],
        "model": ["modeling-spec", "leaderboard"],
        "deploy": ["ficha-impacto"],
    },
    "cr": {},
    "fr": {"intake": ["problem-framing"], "understand": ["inventario-reglas"]},
    "co": {"intake": ["problem-framing"]},
}

VARIANTS = [
    ("ml", ["ml"], "ml-practices", "ml-foundations", "ml-foundations"),
    ("credito", ["ml", "cr"], "credit-scoring-ml", "ml-foundations + riesgo de crédito",
     "ml-foundations credit-scoring"),
    ("fraude", ["ml", "fr"], "fraud-ml", "ml-foundations + fraude", "ml-foundations fraud"),
    ("cobranzas", ["ml", "cr", "co"], "collections-ml", "ml-foundations + riesgo de crédito + cobranzas",
     "ml-foundations credit-scoring collections"),
]


# Conocimiento por etapa y dominio (archivos de domains/<dominio>/knowledge/)
KNOWLEDGE = {
    "ml": {
        "intake": ["00-flujo"], "understand": ["08-trazabilidad", "02-leakage"],
        "observe": ["01-universo-particiones"], "features": ["02-leakage", "03-features"],
        "dataset": ["03b-dataset"], "model": ["04-modelado", "05-poblacion-y-sesgo"],
        "deploy": ["09-documentacion"], "monitor": ["06-monitoreo", "07-experimentacion"],
    },
    "cr": {
        "intake": ["00-flujo"], "understand": ["12-trazabilidad"],
        "observe": ["01-definicion-default", "02-particiones-validacion"],
        "features": ["03-leakage", "04-features"],
        "model": ["05-modelado-calibracion", "06-sesgo-seleccion", "10-ratings", "08-equidad-regulacion"],
        "deploy": ["09-documentacion", "11-experimentacion"], "monitor": ["07-estabilidad-monitoreo"],
    },
    "fr": {
        "intake": ["00-flujo"], "understand": ["00-flujo"],
        "observe": ["01-target-y-etiquetas", "02-particiones-y-validacion"],
        "features": ["03-leakage", "04-features"], "dataset": ["06-reglas-y-sesgo"],
        "model": ["05-metricas-y-umbrales", "08-regulacion-y-equidad"],
        "deploy": ["06-reglas-y-sesgo"], "monitor": ["07-deriva-y-monitoreo"],
    },
    "co": {
        "intake": ["00-flujo"], "understand": ["00-flujo"], "observe": ["01-target-y-features"],
        "features": ["01-target-y-features"], "model": ["02-chequeos"], "deploy": ["02-chequeos"],
        "monitor": ["02-chequeos"],
    },
}

DOC_TEMPLATES = {"ml": ["model-card", "checklist-validacion"], "cr": ["model-card", "checklist-validacion"],
                 "fr": ["model-card", "checklist-validacion"], "co": []}

STAGE_INFO = {
    "discovery": "Opcional, antes del intake. Deja DISCOVERY_LOG.md y un borrador del PRD.",
    "intake": "¿Hace falta ML? Problem framing: decisión, población, momento de la predicción, uso y respaldo.",
    "understand": "Investigar fuentes y factibilidad: se puede reconstruir predicción → decisión → resultado.",
    "observe": "Delimitar el universo, definir el target y diseñar la validación en el tiempo.",
    "features": "Cosechar features con su fecha de disponibilidad, sin leakage, y documentar la selección.",
    "dataset": "Una receta para train, validación y scoring; integridad del dataset y contrato.",
    "model": "Spec, baselines, leaderboard, incertidumbre de cada métrica, calibración y población.",
    "deploy": "Despliegue opcional en ai-mllc: impacto, reversión, documentación y registro de decisiones.",
    "monitor": "Fuera de ai-mllc: gate de entradas, deriva, regla de promoción y reentrenamiento.",
}


def parse_rules(key):
    text = (ROOT / "adapters/mllc/golden-rules" / f"{DOMAINS[key]['file']}.md").read_text(encoding="utf-8")
    rules = []
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        head, _, body = block.partition("\n")
        m = re.match(r"(\S+) \(v(\d+)\)", head)
        if not m:
            continue
        meta = dict(re.findall(r"^- (\w+):\s*(.+)$", body, flags=re.M))
        prose = "\n".join(l for l in body.strip().splitlines() if not re.match(r"^- \w+:", l)).strip()
        rules.append({"id": m.group(1), "v": int(m.group(2)), "dom": key, "fuerza": meta.get("fuerza"),
                      "etapa": meta.get("etapa"), "mecanismo": meta.get("mecanismo"),
                      "estado": meta.get("estado"), "texto": prose})
    return rules


def readme_index():
    """Descripción de cada pieza según el índice del README: (dominio, pieza) -> qué hace."""
    names = {"ml-foundations": "ml", "credit-scoring": "cr", "fraud": "fr", "collections": "co"}
    out = {}
    for line in (ROOT / "README.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 3 and cells[0] in names:
            for piece in re.findall(r"`([^`]+)`", cells[1]):
                name = Path(piece).stem.replace(".example", "")
                out[f"{names[cells[0]]}:{name}"] = cells[2]
    return out


def interactive_data():
    return {
        "domains": DOMAINS,
        "stages": [{"id": s[0], "etapa": s[1], "titulo": s[2], "sub": s[3], "info": STAGE_INFO[s[0]]} for s in STAGES],
        "phases": [{"nombre": p[0], "color": p[1], "stages": p[3]} for p in PHASES],
        "checks": CHECKS, "templates": TEMPLATES, "knowledge": KNOWLEDGE, "docTemplates": DOC_TEMPLATES,
        "rules": [r for k in DOMAINS for r in parse_rules(k)],
        "desc": readme_index(),
    }


def rule_counts():
    counts = {}
    for key, d in DOMAINS.items():
        text = (ROOT / "adapters/mllc/golden-rules" / f"{d['file']}.md").read_text(encoding="utf-8")
        per = {}
        for st in re.findall(r"^- etapa:\s*(\S+)", text, flags=re.M):
            per[st] = per.get(st, 0) + 1
        counts[key] = per
    return counts


# Geometría
BOX_W, BOX_H, GAP, PAD, PGAP = 210, 118, 50, 24, 40
X0, PANEL_Y, BOX_Y = 40, 330, 500
PILL_H, PILL_GAP = 40, 12
TPL_Y0 = 346
W = 2580


def layout():
    xs, panels, x = {}, [], X0
    for name, fg, bg, ids in PHASES:
        start = x
        x += PAD
        for i, sid in enumerate(ids):
            xs[sid] = x
            x += BOX_W + (GAP if i < len(ids) - 1 else 0)
        x += PAD
        panels.append((name, fg, bg, start, x))
        x += PGAP
    return xs, panels


def esc(s):
    return html.escape(s, quote=True)


def build(slug, doms, skill, subtitle, compose_args, counts):
    xs, panels = layout()
    n_pills = max(sum(len(CHECKS[d].get(s[0], [])) for d in doms) for s in STAGES)
    pills_top = BOX_Y + BOX_H + 50
    panel_bottom = max(pills_top + n_pills * (PILL_H + PILL_GAP) + 20, BOX_Y + BOX_H + 120)
    bar_y = panel_bottom + 40
    H = bar_y + 120

    panel_parts, parts, svg = [], [], []
    total = sum(sum(counts[d].values()) for d in doms)

    # Paneles por fase
    for name, fg, bg, x1, x2 in panels:
        panel_parts.append(f'<div class="panel" style="left:{x1}px;top:{PANEL_Y}px;width:{x2 - x1}px;'
                     f'height:{panel_bottom - PANEL_Y}px;background:{bg};border-color:{fg}88"></div>')
        panel_parts.append(f'<div class="phase" style="left:{x1}px;top:{PANEL_Y - 44}px;width:{x2 - x1}px;'
                     f'color:{fg}">{esc(name)}</div>')

    for sid, stage, title, sub in STAGES:
        x = xs[sid]
        cx = x + BOX_W / 2
        badges = []
        if stage:
            for d in doms:
                c = counts[d].get(stage, 0)
                if c:
                    pre = "" if d == "ml" else "+"
                    badges.append(f'<span style="color:{DOMAINS[d]["color"]}">{pre}{c}</span>')
        gr = f'<div class="gr">golden rules {" ".join(badges)}</div>' if badges else ""
        if stage and not badges:
            gr = '<div class="gr">golden rules 0</div>'
        parts.append(f'<div class="box" style="left:{x}px;top:{BOX_Y}px;width:{BOX_W}px;height:{BOX_H}px">'
                     f'<div class="t">{esc(title)}</div><div class="s">{esc(sub)}</div>{gr}</div>')

        # Chequeos debajo
        y = pills_top
        items = [(d, c) for d in doms for c in CHECKS[d].get(sid, [])]
        if items:
            last = pills_top + (len(items) - 1) * (PILL_H + PILL_GAP)
            svg.append(f'<line x1="{cx}" y1="{last}" x2="{cx}" y2="{BOX_Y + BOX_H + 10}" class="helper" '
                       f'marker-end="url(#ah)"/>')
        for d, c in items:
            col = DOMAINS[d]["color"]
            fs = min(15, round(182 / (0.61 * len(c)), 1))
            parts.append(f'<div class="pill mono" style="left:{x + 6}px;top:{y}px;width:{BOX_W - 12}px;'
                         f'height:{PILL_H}px;border-color:{col};color:{col};font-size:{fs}px">{esc(c)}</div>')
            y += PILL_H + PILL_GAP

        # Plantillas arriba
        tpls = [(d, t) for d in doms for t in TEMPLATES[d].get(sid, [])]
        if tpls:
            ty = TPL_Y0 + (2 - len(tpls)) * (PILL_H + PILL_GAP) // 2
            svg.append(f'<line x1="{cx}" y1="{ty}" x2="{cx}" y2="{BOX_Y - 10}" class="compl" marker-end="url(#ah)"/>')
            for d, t in tpls:
                col = DOMAINS[d]["color"]
                parts.append(f'<div class="pill tpl" style="left:{x + 20}px;top:{ty}px;width:{BOX_W - 40}px;'
                             f'height:{PILL_H}px;border-color:{col};color:{col}">{esc(t)}</div>')
                ty += PILL_H + PILL_GAP

    # Flechas de dependencia entre etapas
    order = [s[0] for s in STAGES]
    my = BOX_Y + BOX_H / 2
    for a, b in zip(order, order[1:]):
        svg.append(f'<line x1="{xs[a] + BOX_W}" y1="{my}" x2="{xs[b] - 6}" y2="{my}" class="dep" marker-end="url(#ah)"/>')

    # Documentación y barra de la skill
    doc_w = xs["intake"] + BOX_W - X0
    docs = "model-card · checklist-validacion"
    last = [d for d in doms if d in ("cr", "fr")]
    doc_cols = (f'<span style="color:{DOMAINS[last[-1]]["color"]}">(de {DOMAINS[last[-1]]["label"]})</span>'
                if last else "(genéricas)")
    parts.append(f'<div class="box doc" style="left:{X0}px;top:{bar_y}px;width:{doc_w}px;height:76px">'
                 f'<div class="t">Documentación</div><div class="s">{docs} {doc_cols}</div></div>')
    bx = xs["understand"] - PAD
    parts.append(f'<div class="bar" style="left:{bx}px;top:{bar_y}px;width:{W - 40 - bx}px;height:76px">'
                 f'<div><span class="k">skill de soporte</span> <b>{esc(skill)}</b>'
                 f'<span class="sep">|</span><span class="k">catálogo</span> '
                 f'<span class="mono">compose.py {esc(compose_args)}</span> → <b>{total} golden rules</b></div></div>')

    # Leyenda
    legend_dom = "".join(
        f'<div class="lrow"><span class="sw" style="border-color:{DOMAINS[d]["color"]}"></span>'
        f'<span style="color:{DOMAINS[d]["color"]}">{esc(DOMAINS[d]["label"])}</span></div>' for d in doms)
    parts.append(
        '<div class="legend">'
        '<div class="lrow"><svg width="64" height="16"><line x1="2" y1="8" x2="60" y2="8" class="dep" marker-end="url(#ah)"/></svg>Etapa siguiente</div>'
        '<div class="lrow"><svg width="64" height="16"><line x1="2" y1="8" x2="60" y2="8" class="helper" marker-end="url(#ah)"/></svg>Chequeo (falla con error)</div>'
        '<div class="lrow"><svg width="64" height="16"><line x1="2" y1="8" x2="60" y2="8" class="compl" marker-end="url(#ah)"/></svg>Plantilla</div>'
        f'<div class="lsep"></div>{legend_dom}</div>')

    title = ('<div class="title"><span class="ia">IA</span> en el ciclo de vida de ML</div>'
             f'<div class="subtitle">ai-mllc + margara-toolkit · {esc(subtitle)}</div>')

    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>IA en el ciclo de vida de ML · {esc(subtitle)}</title>
<style>
*{{box-sizing:border-box}}
body{{margin:0;background:#0b0b0d;color:#eee;font-family:"Helvetica Neue",Helvetica,Arial,sans-serif}}
#c{{position:relative;width:{W}px;height:{H}px;overflow:hidden}}
.title{{position:absolute;top:28px;width:100%;text-align:center;font-size:76px;font-style:italic;font-weight:300;color:#ddd;letter-spacing:-1px}}
.ia{{color:#9b7fe0}}
.subtitle{{position:absolute;top:130px;width:100%;text-align:center;font-size:26px;color:#999}}
.panel{{position:absolute;border:3px solid;border-radius:2px}}
.phase{{position:absolute;text-align:center;font-weight:700;font-size:26px}}
.box{{position:absolute;background:#0b0b0d;border:2.5px solid #e8e8e8;border-radius:16px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:6px}}
.box .t{{font-size:19px;font-weight:600}}
.box .s{{font-size:15px;color:#9a9a9a;margin-top:4px}}
.box .gr{{font-size:14px;color:#bbb;margin-top:8px}}
.box .gr span{{font-weight:700;margin-left:3px}}
.box.doc{{border-radius:38px}}
.pill{{position:absolute;background:#0b0b0d;border:2px solid;border-radius:22px;display:flex;align-items:center;justify-content:center;font-size:15px;white-space:nowrap}}
.pill.tpl{{border-style:dotted;border-radius:8px;font-size:15px}}
.mono{{font-family:Menlo,Monaco,monospace}}
.bar{{position:absolute;border:2.5px dashed #ccc;border-radius:10px;display:flex;align-items:center;justify-content:center;font-size:21px;color:#ddd}}
.bar .k{{color:#888;font-size:17px;text-transform:uppercase;letter-spacing:1px;margin-right:6px}}
.bar .sep{{color:#555;margin:0 22px}}
.bar .mono{{font-size:18px;color:#ccc}}
.legend{{position:absolute;top:196px;left:0;right:0;margin:0 auto;width:max-content;border:2px solid #666;padding:6px 22px;font-size:18px;display:flex;gap:28px;align-items:center;white-space:nowrap}}
.lrow{{display:flex;align-items:center;gap:8px;height:34px}}
.lsep{{border-left:1px solid #555;height:26px}}
.sw{{display:inline-block;width:40px;height:18px;border:2px solid;border-radius:10px}}
svg.ov{{position:absolute;left:0;top:0}}
line.dep{{stroke:#eee;stroke-width:2.5}}
line.helper{{stroke:#eee;stroke-width:2.2;stroke-dasharray:8 6}}
line.compl{{stroke:#eee;stroke-width:2.2;stroke-dasharray:2 4}}
</style></head><body><div id="c">
<svg width="0" height="0" style="position:absolute"><defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 L3,5 z" fill="#eee"/></marker></defs></svg>
{title}
{''.join(panel_parts)}
<svg class="ov" width="{W}" height="{H}">{''.join(svg)}</svg>
{''.join(parts)}
</div></body></html>
""", H


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs/img"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    counts = rule_counts()
    chrome = shutil.which("google-chrome") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    for slug, doms, skill, subtitle, compose_args in VARIANTS:
        page, h = build(slug, doms, skill, subtitle, compose_args, counts)
        f = out / f"ciclo-mllc-{slug}.html"
        f.write_text(page, encoding="utf-8")
        if Path(chrome).exists():
            subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                            "--force-device-scale-factor=1", f"--window-size={W},{h}",
                            f"--screenshot={out / f'ciclo-mllc-{slug}.png'}", f.as_uri()],
                           check=True, capture_output=True)
        print(f)
    tpl = (ROOT / "scripts/ciclo_mllc.template.html").read_text(encoding="utf-8")
    data = json.dumps(interactive_data(), ensure_ascii=False).replace("</", "<\\/")
    page = ROOT / "docs/ciclo-mllc.html"
    page.write_text(tpl.replace("/*DATA*/null", data), encoding="utf-8")
    print(page)


if __name__ == "__main__":
    main()
