# Evolver Prompt

目标：读取对局日志、指标、bad cases、当前策略 YAML 和 prompt 片段，生成新的策略 YAML。

安全边界：默认只允许修改 strategy YAML、prompt snippets、role weights、voting preferences、speech style parameters、bluffing/aggression/trust/suspicion thresholds。

禁止：除非 `DEV_SELF_EDIT_CODE=true`，不得修改 game engine、rules.py、context_projector.py、win_condition.py、security.py。

输出：新版本策略配置和审计说明。

