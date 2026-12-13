"""Offline guide metadata. These are outcome requirements, not simulated readouts."""
from selection import INSPECTION

EXTRA = {
    **INSPECTION,
    "BOX": "lab_cryo_box", "RACK": "lab_snapcap_tubes_rack",
    "TIPS": "lab_tip_box", "GEL": "lab_gel_electrophoresis",
}
# Body, desired contact point, pivot, rotation in degrees about +Y (+Z for door),
# or a displacement in metres, camera target and camera offset. World frame.
MOTION = {
    "CHEM-173": ("plate_carrier",(.436,.105,.064),None,(-.185,0,0),(.385,.105,.11),(-.55,-.45,.38)),
    "CHEM-160": ("door",(.492,.22,.4),(.543,-.275,.402),50,(.37,-.03,.402),(-1.24,.66,.52)),
    "CHEM-072": ("joint_sample_lid_link",(.422,0,.272),(.68,0,.28),62,(.49,0,.395),(-.89,-.61,.59)),
    "CHEM-071": ("lid_hinge_link",(.377,.105,.166),(.615,.105,.178),70,(.485,.105,.258),(-.62,-.5,.44)),
    "CHEM-067": ("sample_lid",(.338,.26,.205),(.575,.26,.269),68,(.46,.26,.345),(-.63,-.48,.5)),
    "CHEM-103": ("PortCover",(.332,0,.077),None,(-.065,0,0),(.326,0,.077),(-.15,-.14,.09)),
    "GEL": ("safety_lid",(.435,0,.06),None,(0,0,.074),(.48,0,.08),(-.41,-.19,.26)),
    "BOX": ("clear_lid",(.415,0,.048),(.5443,0,.0407),82,(.48,0,.09),(-.32,-.23,.21)),
    "RACK": ("cap_01",(.386,.013,.059),(.4006,.0128,.0584),98,(.395,.013,.063),(-.045,-.032,.034)),
    "TIPS": ("lid",(.434,0,.06),(.5262,0,.0438),88,(.48,0,.082),(-.27,-.205,.2)),
}
# Displayed action, ordered event, independent endpoint and protected invariant.
# The latter three are keys in a trusted observer's telemetry, never animation flags.
GOALS = {
    "T1": ("Transfer block 1 to its designated tray.", "block_1_clear", "block_1_supported_in_tray", "neighbor_undisturbed"),
    "T2": ("Adjust fine focus on a reference target.", "focus_response", "reference_image_in_focus", "field_preserved"),
    "T3": ("Secure the empty fixture with the wing screw.", "jaw_engaged", "fixture_retained_under_test_load", "stand_fixed"),
    "T4": ("Stow the detached inner cover.", "cover_clear", "cover_supported_in_tray", "rotor_stationary"),
    "T5": ("Secure the support at the requested height.", "lock_engaged", "height_held_under_test_load", "base_fixed"),
    "T6": ("Transfer the empty basket to the tray.", "basket_clear", "basket_supported_in_tray", "bath_fixed"),
    "CHEM-173": ("Inspect carrier travel and return.", "carrier_extended", "carrier_home_plate_seated", "plate_aligned"),
    "CHEM-160": ("Check unpowered enclosure access and closure.", "door_clear", "door_latched", "holder_undisturbed"),
    "CHEM-072": ("Check access and closure of the FTIR compartment.", "fixture_accessible", "lid_seated_fixture_aligned", "fixture_undisturbed"),
    "CHEM-071": ("Check the empty cell compartment cover.", "cell_accessible", "cover_light_tight", "cell_seated"),
    "CHEM-067": ("Check access and closure of the sample bay.", "holder_accessible", "compartment_light_tight", "holder_fixed"),
    "CHEM-103": ("Remove and refit a demo port cover (proxy).", "connector_clear", "cover_retained", "connector_intact"),
    "GEL": ("Lift and reseat the empty tank cover.", "tank_accessible", "both_ends_seated", "tray_undisturbed"),
    "BOX": ("Open and reclose the storage box.", "slots_accessible", "snap_engaged", "contents_undisturbed"),
    "RACK": ("Open and reclose cap 01 on its rack.", "mouth_accessible", "cap_snap_engaged", "tube_stays_seated"),
    "TIPS": ("Open and reclose the storage lid.", "rack_accessible", "lid_fully_seated", "rack_undisturbed"),
}
