"""
generate_diagrams.py
Generates 5 ultra-crisp, dark futuristic technical diagrams for the H-BRIDGE presentation:
1. diagram_identity_gap.png: The User-Device Identity Gap
2. diagram_three_tier_architecture.png: H-BRIDGE High-Level Architecture
3. diagram_fusion_vector.png: The 31-Dimensional Fused Feature Space
4. diagram_dual_gate_workflow.png: Dual-Gate Verification Workflow
5. diagram_adaptive_governance.png: Adaptive EWMA Profile Governance & Anti-Poisoning
"""

import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
from pathlib import Path

OUT_DIR = Path("D:/College/Semester 7/Graduation project/presentation_assets")
OUT_DIR.mkdir(parents=True, exist_ok=True)

# Theme Palette
BG_COLOR = "#070B14"
CARD_BG = "#0B132B"
CARD_BORDER = "#1E293B"
CYAN = "#00F0FF"
VIOLET = "#8B5CF6"
EMERALD = "#10B981"
CORAL = "#EF4444"
AMBER = "#F59E0B"
TEXT_WHITE = "#FFFFFF"
TEXT_LIGHT = "#E2E8F0"
TEXT_MUTED = "#94A3B8"

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["Segoe UI", "DejaVu Sans", "Arial"]

# -----------------------------------------------------------------------------
# 1. Diagram: The User-Device Identity Gap
# -----------------------------------------------------------------------------
def make_identity_gap():
    fig, ax = plt.subplots(figsize=(10, 5.5), facecolor=BG_COLOR)
    ax.set_facecolor(BG_COLOR)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.5)
    ax.axis("off")

    # Title Banner
    ax.text(5, 5.0, "THE USER-DEVICE IDENTITY GAP IN FINANCIAL CYBERSECURITY",
            color=CYAN, fontsize=13, fontweight="bold", ha="center")
    ax.text(5, 4.65, "Traditional authentication verifies credentials, ignoring the disconnect between human and machine",
            color=TEXT_MUTED, fontsize=9, ha="center")

    # 3 Nodes (Triangle)
    # Node 1: Credentials (Top Left)
    # Node 2: Authorized Device (Top Right)
    # Node 3: Legitimate Human (Bottom Center)
    nodes = [
        {"x": 1.5, "y": 2.2, "w": 2.6, "h": 1.6, "title": "KNOWLEDGE / POSSESSION", "sub": "Passwords, OTPs, Session Cookies", "badge": "VULNERABLE", "badge_col": CORAL, "border": CORAL},
        {"x": 5.9, "y": 2.2, "w": 2.6, "h": 1.6, "title": "DEVICE IDENTITY (BDS)", "sub": "Hardware Silicon DNA & OS State", "badge": "GATE 1 & BDS", "badge_col": CYAN, "border": CYAN},
        {"x": 3.7, "y": 0.3, "w": 2.6, "h": 1.5, "title": "HUMAN BIOMETRICS (BHS)", "sub": "Neuromuscular Typing & Mouse Rhythm", "badge": "GATE 2 & BHS", "badge_col": VIOLET, "border": VIOLET},
    ]

    for n in nodes:
        rect = patches.FancyBboxPatch((n["x"], n["y"]), n["w"], n["h"], boxstyle="round,pad=0.1,rounding_size=0.15",
                                      facecolor=CARD_BG, edgecolor=n["border"], linewidth=1.8)
        ax.add_patch(rect)
        ax.text(n["x"] + n["w"]/2, n["y"] + n["h"] - 0.35, n["title"], color=TEXT_WHITE, fontsize=9.5, fontweight="bold", ha="center")
        ax.text(n["x"] + n["w"]/2, n["y"] + n["h"] - 0.75, n["sub"], color=TEXT_MUTED, fontsize=8, ha="center", wrap=True)
        # Badge
        badge = patches.FancyBboxPatch((n["x"] + n["w"]/2 - 0.7, n["y"] + 0.18), 1.4, 0.32,
                                       boxstyle="round,pad=0.04,rounding_size=0.08", facecolor=n["badge_col"], edgecolor="none")
        ax.add_patch(badge)
        ax.text(n["x"] + n["w"]/2, n["y"] + 0.34, n["badge"], color="#000000" if n["badge_col"] != VIOLET else TEXT_WHITE,
                fontsize=7.5, fontweight="bold", ha="center", va="center")

    # Connectors & The Blind Spot
    # Arrow Credentials <-> Device
    ax.annotate("", xy=(5.8, 3.0), xytext=(4.2, 3.0),
                arrowprops=dict(arrowstyle="<->", color=CORAL, lw=1.5, linestyle="--"))
    ax.text(5.0, 3.2, "AitM / Phishing Leak", color=CORAL, fontsize=7.5, ha="center", fontweight="bold")

    # Arrow Device <-> Human
    ax.annotate("", xy=(5.5, 1.8), xytext=(6.5, 2.1),
                arrowprops=dict(arrowstyle="<->", color=CYAN, lw=2))
    ax.text(6.4, 1.4, "Machine Binding", color=CYAN, fontsize=7.5, ha="center", fontweight="bold")

    # Arrow Credentials <-> Human
    ax.annotate("", xy=(4.5, 1.8), xytext=(3.5, 2.1),
                arrowprops=dict(arrowstyle="<->", color=VIOLET, lw=2))
    ax.text(3.6, 1.4, "Interaction Signals", color=VIOLET, fontsize=7.5, ha="center", fontweight="bold")

    # Center Gap Warning
    gap_box = patches.FancyBboxPatch((3.5, 2.2), 3.0, 0.7, boxstyle="round,pad=0.06,rounding_size=0.1",
                                     facecolor="#1A0D15", edgecolor=AMBER, linewidth=1.5, linestyle=":")
    ax.add_patch(gap_box)
    ax.text(5.0, 2.65, "THE CRITICAL IDENTITY BLIND SPOT", color=AMBER, fontsize=8.5, fontweight="bold", ha="center")
    ax.text(5.0, 2.38, "Stolen Token + Rogue Device OR Unlocked Host + Impostor", color=TEXT_LIGHT, fontsize=7, ha="center")

    plt.tight_layout()
    p = OUT_DIR / "diagram_identity_gap.png"
    plt.savefig(p, dpi=300, facecolor=BG_COLOR)
    plt.close()
    print("Saved:", p)

