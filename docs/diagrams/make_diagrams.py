#!/usr/bin/env python3
"""Writes loamz.drawio (pages: Loamz, Loamz Chat, Loamz Agents) and one SVG per page, in the style of the owner's Loamz Data diagram:
an outer container, labelled groups of the product's main parts, and arrows between groups. Edit PAGES (the parts were read from the
code: crates and routes for Chat, features and runtime for Agents), run this, open loamz.drawio in draw.io."""
from xml.sax.saxutils import escape

COLOR = {"blue": ("#dae8fc", "#6c8ebf"), "yellow": ("#fff2cc", "#d6b656"), "purple": ("#e1d5e7", "#9673a6"), "green": ("#d5e8d4", "#82b366"),
         "grey": ("#f5f5f5", "#666666"), "orange": ("#ffe6cc", "#d79b00")}

# group: (label, color, x, y, w, cols, [parts]); height follows from the parts. Edge: (from, to, label, dashed)
PAGES = {
    "Loamz": {
        "w": 1100, "h": 800,
        "groups": {
            "users": ("Users", "blue", 470, 70, 160, 1, ["Browser · phone"]),
            "kc": ("Keycloak sign-in", "yellow", 320, 200, 460, 2, ["Google · work sign-in", "Organization (tenant)"]),
            "chat": ("Loamz Chat", "purple", 40, 370, 300, 1, ["End-to-end encrypted messenger", "Integrated Agents UI", "Chat agents"]),
            "agents": ("Loamz Agents", "purple", 400, 370, 300, 1, ["Models", "Tools", "Context management"]),
            "data": ("Loamz Data", "purple", 760, 370, 300, 1, ["Governance on tables, volumes, blobs", "SQL jobs, Editor", "Pipelines, Serving (planned)", "Compute"]),
            "plat": ("Loamz Platform", "green", 400, 650, 300, 2, ["Plans and limits", "Billing"]),
        },
        "edges": [("users", "kc", "", False), ("kc", "chat", "", False), ("kc", "agents", "", False), ("kc", "data", "", False),
                  ("chat", "agents", "", False), ("agents", "data", "", False), ("plat", "agents", "", False), ("plat", "data", "", False)],
        "note": "Data never calls Agents or Chat. Platform sets plans for Agents and Data; Chat has no per-tenant plans yet.",
    },
    "Loamz Chat": {
        "w": 1100, "h": 760,
        "groups": {
            "you": ("You", "blue", 400, 60, 300, 1, ["Sign in with Google or your work email"]),
            "talk": ("Talk", "purple", 40, 220, 300, 1, ["Chats with one person or a group", "Photos, voice notes, files", "Your AI agents join like people"]),
            "private": ("Private by design", "green", 400, 220, 300, 1, ["Only your devices can read messages", "Loamz carries them but cannot open them", "Your keys stay on your phone"]),
            "control": ("In your control", "yellow", 760, 220, 300, 1, ["Block and report", "Export or delete your data", "Backups only you can open"]),
            "where": ("Where", "orange", 400, 500, 300, 1, ["Web app today", "Android app (planned)"]),
        },
        "edges": [("you", "talk", "", False), ("you", "private", "", False), ("you", "control", "", False), ("private", "where", "", True)],
        "note": "A messenger where even Loamz cannot read your messages, and your AI agents are members of your chats.",
    },
    "Loamz Agents": {
        "w": 1290, "h": 1180,
        "groups": {
            "entry": ("Entry points", "blue", 40, 60, 340, 1, ["Chat console · Data Home box", "Chat bridge (agent as a chat member)", "Schedules · triggers · pipelines", "REST /api/v1 + SSE event stream"]),
            "api": ("Edge", "yellow", 470, 60, 340, 1, ["Token verify (Keycloak, RS256)", "Rate limit · daily allowance · plan", "Admission: tenant, agent, abilities"]),
            "run": ("Durable run", "orange", 900, 60, 350, 1, ["Every step appended to a run log", "Resumes after a crash or restart", "Cancel · reconnect · replay to SSE"]),
            "ctx": ("Context assembly", "green", 40, 340, 340, 1, ["System prompt + agent instructions", "Thread history, compacted by summary", "Long-term memory (per person)", "RAG over documents (pgvector)", "Skills, loaded on demand (use_skill)", "Data scope: workspace, catalogs"]),
            "loop": ("How an agent works", "purple", 470, 340, 340, 1, ["1  build context", "2  call the model", "3  run the tool calls", "4  append results, repeat", "Stop: final answer · max 30 steps", "Sub-agents: spawn · hand off · delegate"]),
            "tools": ("Tools", "orange", 900, 340, 350, 1, ["Built-in: web search, read page, images", "Files and workspace (versioned)", "Code interpreter (nsjail / k8s sandbox)", "Data: tables · describe · SQL", "MCP: operator servers + registry products", "OAuth connectors (Notion, Linear…)"]),
            "models": ("Models", "grey", 40, 760, 340, 1, ["Providers: OpenAI · Anthropic · Gemini", "Groq · OpenRouter · OpenAI-compatible", "Model per agent, retry, response cache"]),
            "guard": ("Guardrails (middleware)", "yellow", 470, 760, 340, 1, ["Risky tool → pause for human approval", "Guardrails · schema validation", "Truncate oversized content and history", "Audit log · OpenTelemetry · evals"]),
            "state": ("State", "green", 900, 760, 350, 1, ["Postgres: threads, run log, tasks, graph", "Memory + vectors (pgvector)", "File store · workspace snapshots", "Redis event bus (optional)", "Sealed at rest (sealing key)"]),
        },
        "edges": [("entry", "api", "", False), ("api", "run", "", False), ("run", "loop", "drives", False), ("ctx", "loop", "prompt", False),
                  ("loop", "tools", "tool calls", False), ("loop", "models", "LLM", False), ("guard", "loop", "wraps", True), ("loop", "state", "append", False)],
        "note": "Credentials never reach the model or the sandbox: Data and product tools get a per-call token exchanged for the person (RFC 8693); code reaches Data through a host-owned socket.",
    },
}

