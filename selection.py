"""Explicit opt-in for the public development plan. No qualified results yet."""
DEVELOPMENT = ("D0",)
ARCHIVED = ("T1", "T2", "T3", "T4", "T5", "T6")
SYNTHETIC = ("T7", "T8", "T9", "T10", "T11")

# Exact upstream catalog IDs. Inspection only, never included in dev.json.
INSPECTION = {
    "CHEM-173": "lab_bmg_clariostarplus",
    "CHEM-160": "lab_rigaku_miniflex600",
    "CHEM-072": "lab_jasco_ftir4700",
    "CHEM-103": "lab_gamry_ref620",
    "CHEM-071": "lab_hach_dr6000",
    "CHEM-067": "lab_jasco_fp8350",
}

# Allow room for tall enclosures, the plate carrier and the FP-8350 side unit.
# Stand origin (m) with local -Y facing the FR3 base.
STAND_XY = {
    "lab_bmg_clariostarplus": (0.69, 0.0),
    "lab_rigaku_miniflex600": (0.72, 0.0),
    "lab_jasco_ftir4700": (0.62, 0.0),
    "lab_gamry_ref620": (0.48, 0.0),
    "lab_hach_dr6000": (0.55, 0.0),
    "lab_jasco_fp8350": (0.61, 0.16),
}