# -----------------------------------------------------------------------------
# 2. Diagram: Three-Tier Architecture
# -----------------------------------------------------------------------------
def make_three_tier_architecture():
    fig, ax = plt.subplots(figsize=(11, 5.5), facecolor=BG_COLOR)
    ax.set_facecolor(BG_COLOR)
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 5.5)
    ax.axis("off")

    ax.text(5.5, 5.05, "H-BRIDGE THREE-TIER HYBRID VERIFICATION ARCHITECTURE",
            color=CYAN, fontsize=13, fontweight="bold", ha="center")

    tiers = [
        {"x": 0.5, "w": 2.2, "title": "TIER 1: CLIENT SENSORS", "col": CYAN,
         "items": ["• React Browser Event Listener", "• Raw Keyboard Epochs (Dwell/Flight)", "• Mouse Kinematic Trajectories", "• Windows Attestation Agent", "• DPAPI Ed25519 Key Sealing", "• Zero Keystroke Text Storage"]},
        {"x": 3.1, "w": 2.3, "title": "TIER 2: SECURITY GATEWAY", "col": VIOLET,
         "items": ["• FastAPI REST Microservice", "• JWT Bearer Token Auth", "• Ed25519 Signature Verification", "• Replay Defense (Single-Use Nonce)", "• AES-256 Encrypted Profiles", "• Synchronous Transfer Interception"]},
        {"x": 5.8, "w": 2.5, "title": "TIER 3: MULTIMODAL AI", "col": EMERALD,
         "items": ["• Gate 1: Deterministic Hardware", "• Gate 2: BHS Universal Verifier", "• Gate 3: 31-Dim Feature Fusion", "• Platt Probability Calibration", "• Multi-Tier Policy Engine", "• Bounded EWMA Adaptation"]},
        {"x": 8.7, "w": 1.8, "title": "TIER 4: CORE BANK", "col": AMBER,
         "items": ["• Double-Entry Ledger", "• Conservation of Value", "• Instant Settlement", "• Out-of-Band 2FA OTP", "• Immutable Audit Trail", "• SOC Security Dashboard"]},
    ]

    for t in tiers:
        rect = patches.FancyBboxPatch((t["x"], 0.5), t["w"], 4.2, boxstyle="round,pad=0.1,rounding_size=0.15",
                                      facecolor=CARD_BG, edgecolor=t["col"], linewidth=1.8)
        ax.add_patch(rect)
        # Header Badge
        header = patches.FancyBboxPatch((t["x"] + 0.1, 4.15), t["w"] - 0.2, 0.45,
                                        boxstyle="round,pad=0.04,rounding_size=0.08", facecolor=t["col"], edgecolor="none")
        ax.add_patch(header)
        ax.text(t["x"] + t["w"]/2, 4.38, t["title"], color="#000000" if t["col"] != VIOLET else TEXT_WHITE,
                fontsize=8.5, fontweight="bold", ha="center", va="center")

        # Items
        for idx, item in enumerate(t["items"]):
            ax.text(t["x"] + 0.15, 3.8 - (idx * 0.52), item, color=TEXT_LIGHT, fontsize=7.8, va="center")

    # Connectors between tiers
    arrows = [(2.75, 2.6, 3.05, 2.6), (5.45, 2.6, 5.75, 2.6), (8.35, 2.6, 8.65, 2.6)]
    for x1, y1, x2, y2 in arrows:
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="->", color=CYAN, lw=2.5))

    plt.tight_layout()
    p = OUT_DIR / "diagram_three_tier_architecture.png"
    plt.savefig(p, dpi=300, facecolor=BG_COLOR)
    plt.close()
    print("Saved:", p)