# plain look: white boxes and black lines, like the owner's own diagram
COLOR = {k: ("#ffffff", "#222222") for k in COLOR}
HEAD, ROW, GAP = 30, 40, 14

def chip(label):
    return max(160, len(label) * 7 + 24)

def layout(g):
    label, color, x, y, w, cols, parts = g
    rows = -(-len(parts) // cols)
    h = HEAD + rows * (ROW + GAP) + 6
    bw = (w - GAP * (cols + 1)) / cols
    boxes = [(p, x + GAP + (i % cols) * (bw + GAP), y + HEAD + (i // cols) * (ROW + GAP), bw, ROW) for i, p in enumerate(parts)]
    return h, boxes

def rect(g, h):
    return g[2], g[3], g[4], h

def clip(r, toward):
    x, y, w, h = r
    cx, cy = x + w / 2, y + h / 2
    dx, dy = toward[0] - cx, toward[1] - cy
    s = min((w / 2) / abs(dx) if dx else 1e9, (h / 2) / abs(dy) if dy else 1e9)
    return cx + dx * s, cy + dy * s

def geometry(spec):
    return {k: (layout(g)) for k, g in spec["groups"].items()}

def svg(spec, name):
    geo = geometry(spec)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{spec["w"]}" height="{spec["h"]}" font-family="Helvetica,Arial,sans-serif">',
           '<defs><marker id="a" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto"><path d="M0,0 L10,4 L0,8 z" fill="#444"/></marker></defs>',
           f'<rect width="100%" height="100%" fill="#fff"/><rect x="8" y="22" width="{spec["w"] - 16}" height="{spec["h"] - 70}" rx="24" fill="none" stroke="#222" stroke-width="1.5"/>',
           f'<rect x="{spec["w"] / 2 - 70}" y="10" width="140" height="26" fill="{COLOR["blue"][0]}" stroke="{COLOR["blue"][1]}"/><text x="{spec["w"] / 2}" y="28" text-anchor="middle" font-size="13">{escape(name)}</text>']
    rects = {k: rect(spec["groups"][k], geo[k][0]) for k in geo}
    for a, b, label, dashed in spec["edges"]:
        ra, rb = rects[a], rects[b]
        ca = (ra[0] + ra[2] / 2, ra[1] + ra[3] / 2); cb = (rb[0] + rb[2] / 2, rb[1] + rb[3] / 2)
        (x1, y1), (x2, y2) = clip(ra, cb), clip(rb, ca)
        out.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{"#888" if dashed else "#333"}" stroke-width="{1.5 if dashed else 2.5}" {"stroke-dasharray=\"6 4\"" if dashed else ""} marker-end="url(#a)"/>')
        if label:
            out.append(f'<text x="{(x1 + x2) / 2:.0f}" y="{(y1 + y2) / 2 - 6:.0f}" text-anchor="middle" font-size="11" stroke="#fff" stroke-width="5" paint-order="stroke">{escape(label)}</text>')
    for k, g in spec["groups"].items():
        h, boxes = geo[k]
        label, color, x, y, w, _, _ = g
        fill, stroke = COLOR[color]
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff" stroke="#222"/>')
        out.append(f'<rect x="{x + w / 2 - chip(label) / 2}" y="{y + 4}" width="{chip(label)}" height="24" fill="{fill}" stroke="{stroke}"/><text x="{x + w / 2}" y="{y + 21}" text-anchor="middle" font-size="12">{escape(label)}</text>')
        for p, bx, by, bw, bh in boxes:
            out.append(f'<rect x="{bx:.0f}" y="{by:.0f}" width="{bw:.0f}" height="{bh}" fill="#fff" stroke="#222" {"stroke-dasharray=\"5 3\"" if "(planned)" in p else ""}/><text x="{bx + bw / 2:.0f}" y="{by + bh / 2 + 4:.0f}" text-anchor="middle" font-size="11">{escape(p)}</text>')
    if spec.get("note"):
        out.append(f'<text x="30" y="{spec["h"] - 24}" font-size="12" font-style="italic" fill="#444">{escape(spec["note"])}</text>')
    out.append("</svg>")
    return "\n".join(out)

def drawio(spec, n, name):
    geo = geometry(spec)
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>',
             f'<mxCell id="outer" value="" style="rounded=1;arcSize=3;fillColor=none;" vertex="1" parent="1"><mxGeometry x="8" y="22" width="{spec["w"] - 16}" height="{spec["h"] - 70}" as="geometry"/></mxCell>',
             f'<mxCell id="title" value="{escape(name)}" style="whiteSpace=wrap;html=1;fillColor={COLOR["blue"][0]};strokeColor={COLOR["blue"][1]};" vertex="1" parent="1"><mxGeometry x="{spec["w"] / 2 - 70}" y="10" width="140" height="26" as="geometry"/></mxCell>']
    for k, g in spec["groups"].items():
        h, boxes = geo[k]
        label, color, x, y, w, _, _ = g
        fill, stroke = COLOR[color]
        cells.append(f'<mxCell id="{k}" value="" style="fillColor=#ffffff;" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        cells.append(f'<mxCell id="{k}_l" value="{escape(label)}" style="whiteSpace=wrap;html=1;fontSize=12;fillColor={fill};strokeColor={stroke};" vertex="1" parent="1"><mxGeometry x="{x + w / 2 - chip(label) / 2}" y="{y + 4}" width="{chip(label)}" height="24" as="geometry"/></mxCell>')
        for i, (p, bx, by, bw, bh) in enumerate(boxes):
            cells.append(f'<mxCell id="{k}_{i}" value="{escape(p)}" style="whiteSpace=wrap;html=1;fontSize=11;{"dashed=1;" if "(planned)" in p else ""}" vertex="1" parent="1"><mxGeometry x="{bx:.0f}" y="{by:.0f}" width="{bw:.0f}" height="{bh}" as="geometry"/></mxCell>')
    for i, (a, b, label, dashed) in enumerate(spec["edges"]):
        style = "endArrow=classic;html=1;fontSize=11;" + ("dashed=1;strokeColor=#888888;" if dashed else "strokeWidth=2;")
        cells.append(f'<mxCell id="e{i}" value="{escape(label)}" style="{style}" edge="1" parent="1" source="{a}" target="{b}"><mxGeometry relative="1" as="geometry"/></mxCell>')
    if spec.get("note"):
        cells.append(f'<mxCell id="note" value="{escape(spec["note"])}" style="text;html=1;fontStyle=2;fontSize=12;align=left;" vertex="1" parent="1"><mxGeometry x="30" y="{spec["h"] - 40}" width="{spec["w"] - 60}" height="30" as="geometry"/></mxCell>')
    return f'<diagram id="p{n}" name="{escape(name)}"><mxGraphModel grid="0" pageWidth="{spec["w"]}" pageHeight="{spec["h"]}"><root>{"".join(cells)}</root></mxGraphModel></diagram>'

if __name__ == "__main__":
    open("loamz.drawio", "w").write('<mxfile host="app.diagrams.net">' + "".join(drawio(s, i, k) for i, (k, s) in enumerate(PAGES.items())) + "</mxfile>\n")
    for k, s in PAGES.items():
        open(f"{k.lower().replace(' ', '-')}.svg", "w").write(svg(s, k))
    print("wrote loamz.drawio and", len(PAGES), "svg files")
