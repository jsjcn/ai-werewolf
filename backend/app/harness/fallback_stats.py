"""
Fallback统计模块 - 记录LLM验证管道中各层拦截情况
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

InterceptionLayer = Literal[
    "json_parse",           # SchemaValidator JSON解析失败
    "schema_validation",    # Pydantic Schema验证失败
    "permission_hook",      # 权限钩子拦截（提到禁止身份）
    "public_isolation",     # 公开发言信息隔离检查失败
    "wolf_coordination",    # 狼队协调策略冲突
    "rule_validation",      # 游戏规则验证失败
]


class FallbackStats:
    """
    Fallback统计器 - 跨局累计统计

    统计各验证层的拦截次数和比例，数据持久化到文件
    """

    def __init__(self, stats_file: str = "fallback_stats.json"):
        self.stats_file = Path(stats_file)
        self.stats: dict[InterceptionLayer, int] = {
            "json_parse": 0,
            "schema_validation": 0,
            "permission_hook": 0,
            "public_isolation": 0,
            "wolf_coordination": 0,
            "rule_validation": 0,
        }
        self.total_llm_calls = 0
        self.total_fallback_used = 0
        self._load()

    def _load(self) -> None:
        """从文件加载统计数据"""
        if self.stats_file.exists():
            try:
                data = json.loads(self.stats_file.read_text(encoding="utf-8"))
                self.stats = data.get("stats", self.stats)
                self.total_llm_calls = data.get("total_llm_calls", 0)
                self.total_fallback_used = data.get("total_fallback_used", 0)
            except Exception:
                pass  # 文件损坏时使用默认值

    def _save(self) -> None:
        """保存统计数据到文件"""
        data = {
            "stats": self.stats,
            "total_llm_calls": self.total_llm_calls,
            "total_fallback_used": self.total_fallback_used,
        }
        self.stats_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def record_llm_call(self, fallback_used: bool, interception_layer: InterceptionLayer | None = None) -> None:
        """
        记录一次LLM调用

        Args:
            fallback_used: 是否使用了fallback
            interception_layer: 如果使用了fallback，在哪一层被拦截
        """
        self.total_llm_calls += 1

        if fallback_used:
            self.total_fallback_used += 1
            if interception_layer:
                self.stats[interception_layer] += 1

        self._save()

    def get_report(self) -> str:
        """
        生成统计报告

        Returns:
            格式化的统计报告字符串
        """
        if self.total_llm_calls == 0:
            return "暂无统计数据"

        fallback_rate = (self.total_fallback_used / self.total_llm_calls) * 100

        lines = [
            "=" * 60,
            "Fallback拦截统计报告（跨局累计）",
            "=" * 60,
            f"总LLM调用次数: {self.total_llm_calls}",
            f"总Fallback次数: {self.total_fallback_used}",
            f"Fallback使用率: {fallback_rate:.2f}%",
            "",
            "各层拦截详情:",
            "-" * 60,
        ]

        # 按拦截次数排序
        sorted_layers = sorted(self.stats.items(), key=lambda x: x[1], reverse=True)

        for layer, count in sorted_layers:
            if self.total_fallback_used > 0:
                percentage = (count / self.total_fallback_used) * 100
            else:
                percentage = 0.0

            layer_name = self._layer_name(layer)
            lines.append(f"  {layer_name:20s}: {count:4d} 次 ({percentage:5.1f}%)")

        lines.append("=" * 60)
        return "\n".join(lines)

    def _layer_name(self, layer: InterceptionLayer) -> str:
        """获取层的中文名称"""
        names = {
            "json_parse": "JSON解析",
            "schema_validation": "Schema验证",
            "permission_hook": "权限钩子",
            "public_isolation": "信息隔离",
            "wolf_coordination": "狼队协调",
            "rule_validation": "规则验证",
        }
        return names.get(layer, layer)

    def reset(self) -> None:
        """重置所有统计数据（慎用）"""
        self.stats = {k: 0 for k in self.stats}
        self.total_llm_calls = 0
        self.total_fallback_used = 0
        self._save()


# 全局单例
_global_stats: FallbackStats | None = None


def get_stats() -> FallbackStats:
    """获取全局统计实例"""
    global _global_stats
    if _global_stats is None:
        _global_stats = FallbackStats()
    return _global_stats