# -----------------------------------------------------------------------------
# 3. Diagram: 31-Dimensional Fused Feature Space
# -----------------------------------------------------------------------------
def make_fusion_vector():
    fig, ax = plt.subplots(figsize=(11, 5.5), facecolor=BG_COLOR)
    ax.set_facecolor(BG_COLOR)
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 5.5)
    ax.axis("off")

    ax.text(5.5, 5.05, "THE 31-DIMENSIONAL FEATURE-LEVEL FUSION ARCHITECTURE",
            color=CYAN, fontsize=13, fontweight="bold", ha="center")
    ax.text(5.5, 4.7, "Concatenation of normalized Z-scores and global dispersion metrics preserves cross-modal intelligence",
            color=TEXT_MUTED, fontsize=8.5, ha="center")

    # Left: BHS Stream (23 Dim)
    bhs_box = patches.FancyBboxPatch((0.5, 1.2), 3.8, 3.2, boxstyle="round,pad=0.1,rounding_size=0.15",
                                     facecolor=CARD_BG, edgecolor=VIOLET, linewidth=1.8)
    ax.add_patch(bhs_box)
    ax.text(2.4, 4.15, "BHS FEATURE SPACE (23-DIM)", color=VIOLET, fontsize=10, fontweight="bold", ha="center")
    bhs_items = [
        "• Features 1–4: Dwell Durations (Mean, Std, Median, IQR)",
        "• Features 5–8: Flight Latencies (Mean, Std, Median, IQR)",
        "• Feature 9: Zero Flight Ratio (Overlap cadence)",
        "• Feature 10: Burst Key Rate (Keys/sec)",
        "• Feature 11: Total Key Time (Volume bounded Z<=0.3)",
        "• Feature 12: Dwell/Flight Ratio (Rhythm proportion)",
        "• Features 13–15: Mouse Trajectory (Mean, Std, Sum)",
        "• Features 16–18: Mouse Kinematics (Velocities, Straightness)",
        "• Features 19–21: Interaction Counts (Movement, Dwell, Flight)",
        "• Feature 22: bhs_manhattan_dist (L1 norm sum |Z|)",
        "• Feature 23: bhs_euclidean_dist (L2 norm sqrt sum Z^2)"
    ]
    for idx, item in enumerate(bhs_items):
        ax.text(0.7, 3.8 - (idx * 0.24), item, color=TEXT_LIGHT, fontsize=7.2)

    # Right: BDS Stream (8 Dim)
    bds_box = patches.FancyBboxPatch((6.7, 1.2), 3.8, 3.2, boxstyle="round,pad=0.1,rounding_size=0.15",
                                     facecolor=CARD_BG, edgecolor=CYAN, linewidth=1.8)
    ax.add_patch(bds_box)
    ax.text(8.6, 4.15, "BDS FEATURE SPACE (8-DIM)", color=CYAN, fontsize=10, fontweight="bold", ha="center")
    bds_items = [
        "• Feature 24: cpu_temperature_z (Agent monitored / neutral)",
        "• Feature 25: cpu_usage_z (psutil active CPU load %)",
        "• Feature 26: cpu_load_z (OS run-queue load average)",
        "• Feature 27: memory_usage_z (RAM working set %)",
        "• Feature 28: battery_level_z (AC power vs charge %)",
        "• Feature 29: cpu_power_z (RAPL package power / neutral)",
        "• Feature 30: bds_manhattan_dist (L1 norm sum |Z|)",
        "• Feature 31: bds_euclidean_dist (L2 norm sqrt sum Z^2)",
        "",
        "Gate 1 Separation Note:",
        "8 Static Identifiers (UUID, BIOS, MAC, GPU) are",
        "evaluated in Gate 1 deterministically, NOT numeric."
    ]
    for idx, item in enumerate(bds_items):
        ax.text(6.9, 3.8 - (idx * 0.24), item, color=TEXT_LIGHT if idx < 8 else TEXT_MUTED, fontsize=7.2)

    # Center: Feature-Level Fusion Node
    fusion_box = patches.FancyBboxPatch((4.5, 2.0), 2.0, 1.6, boxstyle="round,pad=0.08,rounding_size=0.12",
                                        facecolor="#162032", edgecolor=EMERALD, linewidth=2)
    ax.add_patch(fusion_box)
    ax.text(5.5, 3.25, "FUSION LAYER", color=EMERALD, fontsize=9.5, fontweight="bold", ha="center")
    ax.text(5.5, 2.9, "Vector Concat", color=TEXT_LIGHT, fontsize=8, ha="center")
    ax.text(5.5, 2.55, "X_hybrid in R^31", color=CYAN, fontsize=8.5, fontweight="bold", ha="center")
    ax.text(5.5, 2.2, "Random Forest", color=TEXT_MUTED, fontsize=7.5, ha="center")

    # Arrows to Center
    ax.annotate("", xy=(4.45, 2.8), xytext=(4.3, 2.8),
                arrowprops=dict(arrowstyle="->", color=VIOLET, lw=2.5))
    ax.annotate("", xy=(6.55, 2.8), xytext=(6.7, 2.8),
                arrowprops=dict(arrowstyle="->", color=CYAN, lw=2.5))

    # Bottom Output: Final Score
    out_box = patches.FancyBboxPatch((3.5, 0.3), 4.0, 0.65, boxstyle="round,pad=0.05,rounding_size=0.1",
                                     facecolor="#0F2418", edgecolor=EMERALD, linewidth=1.5)
    ax.add_patch(out_box)
    ax.annotate("", xy=(5.5, 0.95), xytext=(5.5, 1.95),
                arrowprops=dict(arrowstyle="->", color=EMERALD, lw=2))
    ax.text(5.5, 0.68, "UNIFIED HYBRID AUTHENTICITY SCORE (S_hybrid in [0.0, 1.0])",
            color=EMERALD, fontsize=8.5, fontweight="bold", ha="center")
    ax.text(5.5, 0.43, "Platt Calibrated Posterior Probability -> Governs Policy Engine",
            color=TEXT_LIGHT, fontsize=7.2, ha="center")

    plt.tight_layout()
    p = OUT_DIR / "diagram_fusion_vector.png"
    plt.savefig(p, dpi=300, facecolor=BG_COLOR)
    plt.close()
    print("Saved:", p)

