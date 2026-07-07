# Fallback拦截统计功能说明

## 功能概述

新增了跨局累计的Fallback拦截统计功能，用于分析LLM验证管道中各层的拦截情况。

## 验证管道层级

LLM输出经过以下6层验证：

1. **JSON解析** (`json_parse`) - SchemaValidator解析JSON
2. **Schema验证** (`schema_validation`) - Pydantic模型验证
3. **权限钩子** (`permission_hook`) - 检查是否提到禁止身份
4. **信息隔离** (`public_isolation`) - 公开发言不能包含私有信息
5. **狼队协调** (`wolf_coordination`) - 狼人投票必须协调一致
6. **规则验证** (`rule_validation`) - 游戏规则合法性检查

## 统计特性

- **跨局累计**：统计数据不会在游戏结束时重置，持续累加
- **自动保存**：数据持久化到 `fallback_stats.json` 文件
- **实时更新**：每10次LLM调用自动打印统计报告
- **详细分析**：显示每层拦截次数和占比

## 查看统计报告

### 方法1：控制台输出

后端会在每10次LLM调用后自动打印报告到控制台：

```
============================================================
Fallback拦截统计报告（跨局累计）
============================================================
总LLM调用次数: 50
总Fallback次数: 8
Fallback使用率: 16.00%

各层拦截详情:
------------------------------------------------------------
  JSON解析              :    3 次 ( 37.5%)
  规则验证                :    2 次 ( 25.0%)
  Schema验证            :    2 次 ( 25.0%)
  狼队协调                :    1 次 ( 12.5%)
  信息隔离                :    0 次 (  0.0%)
  权限钩子                :    0 次 (  0.0%)
============================================================
```

### 方法2：API查询

访问统计API端点：

```bash
curl http://localhost:8000/api/games/stats/fallback
```

返回JSON格式：

```json
{
  "total_llm_calls": 50,
  "total_fallback_used": 8,
  "fallback_rate": 16.0,
  "interception_stats": {
    "json_parse": 3,
    "schema_validation": 2,
    "permission_hook": 0,
    "public_isolation": 0,
    "wolf_coordination": 1,
    "rule_validation": 2
  },
  "report": "..."
}
```

### 方法3：查看统计文件

直接查看项目根目录下的 `fallback_stats.json` 文件。

## 统计数据解读

### Fallback使用率

- **< 10%**：优秀，LLM输出质量很高
- **10-20%**：良好，大部分输出符合要求
- **20-30%**：一般，需要关注LLM提示词质量
- **> 30%**：较差，建议优化提示词或验证逻辑

### 各层拦截占比

通过占比可以识别主要问题：

- **JSON解析高**：LLM输出格式不规范，可能需要：
  - 在提示词中强调JSON格式
  - 使用JSON mode（已启用）
  - 检查智能JSON提取是否正常工作

- **Schema验证高**：字段名或类型错误，可能需要：
  - 在提示词中明确字段定义
  - 提供更多示例
  - 检查Schema定义是否合理

- **规则验证高**：LLM不理解游戏规则，可能需要：
  - 在提示词中强调规则约束
  - 提供当前可选目标列表
  - 增加规则说明的清晰度

- **狼队协调高**：狼人投票不一致，可能需要：
  - 优化狼队记忆系统
  - 在提示词中强调团队协调
  - 检查策略传递是否正确

- **信息隔离高**：公开发言泄露私有信息，可能需要：
  - 优化信息隔离策略
  - 在提示词中强调信息保密
  - 检查declassified_facts是否正确

## 改进效果预期

### 智能JSON提取改进后

预期效果：
- JSON解析失败率：从 ~15% 降低到 ~5%
- 整体Fallback使用率：降低 5-10 个百分点

### 持续优化方向

1. 如果JSON解析仍然较高：继续优化提取策略
2. 如果Schema验证较高：优化提示词中的字段说明
3. 如果规则验证较高：在提示词中提供可选目标列表
4. 如果狼队协调较高：优化狼队记忆和策略传递

## 重置统计数据

如果需要重置统计数据（慎用）：

```python
from backend.app.harness.fallback_stats import get_stats

stats = get_stats()
stats.reset()
```

或直接删除 `fallback_stats.json` 文件。

## 技术实现

- **统计模块**：`backend/app/harness/fallback_stats.py`
- **集成位置**：`backend/app/harness/agent_runner.py` 的 `decide()` 方法
- **数据文件**：项目根目录 `fallback_stats.json`
- **API端点**：`GET /api/games/stats/fallback`

## 注意事项

1. 统计数据仅在 `use_llm=True` 时记录
2. 数据持久化到文件，重启服务不会丢失
3. 每10次调用打印一次报告，避免刷屏
4. 统计数据跨局累计，可以观察长期趋势
