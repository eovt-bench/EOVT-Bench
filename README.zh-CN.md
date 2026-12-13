# EOVT-Bench

面向具身视觉跟踪的遮挡鲁棒性评测基准。

[English](README.md) · [离线分析指南](docs/ANALYSIS.zh-CN.md) · [评测协议](evaluation/PROTOCOL.md)

本仓库提供固定回合、事件标注、仿真环境、两个诊断基线和统一评价器。
自建场景以独立压缩包提供，人物、机器人和检测器资源从各自提供方获取。
准备好匹配的资源后，即可使用固定回合开展评测。

## 数据和三项任务

| 任务 | 内容 | 数量 | 主要指标 |
| --- | --- | --- | --- |
| STT | 单目标连续跟踪 | 1,800个回合 | SR、TR、CR |
| OR | 遮挡后目标重获 | 来自558个源回合的630个事件 | RSR、VOR、CRR、MRT |
| IC | 遮挡后身份一致性 | 630个事件，每个1 Same＋3个不同Similar | Same合格事件数、Similar跟随原目标数、有效跟随比例 |

三类场景分别为Road（资源标识`road`）、Indoor和Industrial，各20个布局。
全部场景由benchmark作者自行搭建。
参考遮挡标注不等同于每个策略运行时的实际可见性。

## 下载资源

代码、episodes、配置和人物相似度元数据保存在Git仓库。
自建场景由本仓库单独提供。人物、机器人和检测器权重请向各自提供方获取。
详见[第三方资源获取与安装说明](docs/THIRD_PARTY_RESOURCES.zh-CN.md)，
包含官方地址、注册/申请步骤、放置目录及原实验文件校验值。

取得仓库后，可先检查自带元数据：

```bash
python scripts/check_resources.py --group metadata
python scripts/download_resources.py --kind scenes
```

运行仿真前，按获取说明准备匹配资源，再运行：

```bash
python scripts/check_resources.py
python evaluation/validate_package.py
```

场景由benchmark作者提供，人物资源通过作者指定的
[humanoids.zip下载地址](https://drive.google.com/file/d/1aE_wyvPqvOuVmF8px2vTO3trr70DKf1l/view?pli=1)
获取。已实际核验下载包：500个必需人物文件均与原实验清单一致。
安装命令：`python scripts/install_humanoids.py --archive /path/to/humanoids.zip`。
通用资源不能替代原实验文件。
离线安装请参阅[资源说明](docs/DOWNLOADS.md)。

## 环境与运行

仿真需要Linux/WSL2及适用的NVIDIA/EGL环境。2026-11-25已新建独立conda环境，
验证Habitat-Sim 0.3.3、声明的依赖、49项测试、两个baseline的STT以及当前Oracle OR/IC真实运行。
安装复用官方wheel缓存，没有复用原环境的site-packages；这不是总体性能重测。
详细步骤见[安装说明](docs/INSTALLATION.md)，依赖信息见`configs/environment_validated.json`。

```bash
conda env create -f environment.yml
conda activate eovt-bench
python -m pip install -r requirements.txt
bash baselines/scripts/test.sh

python run_baseline.py --variant oracle_pid --task stt --gpu 0 --max-episodes 1
python run_baseline.py --variant rgb_tracker_pid --task stt --gpu 0 --resume
```

OR 和 IC 保存同步证据，运行结束后自动调用统一评价器。

```bash
python run_baseline.py --variant rgb_tracker_pid --task or --gpu 0 --resume
python run_baseline.py --variant rgb_tracker_pid --task ic --gpu 0 --resume
```

`--split-num 30 --split-id 0`用于30分片方式。
IC自动读取固定的人物配置和`_ic.json`控制参数。
结果写入`baselines/outputs/`；只有字段完整、可正常解析的最终JSON可用于续跑，
`*_info.json`不作为完成标志。

## 统一统计

[离线分析指南](docs/ANALYSIS.zh-CN.md)介绍如何按参考标注筛选 STT 完整回合、
按仿真时间分析 OR、比较多个模型共同通过 Same 的事件，以及核验目标路线。

```bash
python evaluation/score_or_ic.py or frames.jsonl --output scored_or/event.json
python evaluation/score_or_ic.py ic ic_event.json --output scored_ic/event.json
python evaluation/aggregate_results.py scored_or --task or --bootstrap 2000
python evaluation/aggregate_results.py scored_ic --task ic --bootstrap 2000
```

统计以布局为bootstrap聚类单位，报告95%置信区间。
IC先筛选Same资格，在事件内汇总Similar试验，再跨有效事件平均。
Same不合格的配对单独排除；合格事件中的Similar碰撞按失败处理。
OTPR 仅供核查。缺少必要轨迹或时间戳时，程序会报告输入错误。

OR 以首次确认的运行时丢失为依据，按仿真时间判断观察机会与稳定恢复。
MRT 表示从丢失起点到确认恢复的平均耗时，单位为秒。

OR 和 IC 结果记录证据路径、SHA-256、运行配置指纹及评分标识，续跑时逐一核对。
每次采集使用独立目录，汇总时排除证据文件。
可重复传入 `--episode-id EVENT_ID` 选择多个事件。
自定义事件 ID 需提供 `layout` 或 `layout_id` 才能计算布局层置信区间。

## 两个baseline

- RGB Tracker PID：YOLO人物检测＋外观/运动关联＋框控制PID；初始选择最大检测框，
  不向策略提供原目标真值。
- Oracle PID：读取仿真器提供的原目标框/facing，使用同一PID实现及固定配置；
  这是诊断对照，不保证构成性能上界。

仓库不包含学习模型的完整源码或权重。
详见[数据字段](docs/DATA_FORMAT.md)、[评测协议](evaluation/PROTOCOL.md)和[核验范围](docs/RELEASE_STATUS.md)。

## 许可证

自有代码、脚本和可执行配置采用[MIT许可证](LICENSE)。
自建场景、Episode、路径、事件标注、人物描述与相似候选元数据，以及自有文档，
采用[CC BY 4.0许可证](LICENSE-DATA)。两项均允许商业使用，
须按相应条款保留许可声明或署名、注明修改。
具体适用范围与署名格式见[许可说明](docs/LICENSING.md)。

第三方代码、人物资产、Spot机器人及检测器权重保留各自原有许可，
不纳入上述统一授权；下载地址和校验值不代表授予新的第三方资源权利。

## 真实视频案例

[案例索引](qualitative/omtrack_first_person/README.md)收录 OmTrackVLA 的机器狗第一视角视频及轨迹。
标签对应归档时的判定。复核时可使用随附证据重新评分。另见[中文说明](docs/QUALITATIVE_VIDEOS.zh-CN.md)。

公开范围与署名说明：[PUBLICATION](docs/PUBLICATION.md)。
检查范围和适用限制见[仓库核查报告](docs/REPOSITORY_AUDIT.md)。
