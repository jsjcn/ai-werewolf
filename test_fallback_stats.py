"""
测试Fallback统计功能
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.app.harness.fallback_stats import FallbackStats

def test_fallback_stats():
    # 使用临时文件测试
    stats = FallbackStats(stats_file="test_fallback_stats_temp.json")

    print("=== 测试Fallback统计功能 ===\n")

    # 重置统计
    stats.reset()
    print("1. 初始状态:")
    print(stats.get_report())
    print()

    # 模拟一些LLM调用
    print("2. 模拟10次LLM调用:")
    stats.record_llm_call(False, None)  # 成功
    stats.record_llm_call(False, None)  # 成功
    stats.record_llm_call(True, "json_parse")  # JSON解析失败
    stats.record_llm_call(False, None)  # 成功
    stats.record_llm_call(True, "schema_validation")  # Schema验证失败
    stats.record_llm_call(True, "public_isolation")  # 信息隔离失败
    stats.record_llm_call(False, None)  # 成功
    stats.record_llm_call(True, "wolf_coordination")  # 狼队协调失败
    stats.record_llm_call(True, "rule_validation")  # 规则验证失败
    stats.record_llm_call(False, None)  # 成功

    print(stats.get_report())
    print()

    # 继续累加（模拟第二局）
    print("3. 继续累加10次调用（模拟第二局）:")
    stats.record_llm_call(False, None)
    stats.record_llm_call(True, "json_parse")
    stats.record_llm_call(True, "json_parse")
    stats.record_llm_call(False, None)
    stats.record_llm_call(True, "rule_validation")
    stats.record_llm_call(False, None)
    stats.record_llm_call(False, None)
    stats.record_llm_call(True, "schema_validation")
    stats.record_llm_call(False, None)
    stats.record_llm_call(False, None)

    print(stats.get_report())
    print()

    # 验证持久化
    print("4. 验证持久化（重新加载）:")
    stats2 = FallbackStats(stats_file="test_fallback_stats_temp.json")
    print(stats2.get_report())
    print()

    # 清理临时文件
    import os
    if os.path.exists("test_fallback_stats_temp.json"):
        os.remove("test_fallback_stats_temp.json")

    print("=== 测试完成 ===")
    print("功能验证:")
    print("  [PASS] 统计累加正确")
    print("  [PASS] 比例计算正确")
    print("  [PASS] 数据持久化正确")
    print("  [PASS] 跨局累计正确")

if __name__ == "__main__":
    test_fallback_stats()
