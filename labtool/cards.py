"""Guide copy. Regenerate the bundled CJK labels with python3 labtool/cards.py."""
from pathlib import Path

CARDS = {
    "T1": ("Dry Block Heater", "干式恒温器", "提起第一块加热模块，放入指定托盘。", "松开后模块由托盘支撑，相邻模块不动。"),
    "T2": ("Optical Microscope", "光学显微镜", "转动细调轮，调整焦点。", "参考图像变清晰，视野不漂移。"),
    "T3": ("Hotplate Stirrer", "加热磁力搅拌器", "转动翼形螺钉，固定夹具。", "夹具受力后不滑移，支架保持原位。"),
    "T4": ("Microcentrifuge", "微型离心机", "将已脱开的内盖移至托盘。", "内盖放稳，转子保持静止。"),
    "T5": ("Benchtop pH Meter", "台式 pH 计", "转动锁紧螺钉，固定支架高度。", "受力后高度不变，底座不移位。"),
    "T6": ("Ultrasonic Cleaner", "超声清洗槽", "提起空篮，放入指定托盘。", "松开后空篮由托盘支撑，槽体不动。"),
    "CHEM-173": ("Microplate Reader", "多功能酶标仪", "演示板托伸出和回位。", "需另验孔板对准、落座和板托回位。"),
    "CHEM-160": ("X-ray Diffractometer", "粉末 X 射线衍射仪", "演示断电状态下的舱门开合。", "需另验样品座位置和舱门锁止。"),
    "CHEM-072": ("FTIR Spectrometer", "傅里叶变换红外光谱仪", "演示样品舱盖开合。", "需另验夹具就位、舱盖闭合和参考谱。"),
    "CHEM-071": ("UV-Vis Spectrophotometer", "紫外可见分光光度计", "演示比色皿舱盖开合。", "需另验比色皿落座、遮光和参考读数。"),
    "CHEM-067": ("Fluorescence Spectrometer", "荧光分光光度计", "演示样品盖开合。", "需另验样品架锁止、遮光和参考信号。"),
    "CHEM-103": ("Electrochemical Workstation", "电化学工作站", "演示模拟接口护盖的取下和复位。", "护盖为示意件，无法验证电极连接。"),
    "GEL": ("Electrophoresis Tank", "水平电泳槽", "提起空槽盖，再放回原位。", "盖子两端均落座，内部托盘不动。"),
    "BOX": ("Cryogenic Storage Box", "冻存盒", "打开盒盖，再合上。", "卡扣扣合，盒内物件保持原位。"),
    "RACK": ("Snap-cap Tube Rack", "翻盖管与管架", "打开第一支空管的翻盖，再合上。", "管盖扣合，管体保持在原孔位。"),
    "TIPS": ("Pipette Tip Box", "吸头盒", "打开盒盖，再合上。", "盒盖完全闭合，内架没有移位。"),
}


def build():
    # Only needed when changing Chinese copy. Kit displays packaged labels
    # without relying on glyphs in the current workstation's font atlas.
    import subprocess
    import tempfile
    from xml.sax.saxutils import escape
    folder = Path(__file__).resolve().parent / "cards_zh"
    folder.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        svg = Path(tmp) / "label.svg"
        for key, (_, title, action, goal) in CARDS.items():
            lines = [(34,23,700,"#ffffff",title),
                     (68,14,700,"#74ded3","演示动作"),
                     (94,17,400,"#f4f7fb",action),
                     (127,14,700,"#74ded3","判定条件"),
                     (153,17,400,"#f4f7fb",goal),
                     (190,14,400,"#bfccdb","仅演示动作，未验证操作结果。")]
            body = ''.join(f'<text x="16" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}">{escape(text)}</text>'
                           for y,size,weight,color,text in lines)
            svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="408" height="206">'
                           '<rect width="408" height="206" fill="#1c2938"/>'
                           '<g font-family="Noto Sans CJK SC">'+body+'</g></svg>', encoding="utf8")
            subprocess.run(["inkscape",str(svg),"-w","816","-o",str(folder/(key+".png"))],check=True)


if __name__ == "__main__":
    build()
