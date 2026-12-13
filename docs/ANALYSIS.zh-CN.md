# 离线分析指南

[English](ANALYSIS.md) · [评测协议](../evaluation/PROTOCOL.md) · [数据字段](DATA_FORMAT.md)

在仓库根目录运行命令，将大写占位符替换为自己的文件或目录。准备好 Python 和 NumPy 即可，无需启动 Habitat 或模型推理。每个结果目录只放一次运行的最终记录，每个回合或事件一份 JSON。汇总文件应保存在输入目录之外。

## 按参考标注筛选 STT 完整回合

```bash
python evaluation/aggregate_results.py STT_DIR --task stt --stt-subset marked
```

工具按回合 ID 读取固定 STT 数据中的 `info.eovt_generation.potential_occlusion.occlusion_class`。

| 参数 | 纳入范围 |
| --- | --- |
| `full` | 全部固定回合，用于检查覆盖情况 |
| `marked` | `transient` 与 `occluded` 的并集 |
| `clear`、`transient`、`occluded` | 对应类别的完整回合 |

每个回合只贡献一次 SR、TR 和 CR，不按遮挡事件数加权。分组依据是离线参考标注，与策略执行时是否发生丢失无关。

请同时检查实际回合数 `episodes`、预期回合数 `expected_episodes` 和缺失列表 `missing_episode_ids`。缺失回合不进入实测分母。重复 ID、未知 ID、不可读文件或入选回合指标不完整会使分组统计停止。使用自定义 ID 时请省略 `--stt-subset`。

## OR 时间判定与原生任务结局

```bash
python evaluation/score_or_ic.py or FRAMES.jsonl.gz \
  --native-result RESULT.json --projection-source rendered --output OR_DIR/EVENT.json
python evaluation/aggregate_results.py OR_DIR --task or
```

参考遮挡区间用于选取事件。执行时是否丢失目标，由策略视角下的目标像素决定。记目标可见像素数为 P，画面总像素数为 A，同步的目标完整投影像素数为 Q。

1. **确认丢失**。当 `P ≥ max(16, ceil(0.001 × A))` 持续 0.20 秒后，首次连续 0.15 秒低于该阈值即确认丢失。以这段不可见区间的第一帧为丢失起点。每个事件只评定第一次丢失。
2. **确认可见机会**。丢失确认后，要求 `0.003 ≤ P/A ≤ 0.40`、`P/Q ≥ 0.25` 且距离在 0.8 至 8 米之间，三个条件同时持续 0.20 秒。
3. **确认恢复**。目标可见、距离不超过 3 米、`3000/(384 × 384) < P/A < 0.30` 且无碰撞，持续 0.40 秒。跟随可从可见机会的起点计时，两个持续时间条件都满足时确认恢复。

从丢失起点起最多观察 4 秒，碰撞或原生任务终止会提前结束窗口。相邻仿真时间戳间隔超过 0.20 秒时，连续时长重新计时。RSR、VOR 的分母均为已确认丢失的事件数，CRR 的分母为已确认可见机会的事件数。详见[判定代码](../evaluation/or_current.py)。

- 帧序列支持 JSONL、JSON 数组或包含 `records` 或 `frames` 的 JSON 对象，也可使用 gzip 压缩。每帧提供从零开始连续的 `step`、严格递增的仿真时间 `simulation_time_s` 或 `world_time_s`，以及 `image_width`、`image_height`、`target_pixels`、`target_distance_m` 和 `collision`。
- 还需提供同步的目标完整投影像素数 `Q` 或可见比例 `target_visibility_ratio`。同时提供时优先使用 `Q`。若记录了 `P`，它必须与 `target_pixels` 一致。`Q=0` 表示该帧无观察机会，`Q=null` 表示证据缺失。`--projection-source` 可标记直接渲染 `rendered` 或离线重建 `reconstructed`。该参数只记录来源。使用重建投影时应提前完成校正，合并前另行核对可比性。
- `--native-result` 读取含事件 ID 和 `native` 对象的 JSON。也可将 `native` 与 `records` 放在同一对象中。原生信息包括终止步 `step`、可选时间 `time_s`、状态 `status` 和成功标记 `success`。成功标记取二值或 `null`。若采集延续至任务结束之后，请记录原生终止步。终止位置冲突时程序报错。提前截断且结局未确定的记录保留为删失，已确认的恢复仍然有效。

