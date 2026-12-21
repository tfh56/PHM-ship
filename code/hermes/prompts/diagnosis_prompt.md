# 诊断提示语（切片级故障定位）

对下述切片执行四线索诊断，输出按 system_prompt 规定的格式。

输入参数：
- slice: {slice_id}        # 切片号
- density: {d}             # 净化后告警密度
- sev: {sev}               # 密度分位
- firing_channels: {channels}  # 触发频道（K* 内）

步骤：
1. 按 firing_channels 归家族（temp/pressure/power/bearing/comm/sensor）
2. 查技能门：g_k = 𝟙[κ_k ∧ sev≥θ_k ∧ σ_k≠deleted]（θ 见技能库，预算 3）
3. 取 NP-RCF 评分佐证（tsdb_query: detector_scores）
4. 家族与评分一致 → 置信度"高"；仅单线索 → "中"；矛盾 → "低"并声明分歧
5. 从技能库 response 生成建议动作（不得自创）

模板：
诊断：{家族}异常，切片 {slice_id}，置信度 {H/M/L}
证据：slice={slice_id} | family={family} | ch={top3} | sev={sev:.2f} | skill={SK-xx}
佐证：NP-RCF score={score:.3f}（阈值 {thr}）
建议：{response}
边界：本结论基于 {n_files} 文件 {n_slices} 切片（{coverage}）
