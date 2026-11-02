"""The Loamz Agents page as a scene, not a grid: the agent's loop drawn as a cycle inside the durable run, what feeds it on top, what it
calls on the right, sub-agents on the left, an approval gate on the way to the tools, and state as the foundation. make_diagrams.py
renders it to draw.io and SVG."""

from __future__ import annotations

import math

PURPLE, ORANGE, GREEN, BLUE, YELLOW, GREY = ("#e1d5e7", "#9673a6"), ("#ffe6cc", "#d79b00"), ("#d5e8d4", "#82b366"), ("#dae8fc", "#6c8ebf"), ("#fff2cc", "#d6b656"), ("#f5f5f5", "#666666")
WHITE = ("#ffffff", "#222222")

W, H = 1300, 900
CX, CY, R = 670, 410, 185


def on_ring(deg: float) -> tuple[float, float]:
    a = math.radians(deg)
    return CX + R * math.cos(a), CY + R * math.sin(a)


def node(i, label, x, y, w, h, color=WHITE, kind="rect", dashed=False, bold=False, size=12):
    return {"id": i, "label": label, "x": x, "y": y, "w": w, "h": h, "fill": color[0], "stroke": color[1], "kind": kind, "dashed": dashed, "bold": bold, "size": size}


def chips(prefix, labels, x, y, w, h, cols, gap=10, color=WHITE):
    cw = (w - gap * (cols - 1)) / cols
    return [node(f"{prefix}{n}", t, x + (n % cols) * (cw + gap), y + (n // cols) * (h + gap), cw, h, color, size=11) for n, t in enumerate(labels)]


def scene():
    shapes, edges, rings = [], [], []
    # the durable run: everything the agent does happens inside it
    shapes.append(node("run", "", 380, 110, 580, 600, PURPLE, kind="round", dashed=True))
    shapes.append(node("run_t", "Durable run · every step logged · resumes after a restart", 430, 120, 480, 26, PURPLE, bold=True))
    # the loop
    steps = [("ctx", "Context", -90), ("model", "Model", 0), ("tools", "Tools", 90), ("observe", "Observe", 180)]
    for i, label, deg in steps:
        x, y = on_ring(deg)
        shapes.append(node(i, label, x - 70, y - 26, 140, 52, PURPLE, kind="ellipse", bold=True, size=13))
    shapes.append(node("agent", "Agent\ninstructions · skills", CX - 75, CY - 45, 150, 90, ORANGE, kind="ellipse", bold=True, size=13))
    rings.append((-90, 0)); rings.append((0, 90)); rings.append((90, 180)); rings.append((180, 270))
    # the approval gate sits on the way from the model to the tools
    gx, gy = on_ring(45)
    shapes.append(node("gate", "Approve?", gx - 50, gy - 30, 100, 60, YELLOW, kind="rhombus", bold=True, size=11))
    shapes.append(node("guard", "Guardrails on every step: validation · truncation · tracing", 420, 655, 500, 30, YELLOW, size=11))
    # what feeds the context
    shapes.append(node("ctx_t", "Context sources", 560, 18, 220, 22, GREEN, bold=True, size=11))
    shapes += chips("src", ["User", "History", "Memory", "RAG", "Skills", "Storage", "Data scope"], 350, 50, 640, 34, 7, color=GREEN)
    edges.append(("src3", "ctx", "", False))
    # triggers and edge
    shapes.append(node("trig_t", "Triggers", 30, 230, 170, 24, BLUE, bold=True, size=11))
    shapes += chips("trig", ["Chat console", "Data Home", "Chat bridge", "Schedules"], 30, 262, 170, 34, 1, color=BLUE)
    shapes.append(node("edge", "Edge\nauth · limits · stream", 230, 320, 120, 70, YELLOW, bold=True, size=11))
    edges.append(("trig1", "edge", "", False))
    edges.append(("edge", "observe", "start", False))
    edges.append(("edge", "src0", "who · tenant · roles", True))
    # other agents: one way only, asked like a tool, answered in a conversation of its own
    shapes.append(node("sub_t", "Other agents", 40, 520, 170, 24, ORANGE, bold=True, size=11))
    shapes.append(node("sub1", "Agent B\nown role · tools", 50, 556, 150, 64, ORANGE, kind="ellipse", size=11))
    edges.append(("tools", "sub1", "ask_agent", False))
    # models
    shapes.append(node("mod_t", "Models", 1010, 300, 260, 24, GREY, bold=True, size=11))
    shapes += chips("mod", ["OpenAI", "OpenAI-compatible", "Anthropic", "Gemini"], 1010, 332, 260, 34, 2)
    edges.append(("model", "mod0", "", False))
    # tools
    shapes.append(node("tool_t", "Tools", 1010, 470, 260, 24, ORANGE, bold=True, size=11))
    shapes += chips("tool", ["Web", "Files", "Code sandbox", "MCP", "Connectors", "Data SQL"], 1010, 502, 260, 34, 2, color=ORANGE)
    edges.append(("tools", "tool4", "per-call token", False))
    shapes.append(node("data", "Loamz Data\nas the person", 1130, 660, 150, 54, GREY, bold=True, size=11))
    edges.append(("tool5", "data", "", True))
    # state: the foundation
    shapes.append(node("state_t", "State", 30, 770, 90, 70, GREEN, bold=True, size=13))
    shapes += chips("st", ["Postgres", "pgvector", "Files", "Redis", "Sealed at rest"], 130, 788, 1140, 34, 5, color=GREEN)
    edges.append(("run", "st2", "append", False))
    return shapes, edges, rings


def _clip(sh, toward):
    cx, cy = sh["x"] + sh["w"] / 2, sh["y"] + sh["h"] / 2
    dx, dy = toward[0] - cx, toward[1] - cy
    if not dx and not dy:
        return cx, cy
    if sh["kind"] in ("ellipse", "rhombus"):
        a, b = sh["w"] / 2, sh["h"] / 2
        t = 1 / math.sqrt((dx / a) ** 2 + (dy / b) ** 2) if sh["kind"] == "ellipse" else 1 / (abs(dx) / a + abs(dy) / b)
        return cx + dx * t, cy + dy * t
    t = min((sh["w"] / 2) / abs(dx) if dx else 1e9, (sh["h"] / 2) / abs(dy) if dy else 1e9)
    return cx + dx * t, cy + dy * t


def _center(sh):
    return sh["x"] + sh["w"] / 2, sh["y"] + sh["h"] / 2


def svg(title, make=None):
    from xml.sax.saxutils import escape
    shapes, edges, rings = (make or scene)()
    by = {s["id"]: s for s in shapes}
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="Helvetica,Arial,sans-serif">',
           '<defs><marker id="a" markerUnits="userSpaceOnUse" markerWidth="12" markerHeight="10" refX="11" refY="5" orient="auto"><path d="M0,0 L12,5 L0,10 z" fill="#444"/></marker>'
           '<marker id="p" markerUnits="userSpaceOnUse" markerWidth="16" markerHeight="12" refX="14" refY="6" orient="auto"><path d="M0,0 L16,6 L0,12 z" fill="#9673a6"/></marker></defs>',
           f'<rect width="100%" height="100%" fill="#fff"/><text x="{W / 2}" y="{H - 12}" text-anchor="middle" font-size="12" font-style="italic" fill="#444">{escape(title)}</text>']

    def draw(sh):
        dash = ' stroke-dasharray="7 4"' if sh["dashed"] else ""
        x, y, w, h = sh["x"], sh["y"], sh["w"], sh["h"]
        if sh["kind"] == "ellipse":
            out.append(f'<ellipse cx="{x + w / 2}" cy="{y + h / 2}" rx="{w / 2}" ry="{h / 2}" fill="{sh["fill"]}" stroke="{sh["stroke"]}" stroke-width="1.5"{dash}/>')
        elif sh["kind"] == "rhombus":
            out.append(f'<polygon points="{x + w / 2},{y} {x + w},{y + h / 2} {x + w / 2},{y + h} {x},{y + h / 2}" fill="{sh["fill"]}" stroke="{sh["stroke"]}" stroke-width="1.5"/>')
        else:
            rx = 24 if sh["kind"] == "round" else 4
            fill = "#fbf8fc" if sh["kind"] == "round" else sh["fill"]
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{sh["stroke"]}" stroke-width="1.5"{dash}/>')
        lines = sh["label"].split("\n")
        top = y + h / 2 - (len(lines) - 1) * 8 + 4
        for n, line in enumerate(lines):
            weight = ' font-weight="bold"' if sh["bold"] and n == 0 else ""
            out.append(f'<text x="{x + w / 2}" y="{top + n * 16}" text-anchor="middle" font-size="{sh["size"] if n == 0 else 11}"{weight}>{escape(line)}</text>')

    for sh in shapes:
        if sh["kind"] == "round":
            draw(sh)
    for a, b in rings:  # the loop: clockwise arcs between the four steps
        a1, b1 = math.radians(a + 22), math.radians(b - 22)
        x1, y1 = CX + R * math.cos(a1), CY + R * math.sin(a1)
        x2, y2 = CX + R * math.cos(b1), CY + R * math.sin(b1)
        out.append(f'<path d="M{x1:.0f},{y1:.0f} A{R},{R} 0 0 1 {x2:.0f},{y2:.0f}" fill="none" stroke="#9673a6" stroke-width="3" marker-end="url(#p)"/>')
    for a, b, label, dashed in edges:
        sa, sb = by[a], by[b]
        (x1, y1), (x2, y2) = _clip(sa, _center(sb)), _clip(sb, _center(sa))
        if sa["kind"] == "round":
            x1, y1 = x2, sa["y"] + sa["h"]
        out.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{"#888" if dashed else "#333"}" stroke-width="{1.5 if dashed else 2}"{" stroke-dasharray=\"6 4\"" if dashed else ""} marker-end="url(#a)"/>')
        if label:
            out.append(f'<text x="{(x1 + x2) / 2:.0f}" y="{(y1 + y2) / 2 - 6:.0f}" text-anchor="middle" font-size="11" stroke="#fff" stroke-width="5" paint-order="stroke">{escape(label)}</text>')
    for sh in shapes:
        if sh["kind"] != "round":
            draw(sh)
    out.append("</svg>")
    return "\n".join(out)


def drawio(title, n, name="Loamz Agents", make=None):
    from xml.sax.saxutils import escape
    shapes, edges, rings = (make or scene)()
    kinds = {"rect": "rounded=1;arcSize=10;", "round": "rounded=1;arcSize=5;", "ellipse": "ellipse;", "rhombus": "rhombus;"}
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    for sh in shapes:
        style = (kinds[sh["kind"]] + f'whiteSpace=wrap;html=1;fillColor={sh["fill"]};strokeColor={sh["stroke"]};fontSize={sh["size"]};'
                 + ("dashed=1;" if sh["dashed"] else "") + ("fontStyle=1;" if sh["bold"] else "") + ("verticalAlign=top;" if sh["kind"] == "round" else ""))
        value = escape(sh["label"], {'"': "&quot;"}).replace("\n", "&lt;br&gt;")
        cells.append(f'<mxCell id="{sh["id"]}" value="{value}" style="{style}" vertex="1" parent="1"><mxGeometry x="{sh["x"]:.0f}" y="{sh["y"]:.0f}" width="{sh["w"]:.0f}" height="{sh["h"]:.0f}" as="geometry"/></mxCell>')
    order = ["ctx", "model", "tools", "observe", "ctx"]
    for k in range(4 if rings else 0):
        cells.append(f'<mxCell id="ring{k}" style="curved=1;endArrow=classic;html=1;strokeColor=#9673a6;strokeWidth=3;" edge="1" parent="1" source="{order[k]}" target="{order[k + 1]}"><mxGeometry relative="1" as="geometry"/></mxCell>')
    for k, (a, b, label, dashed) in enumerate(edges):
        style = "endArrow=classic;html=1;fontSize=11;" + ("dashed=1;strokeColor=#888888;" if dashed else "strokeWidth=2;")
        cells.append(f'<mxCell id="e{k}" value="{escape(label, {chr(34): '&quot;'})}" style="{style}" edge="1" parent="1" source="{a}" target="{b}"><mxGeometry relative="1" as="geometry"/></mxCell>')
    cells.append(f'<mxCell id="note" value="{escape(title)}" style="text;html=1;fontStyle=2;fontSize=12;" vertex="1" parent="1"><mxGeometry x="200" y="{H - 30}" width="900" height="24" as="geometry"/></mxCell>')
    return f'<diagram id="p{n}" name="{name}"><mxGraphModel grid="0" pageWidth="{W}" pageHeight="{H}"><root>{"".join(cells)}</root></mxGraphModel></diagram>'
