# FIGURES_TABLES — 九图九表配套说明（viz/out/）

每图：`figN_*.svg`（矢量主交付）+ `figN_*.png`（300dpi 嵌入用）+ `tN_*.csv`（数据）。
编号与论文 Fig.1-9 一一对应；t*.csv 为图面数据的机器可读版（EAAI 溯源要求）。

| 图 | 文件 | 论文对应 | 内容 | 数据列（t*.csv） |
|---|---|---|---|---|
| 1 | fig1_funnel | §3.2 / Fig.1 | 两阶段净化漏斗 673→31 + 阶段规则表 | stage, rule, count, delta_count, delta_pct_of_raw, remaining |
| 2 | fig2_linkage_flow | §3.4 / Fig.2 | 三段流守恒：报警家族→技能门→响应动作 | node, value |
| 3 | fig3_architecture | §4.1 / Fig.3 | HiTAG-Diag 四层架构（数据→标签→检测→智能体） | layer, components, role |
| 4 | fig4_divergence | §5.2 / Fig.4 | 全程密度+双标签时间线（Y_O vs Y_F 分歧） | slice, block, density_all, density_purified, label_O, label_F |
| 5 | fig5_purify_effect | §5.3 / Fig.5 | 净化对检测器的作用（变体×标签分组条） | variant, label, threshold, macro_f1, f1_pos, f1_neg, auc, f1_ci95 |
| 6 | fig6_cv_auc | §5.4 / Fig.6 | 五折分块 CV AUC（NP vs unsup，折 5 反转如实绘出） | fold, n_test, normal_profile, unsupervised |
| 7 | fig7_skill_evolution | §5.5 / Fig.7 | 技能自进化：触发量+macro F1+治理标注 | iteration, slice_range, slices, skills, gate, triggers, macro_p/r/f1, policy |
| 8 | fig8_sunburst | §5.5 / Fig.8 | 技能触发层级环图（家族→技能→触发量） | family, skill, triggers |
| 9 | fig9_perturbation | §5.6 / Fig.9 | 单报警扰动审计：(a) ΔF1 (b) 删除后正类召回 | channel, family, fires, tau_refit, f1 orig/del, delta, recall |

## 表格（结论表，CSV 交付）

管线编号表 03/06/08/11/12/13/14 即论文 Table 2-6 的数据对应（见 DATA_SPEC §2）：
- Table 1 术语对齐 → 01_channel_census（频道名即术语）
- Table 2 语义故障家族 → 04_kept_channels
- Table 3 部署折指标 → 08_detection_metrics（CI 在 f1_ci95 列）
- Table 4 五折 CV → 14_cv_auc
- Table 5 技能进化 → 12_skill_evolution
- Table 6 扰动审计 → 13_perturbation_audit

## 重绘

```bash
python3 viz/run_all_viz.py            # 全部九图（数据就位时 <2 分钟）
# 单图: python3 -c "import sys; sys.path[:0]=['viz','pipeline','']; \
#        import run_all_viz as V; V.fig6()"
```

## 修改规范

- 改数据 → 只改 data/out/ 编号 CSV → 重跑 viz（图随数走，禁手改 SVG）
- 改样式 → viz/run_all_viz.py 顶部 CB 色板 / rcParams
- 新增图 → 沿用 common.save()（自动双格式+数据 CSV+.prov）
