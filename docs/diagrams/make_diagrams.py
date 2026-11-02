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
        "w": 1180, "h": 800,
        "groups": {
            "people": ("People", "blue", 460, 50, 260, 1, ["Browser · phone · agents' chat bridges"]),
            "kc": ("Keycloak: one sign-in", "yellow", 270, 190, 640, 3, ["Google and work sign-in", "Organization = tenant", "One audience per product"]),
            "chat": ("Chat", "purple", 40, 360, 300, 1, ["End-to-end encrypted messenger", "Web app · Android (planned)", "AI agents join as members"]),
            "agents": ("Agents", "purple", 440, 360, 300, 1, ["Agent runs: the model and its tools", "Agent directory · skills · memory", "Console UI inside Chat"]),
            "data": ("Data", "purple", 840, 360, 300, 1, ["Governed tables on Iceberg and R2", "SQL, jobs, catalog, grants, audit", "Works with no other product"]),
            "ctl": ("Run the family", "green", 320, 590, 540, 2, ["Registry: one file per product", "Platform: plans, limits, billing", "Deploy: one machine, Ansible, backups", "Product role + Keycloak reconciler"]),
        },
        "edges": [("people", "kc", "sign in", False), ("kc", "chat", "", True), ("kc", "agents", "", True), ("kc", "data", "", True),
                  ("chat", "agents", "asks", False), ("agents", "data", "as person", False), ("ctl", "agents", "", True), ("ctl", "data", "", True)],
    },
    "Loamz Chat": {
        "w": 1180, "h": 700,
        "groups": {
            "clients": ("Clients", "blue", 30, 40, 320, 1, ["Web app (React)", "Android app (planned)", "Encrypted core (OpenMLS, in the browser)", "Device vault (keys stay on the device)"]),
            "access": ("Accounts and access", "yellow", 30, 400, 320, 1, ["Sign-in (Keycloak: Google, work)", "Access gate (approval, founders)", "Consent and contacts", "Blocks and reports", "Export and erase my data"]),
            "devices": ("Devices and keys", "orange", 400, 40, 360, 1, ["Device registry", "Authority: certifies each device", "Key welcomes (joining a group)", "Roster of a conversation"]),
            "server": ("chat-server (the relay)", "purple", 400, 330, 360, 1, ["Conversations (accept, leave)", "Live stream: delivery to devices", "Files: encrypted blobs", "Push notifications", "Limits and storage quota"]),
            "agents": ("AI agents", "blue", 810, 40, 340, 1, ["Agent bridge: one per agent", "A visible, removable member", "Asks the Agents server"]),
            "store": ("Storage", "green", 810, 330, 340, 1, ["Postgres (events, rosters, accounts)", "Encrypted blobs (photos, voice)", "Event outbox (reliable delivery)", "Backups: encrypted, B2 + Oracle archive"]),
        },
        "edges": [("clients", "server", "ciphertext only", False), ("clients", "access", "sign in", False), ("devices", "server", "who may join", False),
                  ("server", "store", "", False), ("server", "agents", "the agent's chats", False), ("access", "server", "token", True), ("clients", "devices", "register", True)],
        "note": "Only devices can read messages: the server carries them but cannot open them. Back up the Authority key and the encryption key of the backups.",
    },
    "Loamz Agents": {
        "w": 1240, "h": 980,
        "groups": {
            "callers": ("Callers", "blue", 30, 40, 280, 1, ["Chat console", "Data's Home box", "Chat bridge (agents in chats)", "Solutions (over MCP)"]),
            "front": ("Front door", "yellow", 360, 40, 340, 1, ["Token verifier", "Rate limit and daily allowance", "Entitlements (tenant plan)", "Admin · health · GDPR erase"]),
            "mine": ("The person's things", "blue", 750, 40, 460, 2, ["Agent directory", "Conversations (threads, runs)", "Skills and marketplace", "Connections (OAuth, MCP)", "Memory and preferences", "Agent chats · feed · push"]),
            "engine": ("Run engine", "purple", 360, 330, 340, 1, ["Agent loop (durable, resumable)", "Approvals: ask before risky acts", "Context and safety", "Model providers", "Automation: schedules, triggers"]),
            "tools": ("Tools", "orange", 30, 330, 280, 1, ["Web and pages", "Files and workspace", "Code in a sandbox", "Data tools (tables, SQL)", "Product tools (registry, MCP)"]),
            "know": ("Knowledge", "green", 750, 330, 460, 2, ["Documents and retrieval", "Enrichment", "Workspace versions", "Artifacts"]),
            "store": ("Storage", "green", 360, 690, 340, 1, ["Postgres (threads, runs, graph)", "File store", "Sealing key (seals content)", "Redis (optional)"]),
            "out": ("Outside", "grey", 30, 690, 280, 1, ["Model vendors (OpenAI, Anthropic…)", "Loamz Data (as the person)", "MCP products"]),
        },
        "edges": [("callers", "front", "", False), ("front", "engine", "start a run", False), ("front", "mine", "", False), ("engine", "tools", "calls", False),
                  ("tools", "out", "token exchange", False), ("engine", "out", "", True), ("engine", "store", "saves", False), ("mine", "store", "", True),
                  ("tools", "know", "", True), ("know", "store", "", True)],
        "note": "Agents holds no credential for Data: for each call it trades the person's token for one meant only for Data.",
    },
}

HEAD, ROW, GAP = 36, 34, 10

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
        out.append(f'<rect x="{x + w / 2 - 80}" y="{y + 4}" width="160" height="24" fill="{fill}" stroke="{stroke}"/><text x="{x + w / 2}" y="{y + 21}" text-anchor="middle" font-size="12">{escape(label)}</text>')
        for p, bx, by, bw, bh in boxes:
            out.append(f'<rect x="{bx:.0f}" y="{by:.0f}" width="{bw:.0f}" height="{bh}" fill="#fff" stroke="#222"/><text x="{bx + bw / 2:.0f}" y="{by + bh / 2 + 4:.0f}" text-anchor="middle" font-size="11">{escape(p)}</text>')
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
        cells.append(f'<mxCell id="{k}_l" value="{escape(label)}" style="whiteSpace=wrap;html=1;fontSize=12;fillColor={fill};strokeColor={stroke};" vertex="1" parent="1"><mxGeometry x="{x + w / 2 - 80}" y="{y + 4}" width="160" height="24" as="geometry"/></mxCell>')
        for i, (p, bx, by, bw, bh) in enumerate(boxes):
            cells.append(f'<mxCell id="{k}_{i}" value="{escape(p)}" style="whiteSpace=wrap;html=1;fontSize=11;" vertex="1" parent="1"><mxGeometry x="{bx:.0f}" y="{by:.0f}" width="{bw:.0f}" height="{bh}" as="geometry"/></mxCell>')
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