# -----------------------------------------------------------------------------
# 4. Diagram: Dual-Gate Workflow
# -----------------------------------------------------------------------------
def make_dual_gate_workflow():
    fig, ax = plt.subplots(figsize=(11, 5.5), facecolor=BG_COLOR)
    ax.set_facecolor(BG_COLOR)
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 5.5)
    ax.axis("off")

    ax.text(5.5, 5.05, "SYNCHRONOUS TRANSACTION VERIFICATION WORKFLOW",
            color=CYAN, fontsize=13, fontweight="bold", ha="center")

    steps = [
        {"x": 0.5, "y": 2.2, "w": 1.6, "h": 2.2, "num": "01", "title": "TRANSFER INITIATION",
         "items": ["• Cardholder fills form", "• Passive timing captured", "• Single-use nonce created", "• Parameters hashed (SHA-256)"], "col": TEXT_MUTED},
        {"x": 2.5, "y": 2.2, "w": 1.7, "h": 2.2, "num": "02", "title": "GATE 1: SILICON CHECK",
         "items": ["• 8 static hardware keys", "• Ed25519 PoP signature", "• Zero-tolerance matching", "• Spoofing blacklist check"], "col": CYAN},
        {"x": 4.6, "y": 2.2, "w": 1.8, "h": 2.2, "num": "03", "title": "GATE 2: BHS INFERENCE",
         "items": ["• 21-dim raw extraction", "• Variance floors applied", "• Consistency softening", "• Template distance score"], "col": VIOLET},
        {"x": 6.8, "y": 2.2, "w": 1.8, "h": 2.2, "num": "04", "title": "GATE 3: FUSION ENGINE",
         "items": ["• 31-dim fused vector", "• RF Champion Model", "• Sub-50ms latency", "• Emits S_hybrid prob"], "col": EMERALD},
        {"x": 9.0, "y": 2.2, "w": 1.6, "h": 2.2, "num": "05", "title": "POLICY DECISION",
         "items": ["• Truth table lookup", "• APPROVED (Execute)", "• STEP_UP (Email/OTP)", "• REJECTED (Abort)"], "col": AMBER},
    ]

    for s in steps:
        box = patches.FancyBboxPatch((s["x"], s["y"]), s["w"], s["h"], boxstyle="round,pad=0.08,rounding_size=0.12",
                                     facecolor=CARD_BG, edgecolor=s["col"], linewidth=1.6)
        ax.add_patch(box)
        # Step Circle
        circ = patches.Circle((s["x"] + 0.35, s["y"] + s["h"] - 0.35), 0.22, facecolor=s["col"], edgecolor="none")
        ax.add_patch(circ)
        ax.text(s["x"] + 0.35, s["y"] + s["h"] - 0.35, s["num"], color="#000000" if s["col"] != VIOLET else TEXT_WHITE,
                fontsize=8, fontweight="bold", ha="center", va="center")
        ax.text(s["x"] + 0.65, s["y"] + s["h"] - 0.35, s["title"], color=TEXT_WHITE, fontsize=7.5, fontweight="bold", va="center")

        for idx, item in enumerate(s["items"]):
            ax.text(s["x"] + 0.12, s["y"] + 1.3 - (idx * 0.36), item, color=TEXT_LIGHT, fontsize=7.2)

    # Connecting Arrows
    for idx in range(len(steps) - 1):
        x1 = steps[idx]["x"] + steps[idx]["w"]
        x2 = steps[idx+1]["x"]
        ax.annotate("", xy=(x2, 3.3), xytext=(x1, 3.3),
                    arrowprops=dict(arrowstyle="->", color=CYAN, lw=2))

    # Bottom Decision Outcomes Visual
    decisions = [
        {"x": 1.0, "w": 2.6, "title": "APPROVED (S >= 0.65)", "desc": "Hardware verified + cadence authentic\n-> Atomic Double-Entry Settlement", "col": EMERALD},
        {"x": 4.2, "w": 2.6, "title": "STEP-UP (0.35 <= S < 0.65)", "desc": "Ambiguous/moderate risk telemetry\n-> Out-of-Band 2FA Email / OTP Challenge", "col": AMBER},
        {"x": 7.4, "w": 2.6, "title": "REJECTED (S < 0.35 / Gate 1 Fail)", "desc": "Hardware mismatch or severe impostor\n-> Transfer Aborted, Balances Conserved", "col": CORAL},
    ]
    for d in decisions:
        box = patches.FancyBboxPatch((d["x"], 0.4), d["w"], 1.1, boxstyle="round,pad=0.06,rounding_size=0.1",
                                     facecolor="#0B132B", edgecolor=d["col"], linewidth=1.5)
        ax.add_patch(box)
        ax.text(d["x"] + d["w"]/2, 1.25, d["title"], color=d["col"], fontsize=8, fontweight="bold", ha="center")
        ax.text(d["x"] + d["w"]/2, 0.75, d["desc"], color=TEXT_LIGHT, fontsize=7.2, ha="center")

    plt.tight_layout()
    p = OUT_DIR / "diagram_dual_gate_workflow.png"
    plt.savefig(p, dpi=300, facecolor=BG_COLOR)
    plt.close()
    print("Saved:", p)

