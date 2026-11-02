#!/usr/bin/env python3
"""Writes loamz.drawio (three pages: Loamz, Loamz Chat, Loamz Agents) and one SVG per page, from the boxes and arrows below.
Few boxes on purpose: each page should be understood in half a minute. Edit PAGES, run this, open loamz.drawio in draw.io."""
from xml.sax.saxutils import escape

COLORS = {"person": "#dae8fc;strokeColor=#6c8ebf", "engine": "#fff2cc;strokeColor=#d6b656", "store": "#d5e8d4;strokeColor=#82b366",
          "ext": "#f5f5f5;strokeColor=#666666", "id": "#e1d5e7;strokeColor=#9673a6", "plan": "#ffffff;strokeColor=#999999;dashed=1"}
FILL = {"person": ("#dae8fc", "#6c8ebf"), "engine": ("#fff2cc", "#d6b656"), "store": ("#d5e8d4", "#82b366"),
        "ext": ("#f5f5f5", "#666666"), "id": ("#e1d5e7", "#9673a6"), "plan": ("#ffffff", "#999999")}

# id: (label, x, y, w, h, kind)   edge: (from, to, label, dashed)
PAGES = {
    "Loamz": {
        "w": 1000, "h": 520,
        "nodes": {
            "people": ("People\nbrowser · phone", 400, 20, 200, 60, "person"),
            "kc": ("Keycloak: one sign-in for everything\na Keycloak organization is a tenant", 280, 120, 440, 64, "id"),
            "chat": ("Chat\nend-to-end encrypted messenger", 30, 250, 250, 80, "engine"),
            "agents": ("Agents\nthe model and its tools", 375, 250, 250, 80, "engine"),
            "data": ("Data\ngoverned tables and SQL", 720, 250, 250, 80, "engine"),
            "plat": ("Platform: plans, limits, billing", 40, 420, 380, 56, "plan"),
            "reg": ("Registry: one file per product", 580, 420, 380, 56, "plan"),
        },
        "edges": [("people", "kc", "sign in", False), ("chat", "agents", "asks", False), ("agents", "data", "as the person", False),
                  ("plat", "agents", "", True), ("plat", "chat", "", True), ("plat", "data", "", True), ("reg", "agents", "", True), ("reg", "data", "", True)],
        "note": "Data never calls Agents or Chat. Each product is its own repository and its own server.",
    },
    "Loamz Chat": {
        "w": 1000, "h": 520,
        "nodes": {
            "app": ("Browser app\nReact + encrypted core (WASM)\nkeys never leave the device", 30, 40, 250, 90, "person"),
            "kc": ("Keycloak\nsign-in (Google or work email)", 30, 300, 250, 70, "id"),
            "srv": ("chat-server\nrelays ciphertext\nnever reads a message", 390, 40, 240, 90, "engine"),
            "pg": ("Postgres\nevents, who is in which chat", 700, 20, 260, 60, "store"),
            "blobs": ("Encrypted files\nphotos, voice notes", 700, 110, 260, 60, "store"),
            "bridge": ("chat-bridge\none per AI agent\nthe agent is a visible member", 380, 240, 240, 90, "engine"),
            "agents": ("Agents server", 740, 265, 220, 60, "ext"),
            "auth": ("Device authority key\nsigns which devices are real\nback it up", 390, 410, 240, 80, "store"),
        },
        "edges": [("app", "srv", "encrypted", False), ("srv", "pg", "", False), ("srv", "blobs", "", False), ("app", "kc", "sign in", False),
                  ("srv", "kc", "checks token", True), ("srv", "bridge", "the agent's chats", False), ("bridge", "agents", "asks", False)],
        "note": "Only devices can read messages: the server carries them but cannot open them.",
    },
    "Loamz Agents": {
        "w": 1000, "h": 560,
        "nodes": {
            "ui": ("Chat console\n(and Data's Home box)", 40, 40, 220, 70, "person"),
            "api": ("Agents API\nchecks the token and the limits\nper minute · per person · per plan", 330, 30, 300, 90, "engine"),
            "run": ("Run engine\na durable loop:\nthe model thinks, calls a tool, reads the result", 330, 200, 300, 100, "engine"),
            "model": ("Model\nOpenAI · Anthropic · Gemini", 740, 205, 220, 70, "ext"),
            "ask": ("Ask the person first\nfor anything that changes things", 40, 210, 220, 70, "person"),
            "tools": ("Tools\nweb · files · code in a sandbox\nproducts over MCP", 330, 390, 300, 90, "engine"),
            "data": ("Loamz Data\nsees only what that person may see", 740, 390, 220, 80, "ext"),
            "pg": ("Postgres\nthreads · runs · memory · knowledge", 740, 30, 220, 80, "store"),
        },
        "edges": [("ui", "api", "ask", False), ("api", "run", "start a run", False), ("run", "model", "", False), ("run", "tools", "calls", False),
                  ("tools", "data", "as the person", False), ("run", "ask", "waits for yes", True), ("run", "pg", "saves everything", True)],
        "note": "Agents holds no credential for Data: for each call it trades the person's token for one meant only for Data.",
    },
}

