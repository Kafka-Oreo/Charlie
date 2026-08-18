#!/usr/bin/env python3
"""
日内冲高回落风险判别 -- 评分计算脚本

输入: JSON文件，包含各维度的布尔型判定字段
输出: JSON格式的各维度得分、总分、信号灯、风险等级、超级高危组合命中数

用法:
  python scripts/calculate_score.py --input data.json
  echo '{"d1":{...}}' | python scripts/calculate_score.py --stdin
"""

import argparse
import json
import sys


def score_dimension1(d1):
    """维度1: 技术量价+筹码套牢风险 (0-2分)"""
    score = 0.0
    details = []

    basic_items = [
        ("touching_pressure", "触碰关键压力位"),
        ("bias_overbought", "BIAS乖离超买"),
        ("frequent_upper_shadow", "近3日频繁长上影"),
        ("rsi_overbought", "RSI超买"),
        ("macd_divergence_60m", "60分钟MACD顶背离"),
        ("shrinking_volume_spike", "缩量冲高"),
        ("volume_stagnation", "放量滞涨"),
    ]

    for key, desc in basic_items:
        if d1.get(key, False):
            score += 0.5
            details.append(f"[+0.5] {desc}")

    if d1.get("price_volume_double_divergence", False):
        score += 0.5
        details.append("[+0.5] 双重顶背离必杀形态(量价同时弱于前高)")

    if d1.get("chip_trapped_position", False):
        if d1.get("chip_trapped_shrinking_volume", False):
            score += 1.0
            details.append("[+1.0] 精准套牢盘打击(缩量触及60日断崖长阴位)")
        else:
            score += 0.5
            details.append("[+0.5] 触及套牢位但量能尚可")

    score = min(score, 2.0)
    return round(score, 1), details


def score_dimension2(d2):
    """维度2: 外围联动风险 (0-1.5分)"""
    score = 0.0
    details = []

    if d2.get("japan_kospi_pullback", False):
        score += 0.5
        details.append("[+0.5] 日韩科技冲高回落跳水")

    if d2.get("us_mapping_weak", False):
        score += 0.5
        details.append("[+0.5] 美股映射标的走弱")

    if d2.get("a50_weak", False) or d2.get("rmb_depreciation", False):
        score += 0.5
        parts = []
        if d2.get("a50_weak", False):
            parts.append("A50转弱")
        if d2.get("rmb_depreciation", False):
            parts.append("人民币贬值")
        details.append(f"[+0.5] {'+'.join(parts)}压制北向")

    score = min(score, 1.5)
    return round(score, 1), details


def score_dimension3(d3):
    """维度3: 多结构资金风险 (0-2.5分)"""
    score = 0.0
    details = []

    items = [
        ("spike_explosive_outflow", "冲高瞬间切片爆量出货(占全日流出>40%)"),
        ("institution_retail_reversal", "机构大户兑现+散户接盘"),
        ("stock_red_sector_outflow", "个股红盘但板块资金净流出"),
        ("northbound_passive", "北向被动接盘+内资出逃"),
        ("structural_deterioration", "全日总资金结构性恶化"),
    ]

    for key, desc in items:
        if d3.get(key, False):
            score += 0.5
            details.append(f"[+0.5] {desc}")

    score = min(score, 2.5)
    return round(score, 1), details


def score_dimension4(d4):
    """维度4: 板块核心联动风险 (0-2分)"""
    score = 0.0
    details = []

    if d4.get("stock_strong_core_weak", False):
        score += 0.5
        details.append("[+0.5] 个股强但中军走弱分化")

    if d4.get("high_elastic_pullback", False):
        score += 0.5
        details.append("[+0.5] 弹性高标回落/上影")

    if d4.get("collective_upper_shadow", False):
        score += 1.0
        details.append("[+1.0] 板块核心集体上影回落")

    if d4.get("sector_break_rate_high", False):
        score += 0.5
        details.append("[+0.5] 赛道炸板率升高")

    if d4.get("sector_severe_divergence", False):
        score += 0.5
        details.append("[+0.5] 板块状态严重分化/多数冲高回落")

    score = min(score, 2.0)
    return round(score, 1), details


