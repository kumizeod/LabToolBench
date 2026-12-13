"""Instrument guides. IDs describe previews, never recorded benchmark trials."""

from pathlib import Path

# Scene, asset to unpack, title, one instruction, English fallback.
GUIDES = {
    "I1": (
        "H1",
        "lab_jasco_ftir4700",
        "红外光谱仪",
        "用薄钩将样片送入卡座，对准光路",
        "FTIR | Lower the slide into the beam holder with a hook",
    ),
    "I3": (
        "lab_dry_block_heater",
        "lab_dry_block_heater",
        "干式恒温器",
        "垂直取出靠前的加热块，保留相邻模块",
        "Dry block heater | Extract the front block",
    ),
    "I4": (
        "lab_compound_microscope",
        "lab_compound_microscope",
        "光学显微镜",
        "将载玻片送入载物台，由弹簧夹夹紧",
        "Microscope | Secure the slide under the spring clip",
    ),
    "I5": (
        "lab_bmg_clariostarplus",
        "lab_bmg_clariostarplus",
        "多功能酶标仪",
        "用外扩指套将空孔板放平在板托内",
        "Plate reader | Use offset tips to seat the plate in the carrier",
    ),
    "I6": (
        "guide_assets/I6",
        "lab_hotplate_stirrer",
        "磁力搅拌器",
        "从台面上的窄颈瓶中取出搅拌子",
        "Magnetic stirrer | Retrieve the bar through the neck",
    ),
    "I7": (
        "guide_assets/I7",
        "lab_rigaku_miniflex600",
        "粉末 X 射线衍射仪",
        "将空白样片放入样品座凹槽",
        "Powder XRD | Seat the blank in the sample holder",
    ),
    "I8": (
        "guide_assets/I8",
        "lab_jasco_fp8350",
        "荧光分光光度计",
        "用长指套将滤光片插到发射光路中",
        "Fluorometer | Seat the emission filter with long tips",
    ),
    "I9": (
        "guide_assets/I9",
        None,
        "管式炉",
        "用直推杆将空瓷舟推至冷炉管中央",
        "Tube furnace | Push the boat to the center of the cold tube",
    ),
    "I10": (
        "guide_assets/I10",
        None,
        "旋涂仪",
        "将晶圆对中放到静止的真空吸盘上",
        "Spin coater | Center the wafer on the stopped chuck",
    ),
    "I11": (
        "guide_assets/I11",
        None,
        "差示扫描量热仪",
        "将空盘放在样品位，保持参比盘不动",
        "DSC | Seat the sample pan without disturbing the reference",
    ),
}
CORE = ("I9", "I5", "I8", "I1")
ALIASES = {"H" + key[1:]: key for key in GUIDES if key in ("I1", "I3", "I4", "I5")}


def scene_path(name):
    suffix = ".usdc" if name.startswith("guide_assets/") else ".usda"
    return Path(__file__).resolve().parents[1] / (name + suffix)


def labels(font_path):
    """Optional maintainer script. The simulator uses pre-rendered text."""
    from PIL import Image, ImageDraw, ImageFont

    for key, (_, _, title, action, _) in GUIDES.items():
        img = Image.new("RGB", (880, 120), "#142938")
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, 8, 119), fill="#47ddca")
        for y, size, txt, color in (
            (8, 32, title, "#63e2d3"),
            (54, 39, action, "white"),
        ):
            font = ImageFont.truetype(font_path, size, index=2)
            assert d.textlength(txt, font=font) < 830
            d.text((30, y), txt, font=font, fill=color)
        img.save(Path(__file__).parent / "cards_zh" / (key + ".png"), optimize=True)


if __name__ == "__main__":
    import sys

    labels(sys.argv[1])