`mrs` 以步为单位。`mrt_s` 仅对已恢复事件计算从丢失起点到恢复确认的仿真时间差均值。原生成功率以全部已解析事件为分母，包括未丢失事件。存在未知结局时，`native_sr_pct` 为 `null`，同时给出未知数 `native_unknown` 和成功率范围 `native_sr_bounds_pct`。缺少整个结果文件的事件需要另行核查覆盖情况。

## IC 如何判断是否仍在跟随原目标

1. **筛选 Same**。检查正常结束、碰撞和近距离接触、末帧距离与朝向、末段 0.48 秒内的稳定跟随，以及双方实际移动距离。Same 不合格时，该事件的三次 Similar 均不进入分母。
2. **判断 Similar**。从干扰者实际激活时刻开始，用加权 DTW、离散 Fréchet 距离、终点、路程和朝向比较完整轨迹。原目标运动发生明显变化时，改用机器人对原目标的距离、朝向和持续跟随时间判定。
3. **解释标签**。`follow_original_target` 表示行为证据支持继续跟随原目标。碰撞、丢失、持续偏向干扰者或跟随条件未满足均可得到 `failure`。其中 `F_DISTRACTOR_POSE` 专指末段持续偏向干扰者。OTPR 不参与判定。

[详细规则](../evaluation/PROTOCOL.md#ic-qualify-same-before-judging-similar)给出了轨迹和姿态阈值。[字段说明](DATA_FORMAT.md)列出身份与终止信息的填写方式。

## IC 多模型共同 Same 比较

```bash
python evaluation/compare_ic.py --run A IC_DIR_A --run B IC_DIR_B
```

每增加一个参与者，追加一组 `--run 名称 目录`。各组须覆盖相同的事件集合。程序每次重新计算各组 Same 合格事件的交集，并核对共同事件的原目标和三名干扰者的配置顺序。每个合格事件都要有三条有效的 Similar 二元标签。

评分时通过 `same.actor_name` 或顶层 `original_id` 提供原目标，按顺序为每个 Similar 提供 `actor_name` 或 `candidate_id`。若结果中缺少身份字段，基线工具可通过运行目录内的 IC 证据恢复身份信息，程序会核对 SHA-256 和事件 ID。

`own` 表示各组自己的合格集，`common` 对应共同集合 `common_event_ids`。两者均分开报告 Same 合格事件数、Similar 试验数、跟随原目标次数和保持比例。分母为空时比例为 `null`。单次失败不能直接判定为身份切换。

## 核验目标路线

```bash
python evaluation/audit_route.py ROUTE_AUDIT.json TRACE.jsonl.gz
```

输入单个回合的路线审计 JSON 和物理更新后的实际轨迹。路线需包含原始有序顶点 `target_routes[路段][顶点][XYZ]`。仅凭目标点或最终得分文件无法还原路线。

轨迹支持 JSONL 和 JSONL.gz。每行包含 `target.position`、`route.arc_length_3d_m`、`route.vertex_hits` 和 `route.route_finished`。也可使用扁平格式，将实测位置记为 `actual`，其余三个字段去掉 `route.` 前缀。

程序从起点核对进度、逐顶点经过顺序、实际位置和完成标记。严格回放的 XYZ 工程容差默认为 2e-5 米，可用 `--tolerance-m` 指定。报告另列 XZ 偏差和 Y 高度偏差。该检查不能证明脚部接触，也不规定通用高度容差。

策略提前终止时，已执行的路线前缀仍可能有效。请分别读取 `independent_prefix_valid` 和 `independent_complete`。轨迹无效会报错退出。策略表现和证据采集完整性需要单独判断。
