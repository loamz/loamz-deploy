"""The Loamz Chat page as a scene: a message leaves one device encrypted, the server orders and stores ciphertext and only signals
"something changed", the other devices fetch and decrypt. An agent is just another device. Rendered by make_diagrams.py."""

from __future__ import annotations

from agents_scene import BLUE, GREEN, GREY, ORANGE, PURPLE, YELLOW, chips, node


def scene():
    shapes, edges = [], []
    # end to end: the keys exist only on devices
    shapes.append(node("e2e", "End-to-end encrypted (MLS): only devices hold the keys", 340, 20, 620, 30, GREEN, bold=True, size=12))
    # Ana's device
    shapes.append(node("ana", "", 30, 120, 250, 300, BLUE, kind="round"))
    shapes.append(node("ana_t", "Ana's device", 55, 132, 200, 26, BLUE, bold=True))
    shapes += chips("ana", ["Encrypted core (OpenMLS, WASM)", "Device vault: keys", "Certificate (from the authority)", "Web app · Android (planned)"], 45, 172, 220, 40, 1, color=BLUE)
    # Bo's devices
    shapes.append(node("bo", "", 1020, 120, 250, 220, BLUE, kind="round"))
    shapes.append(node("bo_t", "Bo's devices", 1045, 132, 200, 26, BLUE, bold=True))
    shapes += chips("bo", ["Phone", "Laptop", "Each fetches and decrypts"], 1035, 172, 220, 40, 1, color=BLUE)
    # the server: carries and orders ciphertext, never reads it
    shapes.append(node("srv", "", 340, 90, 620, 470, PURPLE, kind="round", dashed=True))
    shapes.append(node("srv_t", "chat-server · sees ciphertext only", 450, 100, 400, 26, PURPLE, bold=True))
    shapes += chips("in", ["Auth (Keycloak token)", "Access gate", "Devices + certificates", "Welcomes: join a group"], 360, 145, 580, 40, 2, color=YELLOW)
    shapes.append(node("relay", "Relay\nordered log per conversation", 470, 255, 360, 70, PURPLE, kind="ellipse", bold=True, size=13))
    shapes += chips("out", ["Live signal: \"chat X changed\"", "Encrypted files", "Push notifications", "Blocks · reports · limits"], 360, 365, 580, 40, 2, color=PURPLE)
    shapes.append(node("auth", "Authority key\nsigns device certificates", 520, 482, 260, 54, ORANGE, bold=True, size=11))
    edges.append(("ana1", "relay", "ciphertext", False))
    edges.append(("relay", "bo1", "signal → fetch", False))
    # sign-in
    shapes.append(node("kc", "Keycloak\nGoogle · work email", 40, 30, 220, 56, YELLOW, bold=True, size=12))
    edges.append(("kc", "in0", "token", True))
    # an agent is just another device
    shapes.append(node("bridge", "Agent's device (chat-bridge)\nown keys · certificate says agent\nanswers when @mentioned", 1005, 360, 280, 90, ORANGE, kind="ellipse", bold=True, size=11))
    shapes.append(node("agents", "Loamz Agents", 1070, 490, 150, 40, GREY, bold=True, size=12))
    edges.append(("relay", "bridge", "", False))
    edges.append(("bridge", "agents", "asks", False))
    # state
    shapes.append(node("state_t", "State", 30, 690, 90, 70, GREEN, bold=True, size=13))
    shapes += chips("st", ["Postgres: log, rosters, accounts", "Event outbox", "Encrypted blobs", "Backups: encrypted, off machine"], 130, 708, 1140, 34, 4, color=GREEN)
    edges.append(("srv", "st1", "", False))
    return shapes, edges, []