def lines(label):
    return label.split("\n")

def drawio(spec, n, name):
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    for k, (label, x, y, w, h, kind) in spec["nodes"].items():
        cells.append(f'<mxCell id="{k}" value="{escape(label).replace(chr(10), "&lt;br&gt;")}" style="rounded=1;arcSize=8;whiteSpace=wrap;html=1;fontSize=12;fillColor={COLORS[kind]};" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    for i, (a, b, label, dashed) in enumerate(spec["edges"]):
        style = "endArrow=classic;html=1;fontSize=11;" + ("dashed=1;strokeColor=#999999;" if dashed else "strokeWidth=2;")
        cells.append(f'<mxCell id="e{i}" value="{escape(label)}" style="{style}" edge="1" parent="1" source="{a}" target="{b}"><mxGeometry relative="1" as="geometry"/></mxCell>')
    cells.append(f'<mxCell id="note" value="{escape(spec["note"])}" style="text;html=1;fontStyle=2;fontSize=12;align=left;" vertex="1" parent="1"><mxGeometry x="40" y="{spec["h"] - 40}" width="{spec["w"] - 80}" height="30" as="geometry"/></mxCell>')
    return f'<diagram id="p{n}" name="{escape(name)}"><mxGraphModel grid="0" pageWidth="{spec["w"]}" pageHeight="{spec["h"]}"><root>{"".join(cells)}</root></mxGraphModel></diagram>'

def edge_point(n, toward):
    _, x, y, w, h, _ = n
    cx, cy = x + w / 2, y + h / 2
    tx, ty = toward
    dx, dy = tx - cx, ty - cy
    s = min((w / 2) / abs(dx) if dx else 1e9, (h / 2) / abs(dy) if dy else 1e9)
    return cx + dx * s, cy + dy * s

def svg(spec, name):
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{spec["w"]}" height="{spec["h"]}" font-family="Helvetica,Arial,sans-serif">',
           '<defs><marker id="a" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto"><path d="M0,0 L10,4 L0,8 z" fill="#444"/></marker></defs>',
           f'<rect width="100%" height="100%" fill="#fff"/><text x="{spec["w"] / 2}" y="16" text-anchor="middle" font-size="14" font-weight="bold">{escape(name)}</text>']
    nodes = spec["nodes"]
    for a, b, label, dashed in spec["edges"]:
        na, nb = nodes[a], nodes[b]
        ca = (na[1] + na[3] / 2, na[2] + na[4] / 2); cb = (nb[1] + nb[3] / 2, nb[2] + nb[4] / 2)
        (x1, y1), (x2, y2) = edge_point(na, cb), edge_point(nb, ca)
        out.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{"#999" if dashed else "#444"}" stroke-width="{1.5 if dashed else 2.5}" {"stroke-dasharray=\"6 4\"" if dashed else ""} marker-end="url(#a)"/>')
        if label:
            out.append(f'<text x="{(x1 + x2) / 2:.0f}" y="{(y1 + y2) / 2 - 5:.0f}" text-anchor="middle" font-size="11" fill="#333" stroke="#fff" stroke-width="4" paint-order="stroke">{escape(label)}</text>')
    for label, x, y, w, h, kind in nodes.values():
        fill, stroke = FILL[kind]
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="1.5" {"stroke-dasharray=\"5 3\"" if kind == "plan" else ""}/>')
        ls = lines(label)
        top = y + h / 2 - (len(ls) - 1) * 8
        for i, l in enumerate(ls):
            out.append(f'<text x="{x + w / 2}" y="{top + i * 16 + 4:.0f}" text-anchor="middle" font-size="{13 if i == 0 else 11}" {"font-weight=\"bold\"" if i == 0 else ""}>{escape(l)}</text>')
    out.append(f'<text x="40" y="{spec["h"] - 18}" font-size="12" font-style="italic" fill="#444">{escape(spec["note"])}</text></svg>')
    return "\n".join(out)

if __name__ == "__main__":
    open("loamz.drawio", "w").write('<mxfile host="app.diagrams.net">' + "".join(drawio(s, i, k) for i, (k, s) in enumerate(PAGES.items())) + "</mxfile>\n")
    for k, s in PAGES.items():
        open(f"{k.lower().replace(' ', '-')}.svg", "w").write(svg(s, k))
    print("wrote loamz.drawio and", len(PAGES), "svg files")
