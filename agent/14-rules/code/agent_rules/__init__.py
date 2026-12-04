"""规则与配置驱动计算：整数分与舍入、阶梯 / 公式 / 评分卡、结果快照与复算、智能体的配置读取 / 计算 / 复核工具服务
（references/patterns/rules-engine.md）。只依赖 `agent_core`；规则库由调用方注入。"""
from .config_tool import (CalculateParams, Caller, CompareParams, ConfigError, DictRepository, ReadConfigParams, RuleConfigService,
                          select_version)
from .engine import CalcError, RuleVersion, calculate, content_sha, replay, run_golden, validate_content
from .money import allocate, cents_to_yuan, round_to, to_decimal, yuan_to_cents

__all__ = [
    "CalculateParams", "Caller", "CompareParams", "ConfigError", "DictRepository", "ReadConfigParams", "RuleConfigService", "select_version",
    "CalcError", "RuleVersion", "calculate", "content_sha", "replay", "run_golden", "validate_content",
    "allocate", "cents_to_yuan", "round_to", "to_decimal", "yuan_to_cents",
]
