# 跨学科仪器筛选

## 如何判定常用性

项目建议在目标学科内找至少两篇独立研究论文，在 Methods 或补充材料中确认实际使用了同类仪器。重点查 Nature、Cell、Science 及其子刊。记录机型、实验目的和出处，检查有无重复团队或复用同一装置。两篇论文是初筛线索，无法据此推断全领域使用频率。下表是有针对性的文献抽查，未做全刊计量。

下一步用厂家手册、照片或实机测量核对具体动作，确认它属于正常使用中的机械接口。不要为了排除裸爪给仪器添加深孔、挡板或联动按键。只用空载断电仿件，禁止操作安全联锁和内部维护部件。最后按[物理准入协议](benchmark.md)排查裸爪和固定工具反例，验证机器人自主拾取专用工具的成功率。

## 已接入的结构检查机型

下列链接来自 [ChemLab 资料目录](chemlab-sources.json)。六套模型已转换并随仓库分发，见[结构检查与工作台入口](chemlab.md)。未进入评分。文献支持设备类别，表内模型与论文不一定同一型号。模型目录许可见 [NOTICE](../NOTICE.md)。

| 学科与类别 | 论文中的使用实例 | 外部模型线索 | 先核实的机械问题 |
|---|---|---|---|
| 生命科学 · 多功能酶标仪 | [Cell Reports](https://www.cell.com/article/S2211124723016261/pdf#page=25) · [Nature Communications](https://doi.org/10.1038/s41467-024-55498-y) | [BMG CLARIOstar Plus](https://huggingface.co/datasets/MBZUAI/ChemLab-Assets/tree/main/assets/expansion_batch04/t4_measure/bmg_clariostarplus) | 原装托盘内的空板短边和侧边能否直接夹取，能否滑出再抓 |
| 材料 · 粉末 X 射线衍射仪 | [电催化材料](https://doi.org/10.1038/s41467-024-51928-z) · [电池材料](https://doi.org/10.1038/s41467-026-69750-0) | [Rigaku MiniFlex600](https://huggingface.co/datasets/MBZUAI/ChemLab-Assets/tree/main/assets/basic40_batch02/t4_measure/rigaku_miniflex600) | 独立空样品座是否齐平嵌入，边沿是否有可捏位置 |
| 化学 · 傅里叶变换红外光谱仪 | [催化材料](https://doi.org/10.1038/s41467-026-72462-0) · [生物黏附材料](https://doi.org/10.1038/s41467-026-73787-6) | [JASCO FT/IR-4700](https://huggingface.co/datasets/MBZUAI/ChemLab-Assets/tree/main/assets/basic40_batch02/t3_analytical/jasco_ftir4700) | 先确认是否含可拆卸夹具，压臂周围的真实间隙是否限制取放 |
| 电化学 · 电化学工作站配三电极池 | [Science Advances](https://doi.org/10.1126/sciadv.adi3180) · [Nature Communications](https://doi.org/10.1038/s41467-023-38775-0) | [Gamry Reference 620](https://huggingface.co/datasets/MBZUAI/ChemLab-Assets/tree/main/assets/basic40_batch02/t4_measure/gamry_ref620) | 目录中的主机为零关节，需另找真实池盖与电极架模型。检查相邻夹具对空支架取放的影响 |
| 化学与材料 · 紫外可见光谱仪 | [光学材料](https://doi.org/10.1038/s41467-023-36510-3) | [Hach DR6000](https://huggingface.co/datasets/MBZUAI/ChemLab-Assets/tree/main/assets/basic40_batch02/t3_analytical/hach_dr6000) | 核实空比色皿露出高度、比色皿架间距和抓取面 |
| 化学与生命科学 · 荧光分光光度计 | [荧光光谱测量](https://doi.org/10.1038/s41467-024-50631-3) | [JASCO FP-8350](https://huggingface.co/datasets/MBZUAI/ChemLab-Assets/tree/main/assets/expansion_batch03/t3_analytical/jasco_fp8350) | 核实可更换样品架的把手和卡扣，避免与比色皿任务重复 |

## 现有场景

- T1–T6 已降为演示，若重启筛查需逐项补齐文献、真实接触面和物理证据。尤其要排查显微镜另一端、螺钉外缘、内盖中心和清洗篮把手的直接操作。
- T7、T10 对应的仪器类别可继续调研，目前深槽与三点按压为人工构造，不能作为真实仪器任务。
- T8、T9、T11 不进入本轮选型。旋光仪在特定领域有用途，但本轮优先覆盖更通用的设备。自建比较仪和双单色仪的操作缺少常规使用依据。
- T7–T11 仅保留为可复现的合成测试。D0 为校准件。合成测试、校准件和储备资产都不计入正式任务数。
