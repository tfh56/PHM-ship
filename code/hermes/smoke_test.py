# -*- coding: utf-8 -*-
"""MCP 冒烟测试：python3 hermes/smoke_test.py（直调 14 工具中的关键 6 个）"""
import sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, 'hermes'), os.path.join(ROOT, 'pipeline'), os.path.join(ROOT, 'viz')]
import mcp_server as S
print('1 funnel:', S.funnel()[:150].replace('\n', ' '))
print('2 label_report:', S.label_report()[:150].replace('\n', ' '))
print('3 detection:', S.detection_metrics()[:150].replace('\n', ' '))
print('4 skill_status:', S.skill_status()[:150].replace('\n', ' '))
print('5 tsdb:', S.tsdb_query('SELECT skill, triggers FROM skill_status ORDER BY triggers DESC LIMIT 3')[:120].replace('\n', ' '))
print('6 perturbation:', S.perturbation_audit()[:120].replace('\n', ' '))
print('OK')
