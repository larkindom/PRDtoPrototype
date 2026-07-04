#!/usr/bin/env python3
"""Turn a structured PRD (YAML) into a single, dependency-free, clickable
HTML prototype: one screen per PRD screen, with buttons wired to the flow
you defined, so a PM can put a walkthrough in front of a stakeholder before
a single line of product code exists.

Usage: python build_prototype.py <prd.yaml> --out <prototype.html>
"""
import argparse
import html
import json
import sys

import yaml


class PRDError(ValueError):
    """Raised when a PRD is structurally invalid (not a YAML syntax error)."""


def load_prd(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        prd = yaml.safe_load(f)
    validate_prd(prd)
    return prd


def validate_prd(prd: dict) -> None:
    """Fail loudly on a broken PRD rather than silently generating a dead
    prototype: missing title, no screens, duplicate screen ids, or an action
    pointing at a screen that doesn't exist.
    """
    errors = []
    for field in ("title", "screens"):
        if not prd.get(field):
            errors.append(f"missing top-level '{field}'")
    screens = prd.get("screens") or []
    ids = [s.get("id") for s in screens]
    for i, s in enumerate(screens):
        if not s.get("id"):
            errors.append(f"screens[{i}]: missing 'id'")
        if not s.get("name"):
            errors.append(f"screens[{i}] ({s.get('id', '?')}): missing 'name'")
    dupes = {i for i in ids if ids.count(i) > 1 and i}
    if dupes:
        errors.append(f"duplicate screen id(s): {sorted(dupes)}")
    id_set = set(ids)
    for s in screens:
        for a in s.get("actions") or []:
            target = a.get("goes_to")
            if target not in id_set:
                errors.append(
                    f"screen '{s.get('id')}': action '{a.get('label')}' "
                    f"goes_to unknown screen '{target}'"
                )
    if errors:
        raise PRDError("Invalid PRD:\n  - " + "\n  - ".join(errors))


def _screen_html(screen: dict, first: bool) -> str:
    name = html.escape(screen["name"])
    desc = html.escape(screen.get("description", ""))
    elements = "".join(
        f"<li>{html.escape(el)}</li>" for el in screen.get("key_elements", [])
    )
    buttons = "".join(
        f'<button class="action" data-goto="{html.escape(a["goes_to"])}">'
        f'{html.escape(a["label"])}</button>'
        for a in screen.get("actions", [])
    )
    display = "flex" if first else "none"
    return f'''
    <section class="screen" id="screen-{html.escape(screen["id"])}" style="display:{display}">
      <div class="screen-card">
        <div class="screen-label">SCREEN</div>
        <h2>{name}</h2>
        <p class="desc">{desc}</p>
        <ul class="elements">{elements}</ul>
        <div class="actions">{buttons}</div>
      </div>
    </section>'''


def _spec_html(prd: dict) -> str:
    goals = "".join(f"<li>{html.escape(g)}</li>" for g in prd.get("goals", []))
    personas = "".join(
        f"<li><strong>{html.escape(p['name'])}</strong> — {html.escape(p['needs'])}</li>"
        for p in prd.get("personas", [])
    )
    problem = html.escape(prd.get("problem", "").strip())
    return f'''
      <h2>Problem</h2>
      <p>{problem}</p>
      <h2>Goals</h2>
      <ul>{goals}</ul>
      <h2>Personas</h2>
      <ul>{personas}</ul>'''


TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title} — Prototype</title>
<style>
  :root {{ color-scheme: light dark; }}
  body {{ font-family: -apple-system, Segoe UI, Roboto, sans-serif; margin: 0;
          background: #0f1115; color: #e8e8ea; }}
  header {{ padding: 1rem 1.5rem; border-bottom: 1px solid #2a2d34;
            display: flex; justify-content: space-between; align-items: center; }}
  header h1 {{ font-size: 1.1rem; margin: 0; }}
  nav button {{ background: none; border: 1px solid #444; color: #e8e8ea;
                padding: .4rem .8rem; border-radius: 6px; cursor: pointer; margin-left: .5rem; }}
  nav button.active {{ background: #3b82f6; border-color: #3b82f6; }}
  main {{ padding: 2rem; }}
  .screen {{ justify-content: center; }}
  .screen-card {{ background: #1a1d24; border: 1px solid #2a2d34; border-radius: 12px;
                  padding: 2rem; max-width: 640px; width: 100%; }}
  .screen-label {{ font-size: .7rem; letter-spacing: .1em; color: #7c8b9c; }}
  .desc {{ color: #b6bcc4; }}
  .elements {{ background: #11141a; border-radius: 8px; padding: 1rem 1rem 1rem 2rem; }}
  .elements li {{ margin: .3rem 0; }}
  .actions {{ display: flex; gap: .5rem; flex-wrap: wrap; margin-top: 1.5rem; }}
  button.action {{ background: #3b82f6; color: white; border: none; padding: .6rem 1.1rem;
                   border-radius: 8px; cursor: pointer; font-size: .95rem; }}
  button.action:hover {{ background: #2563eb; }}
  #spec {{ display: none; max-width: 640px; }}
  #spec ul {{ padding-left: 1.5rem; }}
  footer {{ padding: 1rem 1.5rem; color: #7c8b9c; font-size: .85rem; }}
</style>
</head>
<body>
<header>
  <h1>{title}</h1>
  <nav>
    <button id="spec-btn" onclick="showSpec()">Spec</button>
    <button id="proto-btn" class="active" onclick="showProto()">Prototype</button>
  </nav>
</header>
<main>
  <div id="spec">{spec}</div>
  {screens}
</main>
<footer>Generated from a PRD by <a href="https://github.com/larkindom/PRDtoPrototype" style="color:#7c8b9c">PRDtoPrototype</a> — no screen here was hand-drawn, all of it came from the PRD's screens/actions graph.</footer>
<script>
  function showSpec() {{
    document.getElementById('spec').style.display = 'block';
    document.querySelectorAll('.screen').forEach(s => s.style.display = 'none');
    document.getElementById('spec-btn').classList.add('active');
    document.getElementById('proto-btn').classList.remove('active');
  }}
  function showProto() {{
    document.getElementById('spec').style.display = 'none';
    document.getElementById('spec-btn').classList.remove('active');
    document.getElementById('proto-btn').classList.add('active');
    goTo('{first_id}');
  }}
  function goTo(id) {{
    document.querySelectorAll('.screen').forEach(s => s.style.display = 'none');
    document.getElementById('screen-' + id).style.display = 'flex';
  }}
  document.querySelectorAll('button.action').forEach(btn => {{
    btn.addEventListener('click', () => goTo(btn.dataset.goto));
  }});
</script>
</body>
</html>
"""


def build_html(prd: dict) -> str:
    screens = prd["screens"]
    screens_html = "".join(
        _screen_html(s, first=(i == 0)) for i, s in enumerate(screens)
    )
    return TEMPLATE.format(
        title=html.escape(prd["title"]),
        spec=_spec_html(prd),
        screens=screens_html,
        first_id=html.escape(screens[0]["id"]),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prd", help="Path to a PRD YAML file")
    parser.add_argument("--out", default="prototype.html", help="Output HTML path")
    args = parser.parse_args()

    try:
        prd = load_prd(args.prd)
    except PRDError as e:
        print(e, file=sys.stderr)
        sys.exit(1)

    out_html = build_html(prd)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(out_html)
    print(f"Wrote {args.out} ({len(prd['screens'])} screens)")


if __name__ == "__main__":
    main()
