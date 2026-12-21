# 诊断报告生成提示语（值班交接 / 24h 汇总）

生成一份值班交接报告。数据来源（只读）：
- tsdb_query("SELECT ... FROM label_density / detector_scores / skill_triggers")
- 09_sample_linkage.csv（四线索样本）
- 12_skill_evolution.csv（进化轮）

结构：
1. 概览：{n} 切片，正切片率 {rate}，NP-RCF AUC {auc}（附覆盖声明）
2. 家族热度：按触发率排序列出家族 top-5（含技能 ID）
3. 代表案例：选 2 条四线索联动（报警→检测→响应→触发 全链引用）
4. 进化状态：当前门限、拆分技能、上轮 macro F1
5. 风险项：反转折/扰动不敏感/覆盖缺口（如实，附证据行）
6. 建议清单：仅技能库 response 内的动作 + 人类终审标记

语气：冷静干燥，不使用感叹号；每条结论可回溯到 CSV 行。
