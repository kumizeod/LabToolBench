"""Instrument guides. IDs describe previews, never recorded benchmark trials."""

from pathlib import Path

# Scene, asset to unpack, title, one instruction, English fallback.
GUIDES = {
    "I1": (
        "H1",
        "lab_jasco_ftir4700",
        "红外光谱仪",
        "将透射样片插入样品舱的光路卡座",
        "FTIR | Seat the slide in the beam holder",
    ),
    "I2": (
        "lab_hach_dr6000",
        "lab_hach_dr6000",
        "紫外可见分光光度计",
        "从样品舱的方槽中垂直取出比色皿",
        "UV-Vis | Lift the cuvette out of its socket",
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
        "将空孔板对准伸出的板托并放入定位槽",
        "Plate reader | Seat the plate in the extended carrier",
    ),
}
ALIASES = {"H" + key[1:]: key for key in GUIDES}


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
