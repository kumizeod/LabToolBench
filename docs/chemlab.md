# 跨学科仪器模型

![六套仪器的 USD 渲染图](chemlab.png)

六套工作台均使用仓库内的 FR3 和二指夹爪。每个场景保留仪器网格、源文件提供的碰撞代理和关节定义。仪器刚体锁定在初始姿态，机械臂可做运动检查。CHEM 编号沿用上游目录，不属于开发任务或排名项目。

| 编号 | 设备与工作台 | 源关节数 | 预期操作与当前缺口 |
|---|---|---:|---|
| CHEM-173 | [BMG CLARIOstar Plus 多功能酶标仪](../lab_bmg_clariostarplus.usda) | 5 | 板托有平移关节，孔板固定在托架上。尚不能独立取放空板。 |
| CHEM-160 | [Rigaku MiniFlex600 粉末 X 射线衍射仪](../lab_rigaku_miniflex600.usda) | 3 | 样品座可转动的结构已建模，缺失可独立移走的空载件。 |
| CHEM-072 | [JASCO FT/IR-4700 红外光谱仪](../lab_jasco_ftir4700.usda) | 1 | 只有舱盖关节。源场景中两种附件和样品架模型的缩放为零，未作为可见几何导入。 |
| CHEM-103 | [Gamry Reference 620 电化学工作站](../lab_gamry_ref620.usda) | 0 | 主机带接口示意，未包含真实电极架和独立电解池。 |
| CHEM-071 | [Hach DR6000 紫外可见分光光度计](../lab_hach_dr6000.usda) | 1 | 只有舱盖关节，比色皿固定在机身上。 |
| CHEM-067 | [JASCO FP-8350 荧光分光光度计](../lab_jasco_fp8350.usda) | 2 | 包含舱盖和快门关节，样品架固定，卡扣没有独立关节。 |

## 使用

在仓库根目录执行。模型包已纳入 Git，首次解包不依赖上游网络。完成 prepare 后可在 Isaac Sim 中打开上表的根目录文件。不要只复制单个 USDA 文件。

```bash
python -m labtool prepare
python -m labtool list --all
python -m labtool smoke --task CHEM-173 --gui
```

将 CHEM-173 换成表内其他编号即可切换。启动环境见 [5.1](isaac51.md) 和 [6.1](isaac61.md)。smoke 仅检查机械臂运动和回位。仪器没有标定分件质量、阻尼和摩擦，所有仪器关节均设为禁用，未模拟仪器工作过程。任何一台通过静态检查都不代表已经证明工具必要性。保留原始安装结构、核实可拆件、复核碰撞与实机尺寸后再按[准入协议](benchmark.md)单独评测。

## 资产来源与复核

[ChemLab-Assets](https://huggingface.co/datasets/MBZUAI/ChemLab-Assets/tree/3b67020dcccb22e60be3235f32b39d03da5959ab) 的转换件与渲染图遵循 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)，限非商业用途。详见 [NOTICE](../NOTICE.md)。目录中的 source_url 指向原始型号文件夹，source_sha256 记录转换输入的摘要。组件名称来自 URDF，可能包含默认隐藏件。

- [convert_chem.py](../convert_chem.py) 从 GLB 读取三角网格、基础材质和纹理。从 URDF 读取碰撞形状、父子关系和轴向。合并固定子树。对两个未指定机械止挡的舱盖沿用 geometry_manifest.json 的仿真假设。Gamry 的 GLB 使用 Y 向上，按上游说明转换至 Z 向上。
- 用于重建的独立环境需要 NumPy、SciPy 和 usd-core。将各型号的 model.glb、model.urdf、geometry_manifest.json 放到输入根目录下与上游同名的型号子目录。仅在开发副本中执行 `python convert_chem.py <输入根目录>`，会重写六个 ZIP、目录与 HTML。用干净的 assets 目录依次执行 `python unpack.py`、`python audit.py`、`python build.py --all` 和 `python -m labtool check`。
- [selection.py](../selection.py) 记录各设备在 FR3 前方的位置，FP-8350 额外横移 160 mm 以容纳侧边组件。未改变模型比例。[check_chem.py](../check_chem.py) 核对各层引用、关节锚点、纹理、台面边界和视觉与碰撞的整体包围盒。包围盒一致不保证局部孔槽可通行。