def score_dimension5(d5):
    """维度5: 消息舆情小作文风险 (0-1分)"""
    score = 0.0
    details = []

    if d5.get("consensus_overheat", False):
        score += 1.0
        details.append("[+1.0] 全网吹票一致性过热(直接上限)")
    else:
        if d5.get("positive_realized", False):
            score += 0.5
            details.append("[+0.5] 利好落地兑现")
        if d5.get("negative_rumor", False):
            score += 0.5
            details.append("[+0.5] 盘中隐性利空传闻扩散")

    score = min(score, 1.0)
    return round(score, 1), details


def score_dimension6(d6):
    """维度6: 大盘流动性+ETF对冲高阶风险 (0-1分)"""
    score = 0.0
    details = []

    items = [
        ("if_discount_expanding", "IF持续贴水且贴水扩大"),
        ("gc001_high", "GC001逆回购走高资金紧张"),
        ("style_rotation", "市场高低切换(高位科技失血)"),
        ("etf_discount_expanding", "行业ETF由溢价转持续折价"),
    ]

    for key, desc in items:
        if d6.get(key, False):
            score += 0.5
            details.append(f"[+0.5] {desc}")

    score = min(score, 1.0)
    return round(score, 1), details


def score_bonuses(d1, d6, d7):
    """高阶隐性加成 (0-3分)"""
    bonus = 0.0
    details = []

    # 加成1: 精准筹码套牢打击 (0.5-1分)
    if d1.get("chip_trapped_position", False) and d1.get("chip_trapped_shrinking_volume", False):
        bonus += 1.0
        details.append("[+1.0] 加成1: 精准筹码套牢打击(解套即跑+程序化砸盘)")
    elif d1.get("chip_trapped_position", False):
        bonus += 0.5
        details.append("[+0.5] 加成1: 接近套牢关键位，抛压风险")

    # 加成2: 逆势抗跌补跌高危形态 (+1分)
    if d7.get("resistant_to_drop", False) and d7.get("resistant_capital_outflow", False):
        bonus += 1.0
        details.append("[+1.0] 加成2: 逆势抗跌补跌高危(护盘诱多+资金暗流出)")

    # 加成3: ETF折价对冲确认 (+0.5分)
    if d6.get("etf_discount_expanding", False):
        bonus += 0.5
        details.append("[+0.5] 加成3: ETF折价对冲确认(机构批量做板块对冲)")

    bonus = min(bonus, 3.0)
    return round(bonus, 1), details


def determine_signal(d1_score, d1, d3_score, d3, d5_score, d5, d7, bonus_details):
    """判定红黄牌信号灯"""
    danger_signals = 0
    signal_details = []

    # 信号1: 维度3切片资金高危
    if d3.get("spike_explosive_outflow", False):
        danger_signals += 1
        signal_details.append("切片资金爆量出货")

    # 信号2: 高阶加成2逆势补跌
    if d7.get("resistant_to_drop", False) and d7.get("resistant_capital_outflow", False):
        danger_signals += 1
        signal_details.append("逆势抗跌补跌(护盘诱多)")

    # 信号3: 维度5吹票高潮+利好兑现叠加
    if d5.get("consensus_overheat", False) and d5.get("positive_realized", False):
        danger_signals += 1
        signal_details.append("吹票高潮+利好兑现叠加")

    # 信号4: 维度1双重顶背离+套牢盘叠加
    if d1.get("price_volume_double_divergence", False) and d1.get("chip_trapped_position", False):
        danger_signals += 1
        signal_details.append("双重顶背离+套牢盘叠加")

    if danger_signals >= 2:
        return "red", danger_signals, signal_details
    elif danger_signals == 1 or d1_score >= 1.5 or d3_score >= 1.5:
        return "yellow", danger_signals, signal_details
    else:
        return "green", danger_signals, signal_details


def check_super_dangerous(d1, d3, d5, d6, d7):
    """检查超级高危组合命中数"""
    count = 0
    combos = []

    # 1. 缩量新高+MACD量价双背离+套牢压力
    if (d1.get("shrinking_volume_spike", False) and
            d1.get("price_volume_double_divergence", False) and
            d1.get("chip_trapped_position", False)):
        count += 1
        combos.append("缩量新高+量价双背离+套牢压力")

    # 2. 冲高瞬间切片资金集中爆量出货
    if d3.get("spike_explosive_outflow", False):
        count += 1
        combos.append("冲高瞬间切片资金集中爆量出货")

    # 3. 大盘急跌时刻意抗跌+虚强实弱+资金暗流出
    if (d7.get("resistant_to_drop", False) and
            d7.get("resistant_capital_outflow", False)):
        count += 1
        combos.append("逆势抗跌+虚强实弱+资金暗流出")

    # 4. 个股独立冲高+板块资金流出+ETF持续折价
    if (d3.get("stock_red_sector_outflow", False) and
            d6.get("etf_discount_expanding", False)):
        count += 1
        combos.append("个股独立冲高+板块资金流出+ETF折价")

    # 5. 小作文吹票高潮+利好落地兑现
    if (d5.get("consensus_overheat", False) and
            d5.get("positive_realized", False)):
        count += 1
        combos.append("吹票高潮+利好兑现")

    return count, combos


