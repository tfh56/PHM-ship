# 技能自进化提示语（迭代级）

你刚完成第 {iter} 轮流式迭代（slice {lo}-{hi}）。读取 12_skill_evolution.csv 与
11_skill_status.csv，决定治理动作并留痕。

规则（SOP，见 SKILL.md §5）：
1. 技能触发率 > 0.5 → 判定过载 → 拆子技能（父ID+a）或门限抬至 0.50
2. macro recall < 0.5 → 判定漏报 → 降门限或扩关键词（写明变更行）
3. F1=1.0 → 先查密度分布（双峰陷阱）再决定是否庆祝
4. 每项变更回写 config/pipeline.yaml + SKILL.md 坑档案（附时间戳）

输出：
治理动作：{拆分/抬门/降门/无}
变更明细：{skill, param, old→new, 理由(数据行)}
下轮预期：{可检验预测}