# -----------------------------------------------------------------------------
# 5. Diagram: Adaptive EWMA Profile Governance
# -----------------------------------------------------------------------------
def make_adaptive_governance():
    fig, ax = plt.subplots(figsize=(10, 5.5), facecolor=BG_COLOR)
    ax.set_facecolor(BG_COLOR)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.5)
    ax.axis("off")

    ax.text(5, 5.05, "ADAPTIVE BEHAVIORAL PROFILE GOVERNANCE & ANTI-POISONING",
            color=CYAN, fontsize=12.5, fontweight="bold", ha="center")
    ax.text(5, 4.7, "How legitimate human drift is accommodated without permitting adversarial template contamination",
            color=TEXT_MUTED, fontsize=8.5, ha="center")

    flow_nodes = [
        {"x": 0.5, "y": 2.5, "w": 2.4, "h": 1.7, "title": "1. VERIFIED TRANSACTION",
         "items": ["• Only ALLOWED transactions", "• S_hybrid >= 0.65 confirmed", "• Gate 1 hardware fully trusted", "• Step-up/rejected excluded"], "col": EMERALD},
        {"x": 3.7, "y": 2.5, "w": 2.6, "h": 1.7, "title": "2. BOUNDED EWMA UPDATE",
         "items": ["• mu_t = (1-alpha)*mu_0 + alpha*X_t", "• Conservative rate alpha = 0.10", "• 15% Max Delta Cap (|delta| <= 0.15)", "• 24-Hour Rate Limiting Gate"], "col": CYAN},
        {"x": 7.1, "y": 2.5, "w": 2.4, "h": 1.7, "title": "3. VERSIONING & SIGNING",
         "items": ["• Increments profile version (v+1)", "• Signed with Ed25519 key", "• AES-256 encrypted at rest", "• Supervisor quorum for large shift"], "col": VIOLET},
    ]

    for n in flow_nodes:
        box = patches.FancyBboxPatch((n["x"], n["y"]), n["w"], n["h"], boxstyle="round,pad=0.08,rounding_size=0.12",
                                     facecolor=CARD_BG, edgecolor=n["col"], linewidth=1.6)
        ax.add_patch(box)
        ax.text(n["x"] + n["w"]/2, n["y"] + n["h"] - 0.32, n["title"], color=n["col"], fontsize=8.5, fontweight="bold", ha="center")
        for idx, item in enumerate(n["items"]):
            ax.text(n["x"] + 0.15, n["y"] + 0.95 - (idx * 0.32), item, color=TEXT_LIGHT, fontsize=7.5)

    # Horizontal Flow Arrows
    ax.annotate("", xy=(3.65, 3.35), xytext=(2.95, 3.35), arrowprops=dict(arrowstyle="->", color=CYAN, lw=2))
    ax.annotate("", xy=(7.05, 3.35), xytext=(6.35, 3.35), arrowprops=dict(arrowstyle="->", color=VIOLET, lw=2))

    # Bottom Anti-Poisoning Protection Banner
    prot_box = patches.FancyBboxPatch((1.0, 0.4), 8.0, 1.4, boxstyle="round,pad=0.08,rounding_size=0.12",
                                      facecolor="#150E24", edgecolor=AMBER, linewidth=1.6)
    ax.add_patch(prot_box)
    ax.text(5.0, 1.5, "FOUR DEFENSE TIERS AGAINST ADVERSARIAL PROFILE POISONING",
            color=AMBER, fontsize=9, fontweight="bold", ha="center")

    protections = [
        ("RATE LIMITING", "Max 1 update per 24h prevents fast drift attacks"),
        ("DELTA BOUND", "Max 15% shift per update blocks abrupt distortion"),
        ("SUPERVISOR REVIEW", "Anomalous shifts held in PENDING_SUPERVISOR state"),
        ("INSTANT ROLLBACK", "Immutable signed ledger allows 1-click rollback to v_0")
    ]
    for idx, (head, desc) in enumerate(protections):
        col_x = 1.3 + (idx * 1.95)
        ax.text(col_x, 1.15, head, color=TEXT_WHITE, fontsize=7.5, fontweight="bold")
        ax.text(col_x, 0.75, desc, color=TEXT_MUTED, fontsize=6.8, wrap=True)

    plt.tight_layout()
    p = OUT_DIR / "diagram_adaptive_governance.png"
    plt.savefig(p, dpi=300, facecolor=BG_COLOR)
    plt.close()
    print("Saved:", p)

if __name__ == "__main__":
    make_identity_gap()
    make_three_tier_architecture()
    make_fusion_vector()
    make_dual_gate_workflow()
    make_adaptive_governance()
    print("All 5 diagrams successfully generated!")