def main():
    parser = argparse.ArgumentParser(description="日内冲高回落风险判别评分脚本")
    parser.add_argument("--input", type=str, help="JSON输入文件路径")
    parser.add_argument("--stdin", action="store_true", help="从stdin读取JSON")
    args = parser.parse_args()

    if args.stdin:
        raw = sys.stdin.read()
    elif args.input:
        with open(args.input, "r", encoding="utf-8") as f:
            raw = f.read()
    else:
        parser.error("必须指定 --input <file> 或 --stdin")

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        print(json.dumps({"error": f"JSON解析失败: {str(e)}"}, ensure_ascii=False))
        sys.exit(1)

    d1 = data.get("d1", {})
    d2 = data.get("d2", {})
    d3 = data.get("d3", {})
    d4 = data.get("d4", {})
    d5 = data.get("d5", {})
    d6 = data.get("d6", {})
    d7 = data.get("d7", {})

    # 各维度评分
    d1_score, d1_details = score_dimension1(d1)
    d2_score, d2_details = score_dimension2(d2)
    d3_score, d3_details = score_dimension3(d3)
    d4_score, d4_details = score_dimension4(d4)
    d5_score, d5_details = score_dimension5(d5)
    d6_score, d6_details = score_dimension6(d6)

    # 高阶加成
    bonus_score, bonus_details = score_bonuses(d1, d6, d7)

    # 基础分合计
    base_score = d1_score + d2_score + d3_score + d4_score + d5_score + d6_score
    base_score = round(min(base_score, 10.0), 1)

    # 总分(含加成，封顶10)
    total_score = round(min(base_score + bonus_score, 10.0), 1)

    # 信号灯
    signal, danger_count, signal_details = determine_signal(
        d1_score, d1, d3_score, d3, d5_score, d5, d7, bonus_details
    )

    # 超级高危组合
    super_count, super_combos = check_super_dangerous(d1, d3, d5, d6, d7)

    # 风险等级
    if total_score > 7:
        risk_level = "极危形态"
        risk_desc = "尾盘/下午暴力跳水概率>75%，极危形态，禁止追高，立即分批止盈"
    elif total_score > 5:
        risk_level = "高危"
        risk_desc = "冲高回落概率偏高，需分批止盈、禁止追高"
    else:
        risk_level = "低风险"
        risk_desc = "冲高回落概率低，承接健康，无午后跳水风险"

    signal_map = {"green": "绿灯", "yellow": "黄牌", "red": "红牌"}

    result = {
        "target": data.get("target", ""),
        "observation_time": data.get("observation_time", ""),
        "dimensions": {
            "d1_技术量价筹码": {"score": d1_score, "max": 2.0, "details": d1_details},
            "d2_外围联动": {"score": d2_score, "max": 1.5, "details": d2_details},
            "d3_资金结构": {"score": d3_score, "max": 2.5, "details": d3_details},
            "d4_板块联动": {"score": d4_score, "max": 2.0, "details": d4_details},
            "d5_消息舆情": {"score": d5_score, "max": 1.0, "details": d5_details},
            "d6_流动性ETF": {"score": d6_score, "max": 1.0, "details": d6_details},
        },
        "base_score": base_score,
        "bonuses": {"score": bonus_score, "max": 3.0, "details": bonus_details},
        "total_score": total_score,
        "total_max": 10.0,
        "signal": signal_map.get(signal, signal),
        "danger_signals": danger_count,
        "danger_details": signal_details,
        "super_dangerous": {
            "hit_count": super_count,
            "combos": super_combos,
            "triggered": super_count >= 2,
        },
        "risk_level": risk_level,
        "risk_description": risk_desc,
    }

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
