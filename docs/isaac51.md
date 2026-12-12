# 在 Isaac Sim 5.1 运行 LabToolBench

沿用 `codex/isaac-preflight`。适配范围包括版本探测、场景加载、FR3 关节运动检查、D0 参考任务和离线复算。5.1 使用 Core API，6.1 保留 Core Experimental。两条路径尚待真实 Kit 和 PhysX 验收。无需安装 Isaac Lab。

## Linux 独立安装

从仓库根目录运行。第一行替换为 5.1 安装目录中的启动脚本。主机 Python 可以使用普通的 3.10+ 环境。Kit 子进程需要 5.1 自带的 Python 3.11 或已安装 5.1 的 Python 3.11 环境。

```bash
export LABTOOL_PYTHON="$HOME/isaacsim/python.sh"
export LABTOOL_ISAAC_VERSION=5.1
python -m labtool prepare
python -m labtool doctor
python -m labtool first-run --gui
```

若使用 conda 或 pip，在能运行 Isaac Sim 5.1 的环境激活后设置 `export LABTOOL_PYTHON="$(command -v python)"`。Windows 独立安装可设 `$env:LABTOOL_PYTHON="C:\isaacsim\python.bat"` 和 `$env:LABTOOL_ISAAC_VERSION="5.1"`。无桌面时省略 first-run 的 `--gui`。不要在 Kit 中另装 usd-core。

- 启动器按 LABTOOL_PYTHON、LABSIM_PYTHON、ISAAC_SIM_PATH 下的 python.sh 或 python.bat、当前解释器的顺序选择。
- 默认自动识别。显式指定 5.1 后，检测到其他版本会报错。恢复自动识别用 `unset LABTOOL_ISAAC_VERSION`。standalone 缺少 pip 元数据时，版本可能到 Kit 启动后才能读取。以 runtime.json 的 isaac_family 与 isaac_version 为准。
- doctor 的 probe.python 应为 3.11.x，kit 应为 true。若仍显示 base 的 3.13 或 kit=false，先核对 isaac_launcher。lab=false 不影响本项目。doctor 不测试显卡、驱动和物理接触。
- first-run 在独立 Kit 进程中先跑 T2 运动检查，再跑 D0。每个阶段在 outputs/first-时间/ 下保留 run.json、kit.log、runtime.json、trace.jsonl 和 result.json。启动异常时看 kit.log 和可用的 error.txt。

## 单项排查

```bash
python -m labtool smoke --task T10 --gui
python -m labtool smoke --task T11 --headless
python -m labtool demo --seed 0 --gui --output outputs/d0-51
python -m labtool replay outputs/d0-51
```

输出目录需为新路径。smoke 只检查关节运动、夹爪和回位，task_success 为 null。D0 要求双指抓取独立工具，抬高至少 20 mm，同时接触两键并压下各至少 6 mm，最终保持 0.5 秒。校准失败仍可复算完整轨迹。退出码 0、1、2 分别对应通过、运动或任务失败、启动或记录错误。T1–T11 没有端到端自动控制器，不能用 smoke 的结果代替准入试验。

## 实现和验证边界

5.1 使用已打开的 /World/Physics、SimulationContext、Articulation 和 RigidPrim，选择 NumPy 和 CPU PhysX。每个 240 Hz 物理步下发关节目标，再读取实测关节和 D0 刚体状态。GUI 每四步刷新一次，检查物理步计数以拒绝漏步和重复步。两个版本共用接触判定和回放格式。两版本的真实动力学表现需分别记录。

在独立环境运行 `python -m labtool check` 可检查 USD 和参考轨迹。test_compat.py 使用真实 USD 和模拟的 Kit 接口验证 5.1 分支的命令顺序、关节重排、空接触失败和记录回放。该测试不启动 Isaac Sim。

[NVIDIA 5.1 Python 环境](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/installation/install_python.html) · [Core API](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/py/source/extensions/isaacsim.core.api/docs/index.html) · [Prims](https://docs.isaacsim.omniverse.nvidia.com/5.1.0/py/source/extensions/isaacsim.core.prims/docs/index.html)
