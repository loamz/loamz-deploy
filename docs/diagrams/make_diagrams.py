#!/usr/bin/env python3
"""Writes loamz-chat-agents.drawio: the Loamz Chat and Loamz Agents pages, in the style of the owner's Loamz Data page.
Edit the ZONES below (they are read from the code, see docs/ARCHITECTURE.md), run this, open the file in draw.io."""
from xml.sax.saxutils import escape

BLUE, YELLOW, PURPLE, GREEN, GREY = "#dae8fc;strokeColor=#6c8ebf", "#fff2cc;strokeColor=#d6b656", "#e1d5e7;strokeColor=#9673a6", "#d5e8d4;strokeColor=#82b366", "#f5f5f5;strokeColor=#666666"
BOX = "rounded=0;whiteSpace=wrap;html=1;fontSize=11;"
ZONE = "rounded=0;whiteSpace=wrap;html=1;fillColor=none;verticalAlign=top;"

PAGES = {
    "Loamz Chat": {
        "title": "Loamz Chat",
        "top": ("Governance", YELLOW, ["Sign-in (Keycloak, chat-auth)", "Device identity + authority (chat-identity)", "Tenants (Keycloak organization)",
                                          "Access gate (approval, founders)", "Agent badge (loamz_kind)", "Rate limits", "Backup (encrypted, B2)", "Legal (privacy, terms)"]),
        "mid": ("Users", BLUE, ["Web app (React + WASM core)", "Android app (planned)", "People + contacts", "Groups and 1:1 chats", "AI agents as members (chat-bridge)", "Agent console (shared UI)"]),
        "left": ("Core", PURPLE, ["chat-core: OpenMLS client (E2EE)", "chat-core-wasm (in the browser)", "chat-server: relay + API", "chat-events: outbox, idempotent consumers", "chat-bridge: one process per agent", "chat-proto: versioned wire types"]),
        "right": ("Storage", GREEN, ["Postgres (chat-store-pg: events, relay state)", "Encrypted blobs (photos, voice, under 10 MB backed up)", "Device vault (keys, in the browser)", "Recovery code + backup file", "Device authority key (back up!)"]),
        "data": "ciphertext only: the server never holds message keys",
    },
    "Loamz Agents": {
        "title": "Loamz Agents",
        "top": ("Governance", YELLOW, ["Token verifier (loamz.server.agents.auth)", "Token exchange broker (RFC 8693)", "Entitlements (per tenant plan)", "Rate limit + daily allowance",
                                          "Approvals (human in the loop)", "GDPR erase", "Admin + health", "Tool registry (products, MCP)"]),
        "mid": ("Agent", BLUE, ["Agent directory (agents, avatars, delegation)", "Conversations (threads, runs, tasks, branches)", "Skills + Marketplace", "Connections (connectors, MCP)",
                                  "People (memory, preferences, usage)", "Messaging (agent chats, feed, push)"]),
        "left": ("Compute", PURPLE, ["Runtime kernel (durable runs, worker)", "Providers (LLM, files, Redis, TTS)", "Toolkit (web, code, MCP, compute)", "Code interpreter (sandbox, no credentials)",
                                      "Data tools (tables, describe, SQL via Loamz Data)", "Automation (schedules, triggers, pipelines)"]),
        "right": ("Storage", GREEN, ["Postgres (loamz_agents: threads, runs, tasks, graph)", "Knowledge (documents, RAG, enrichment: loamz-engine)", "Workspace (files, artifacts, versions)",
                                      "Memory (per person)", "Sealing key (seals stored content)", "File store (local folder)"]),
        "data": "reaches Loamz Data only as the person, by token exchange",
    },
}

def cell(i, value, style, x, y, w, h, parent="1", vertex=True):
    return f'<mxCell id="{i}" value="{escape(value)}" style="{style}" vertex="1" parent="{parent}"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>'

def zone(prefix, x, y, w, label, color, items, cols, cells):
    rows = -(-len(items) // cols)
    h = 50 + rows * 60
    cells.append(cell(f"{prefix}z", "", ZONE, x, y, w, h))
    cells.append(cell(f"{prefix}l", label, f"{BOX}fillColor={color};", x + w / 2 - 50, y - 12, 100, 24))
    bw = (w - 20 * (cols + 1)) / cols
    for n, item in enumerate(items):
        cells.append(cell(f"{prefix}{n}", item, BOX + "fillColor=#ffffff;", x + 20 + (n % cols) * (bw + 20), y + 30 + (n // cols) * 60, bw, 44))
    return h

def page(key, spec, n):
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    W = 1000
    cells.append(cell("outer", "", "rounded=1;arcSize=3;whiteSpace=wrap;html=1;fillColor=none;", 0, 0, W + 40, 900))
    cells.append(cell("title", spec["title"], f"{BOX}fillColor={BLUE};", W / 2 - 40, -12, 120, 26))
    y = 40
    label, color, items = spec["top"]; h1 = zone("t", 20, y, W, label, color, items, 4, cells); y += h1 + 40
    label, color, items = spec["mid"]; h2 = zone("m", 20, y, W, label, color, items, 3, cells); y += h2 + 40
    cw = (W - 40) / 2
    hl = zone("l", 20, y, cw, *spec["left"], 2, cells)
    hr = zone("r", 20 + cw + 40, y, cw, *spec["right"], 2, cells)
    for tgt in ("m",):
        cells.append(f'<mxCell id="e1" style="edgeStyle=orthogonalEdgeStyle;endArrow=classic;html=1;" edge="1" parent="1" source="tz" target="mz"><mxGeometry relative="1" as="geometry"/></mxCell>')
    cells.append(f'<mxCell id="e2" style="edgeStyle=orthogonalEdgeStyle;endArrow=classic;html=1;" edge="1" parent="1" source="mz" target="lz"><mxGeometry relative="1" as="geometry"/></mxCell>')
    cells.append(f'<mxCell id="e3" style="edgeStyle=orthogonalEdgeStyle;endArrow=classic;html=1;" edge="1" parent="1" source="mz" target="rz"><mxGeometry relative="1" as="geometry"/></mxCell>')
    cells.append(cell("note", spec["data"], f"{BOX}fillColor={GREY};fontStyle=2;", 20, y + max(hl, hr) + 20, W, 30))
    return f'<diagram id="p{n}" name="{key}"><mxGraphModel grid="1" gridSize="10" pageWidth="1100" pageHeight="1000"><root>{"".join(cells)}</root></mxGraphModel></diagram>'

out = '<mxfile host="app.diagrams.net">' + "".join(page(k, v, i) for i, (k, v) in enumerate(PAGES.items())) + "</mxfile>\n"
open("loamz-chat-agents.drawio", "w").write(out)
print("wrote loamz-chat-agents.drawio")
