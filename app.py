import json
from datetime import datetime

import streamlit as st


st.set_page_config(
    page_title="企业财务三位一体健康体检",
    layout="wide",
)


NOT_APPLICABLE = "不适用"
INFINITY_TEXT = "无穷大"
CHECK_INPUT_TEXT = "请检查输入数据"
BREAK_EVEN_INFINITY_WARNING = "固定成本无法覆盖，保本点无穷大，经营风险极高，请检查输入数据"


def is_number(value):
    return isinstance(value, (int, float))


def safe_divide(numerator, denominator, invalid_value=NOT_APPLICABLE):
    if not is_number(numerator) or not is_number(denominator):
        return invalid_value
    if denominator <= 0:
        return invalid_value
    return numerator / denominator


def format_percent(value):
    if value is None:
        return f"{NOT_APPLICABLE}（{CHECK_INPUT_TEXT}）"
    if isinstance(value, str):
        return f"{value}（{CHECK_INPUT_TEXT}）" if value in [NOT_APPLICABLE, INFINITY_TEXT] else value
    return f"{value * 100:.2f}%"


def format_number(value):
    if value is None:
        return f"{NOT_APPLICABLE}（{CHECK_INPUT_TEXT}）"
    if isinstance(value, str):
        return f"{value}（{CHECK_INPUT_TEXT}）" if value in [NOT_APPLICABLE, INFINITY_TEXT] else value
    return f"{value:.2f}"


def rerun_app():
    if hasattr(st, "rerun"):
        st.rerun()
    else:
        st.experimental_rerun()


def reset_to_start():
    st.session_state.report_ready = False
    st.session_state.markdown_report = ""
    st.session_state.calculation_result = None
    rerun_app()


def apply_report_style():
    st.markdown(
        """
        <style>
        div[data-testid="stMarkdownContainer"] h1,
        div[data-testid="stMarkdownContainer"] h2,
        div[data-testid="stMarkdownContainer"] h3 {
            font-family: "STSong", "华文宋体", "SimSun", serif !important;
            font-size: 14pt !important;
            font-weight: 700 !important;
            line-height: 1.6 !important;
        }

        div[data-testid="stMarkdownContainer"] p,
        div[data-testid="stMarkdownContainer"] li,
        div[data-testid="stMarkdownContainer"] strong {
            font-family: "STSong", "华文宋体", "SimSun", serif !important;
            font-size: 12pt !important;
            line-height: 1.8 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def validate_inputs(
    revenue,
    net_profit,
    operating_cost,
    total_assets,
    owner_equity,
    accounts_receivable,
    inventory,
    fixed_costs,
    variable_costs,
    vat_paid,
    operating_cash_flow,
    target_profit,
):
    errors = []
    warnings = []

    if revenue <= 0:
        warnings.append("营业收入小于或等于 0，相关指标将显示“不适用”，请检查输入数据。")
    if total_assets <= 0:
        warnings.append("资产总额小于或等于 0，总资产周转率将显示“不适用”，请检查输入数据。")
    if owner_equity <= 0:
        warnings.append("所有者权益小于或等于 0，权益乘数将显示“不适用”，请检查输入数据。")
    if operating_cost < 0:
        warnings.append("营业成本为负数，存货周转率等指标可能异常，请检查输入数据。")
    if accounts_receivable <= 0:
        warnings.append("应收账款小于或等于 0，应收账款周转率将显示“不适用”，请检查输入数据。")
    if inventory <= 0:
        warnings.append("存货小于或等于 0，存货周转率将显示“不适用”，请检查输入数据。")
    if fixed_costs < 0:
        warnings.append("固定成本总额为负数，保本点可能异常，请检查输入数据。")
    if variable_costs < 0:
        warnings.append("变动成本总额为负数，变动成本率可能异常，请检查输入数据。")
    if vat_paid < 0:
        warnings.append("本期已缴增值税为负数，税负率可能异常，请检查输入数据。")
    if target_profit < 0:
        warnings.append("目标利润为负数，目标倒推将跳过，请检查输入数据。")
    if net_profit < 0:
        warnings.append("净利润为负数，系统会继续计算，但报告将体现亏损状态。")
    elif net_profit == 0:
        warnings.append("净利润为 0，系统会继续计算，但销售净利率和 ROE 将显示为 0.00%。")
    if fixed_costs == 0:
        warnings.append("固定成本总额为 0，系统会继续计算，但保本点销售额可能偏低。")
    if variable_costs == 0:
        warnings.append("变动成本总额为 0，系统会继续计算，但变动成本率将显示为 0.00%。")
    if vat_paid == 0:
        warnings.append("本期已缴增值税为 0，系统会继续计算，但税负率将显示为 0.00%，通常会触发税负偏低提示。")
    if operating_cash_flow < 0:
        warnings.append("经营活动现金流量净额为负数，系统会继续计算，但说明经营现金回流存在压力。")
    if target_profit == 0:
        warnings.append("目标利润为 0，系统会继续计算；后续如需目标倒推，可填写目标利润。")
    if revenue > 0 and variable_costs == revenue:
        warnings.append("变动成本总额等于营业收入，贡献边际率为 0，固定成本无法覆盖，保本点无穷大，经营风险极高。")
    elif revenue > 0 and variable_costs > revenue:
        warnings.append("变动成本总额大于营业收入，贡献边际率为负，固定成本无法覆盖，保本点无穷大，经营风险极高。")

    return errors, warnings


def calculate_finance_health(
    revenue,
    net_profit,
    operating_cost,
    total_assets,
    owner_equity,
    accounts_receivable,
    inventory,
    fixed_costs,
    variable_costs,
    vat_paid,
    operating_cash_flow,
    target_profit,
    industry_type,
):
    # 1. 杜邦分析
    sales_net_profit_margin = safe_divide(net_profit, revenue)
    total_asset_turnover = safe_divide(revenue, total_assets)
    equity_multiplier = safe_divide(total_assets, owner_equity)
    if is_number(sales_net_profit_margin) and is_number(total_asset_turnover) and is_number(equity_multiplier):
        roe = sales_net_profit_margin * total_asset_turnover * equity_multiplier
    else:
        roe = NOT_APPLICABLE

    factor_contribution = {
        "净利率变动": {"绝对影响值": None, "百分比贡献度": None},
        "周转率变动": {"绝对影响值": None, "百分比贡献度": None},
        "权益乘数变动": {"绝对影响值": None, "百分比贡献度": None},
    }
    if is_number(roe):
        last_sales_net_profit_margin = sales_net_profit_margin * 0.8
        last_total_asset_turnover = total_asset_turnover * 0.9
        last_equity_multiplier = equity_multiplier * 0.95

        last_roe = last_sales_net_profit_margin * last_total_asset_turnover * last_equity_multiplier
        step_1_roe = sales_net_profit_margin * last_total_asset_turnover * last_equity_multiplier
        step_2_roe = sales_net_profit_margin * total_asset_turnover * last_equity_multiplier
        current_roe = sales_net_profit_margin * total_asset_turnover * equity_multiplier

        net_profit_margin_effect = step_1_roe - last_roe
        turnover_effect = step_2_roe - step_1_roe
        equity_multiplier_effect = current_roe - step_2_roe
        total_effect = net_profit_margin_effect + turnover_effect + equity_multiplier_effect

        if total_effect != 0:
            net_profit_margin_contribution = net_profit_margin_effect / total_effect
            turnover_contribution = turnover_effect / total_effect
            equity_multiplier_contribution = equity_multiplier_effect / total_effect
        else:
            net_profit_margin_contribution = None
            turnover_contribution = None
            equity_multiplier_contribution = None

        factor_contribution = {
            "净利率变动": {
                "绝对影响值": net_profit_margin_effect,
                "百分比贡献度": net_profit_margin_contribution,
            },
            "周转率变动": {
                "绝对影响值": turnover_effect,
                "百分比贡献度": turnover_contribution,
            },
            "权益乘数变动": {
                "绝对影响值": equity_multiplier_effect,
                "百分比贡献度": equity_multiplier_contribution,
            },
        }

    profit_gene_tags = []
    if is_number(sales_net_profit_margin) and sales_net_profit_margin > 0.15:
        profit_gene_tags.append("高利润型")
    if is_number(total_asset_turnover) and total_asset_turnover > 1.5:
        profit_gene_tags.append("高周转型")
    if is_number(equity_multiplier) and equity_multiplier > 2.5:
        profit_gene_tags.append("高杠杆型")
    if len(profit_gene_tags) == 0:
        profit_gene_tags.append("均衡型")

    # 2. 本量利分析
    variable_cost_rate = safe_divide(variable_costs, revenue)
    if is_number(variable_cost_rate):
        contribution_margin_rate = 1 - variable_cost_rate
    else:
        contribution_margin_rate = NOT_APPLICABLE

    if is_number(contribution_margin_rate) and contribution_margin_rate > 0:
        break_even_sales = fixed_costs / contribution_margin_rate
        break_even_warning = ""
    elif is_number(contribution_margin_rate) and contribution_margin_rate <= 0:
        break_even_sales = INFINITY_TEXT
        break_even_warning = BREAK_EVEN_INFINITY_WARNING
    else:
        break_even_sales = NOT_APPLICABLE
        break_even_warning = f"{NOT_APPLICABLE}，{CHECK_INPUT_TEXT}"

    if is_number(break_even_sales) and revenue > 0:
        safety_margin_rate = (revenue - break_even_sales) / revenue
    else:
        safety_margin_rate = NOT_APPLICABLE

    if target_profit > 0 and is_number(contribution_margin_rate) and contribution_margin_rate > 0:
        target_sales = (fixed_costs + target_profit) / contribution_margin_rate
        extra_sales_needed = target_sales - revenue
    elif target_profit > 0 and is_number(contribution_margin_rate) and contribution_margin_rate <= 0:
        target_sales = INFINITY_TEXT
        extra_sales_needed = INFINITY_TEXT
    else:
        target_sales = NOT_APPLICABLE
        extra_sales_needed = NOT_APPLICABLE

    sensitivity_analysis = {
        "售价提高 5%": None,
        "变动成本降低 5%": None,
        "固定成本降低 5%": None,
    }
    if is_number(variable_cost_rate) and is_number(contribution_margin_rate):
        new_variable_cost_rate_after_price_up = variable_cost_rate / 1.05
        new_contribution_after_price_up = 1 - new_variable_cost_rate_after_price_up
        if new_contribution_after_price_up > 0:
            sensitivity_analysis["售价提高 5%"] = fixed_costs / new_contribution_after_price_up
        else:
            sensitivity_analysis["售价提高 5%"] = INFINITY_TEXT

        new_variable_cost_rate_after_cost_down = variable_cost_rate * 0.95
        new_contribution_after_cost_down = 1 - new_variable_cost_rate_after_cost_down
        if new_contribution_after_cost_down > 0:
            sensitivity_analysis["变动成本降低 5%"] = fixed_costs / new_contribution_after_cost_down
        else:
            sensitivity_analysis["变动成本降低 5%"] = INFINITY_TEXT

        if contribution_margin_rate > 0:
            sensitivity_analysis["固定成本降低 5%"] = fixed_costs * 0.95 / contribution_margin_rate
        else:
            sensitivity_analysis["固定成本降低 5%"] = INFINITY_TEXT

    if not is_number(safety_margin_rate):
        safety_level_tag = "无法判断"
    elif safety_margin_rate > 0.30:
        safety_level_tag = "🟢非常安全"
    elif 0.20 <= safety_margin_rate <= 0.30:
        safety_level_tag = "🟡较安全"
    elif 0.10 <= safety_margin_rate < 0.20:
        safety_level_tag = "🟠一般"
    else:
        safety_level_tag = "🔴危险警戒"

    # 3. 增值税负分析
    vat_burden_rate = safe_divide(vat_paid, revenue)
    vat_benchmark = {
        "制造业": {"lower": 0.015, "upper": 0.030},
        "零售业": {"lower": 0.010, "upper": 0.025},
        "建筑业": {"lower": 0.020, "upper": 0.040},
        "服务业": {"lower": 0.030, "upper": 0.055},
    }
    benchmark = vat_benchmark.get(industry_type, vat_benchmark["制造业"])
    vat_benchmark_lower = benchmark["lower"]
    vat_benchmark_upper = benchmark["upper"]

    if not is_number(vat_burden_rate):
        vat_burden_tag = "无法判断"
    elif vat_burden_rate < vat_benchmark_lower:
        vat_burden_tag = "进项缺口异常（税负偏低）"
    elif vat_burden_rate > vat_benchmark_upper:
        vat_burden_tag = "可能存在多缴（税负偏高）"
    else:
        vat_burden_tag = "税负合理"

    gross_margin = safe_divide(revenue - operating_cost, revenue)
    if is_number(gross_margin) and is_number(vat_burden_rate) and gross_margin > 0.30 and vat_burden_rate < vat_benchmark_lower:
        gross_margin_vat_warning = "高毛利低税负异常，存在重大税务合规风险"
    else:
        gross_margin_vat_warning = "未触发高毛利低税负重大预警"

    # 4. 现金流与营运能力
    if net_profit > 0:
        cash_profit_ratio = operating_cash_flow / net_profit
        cash_profit_ratio_note = ""
        if cash_profit_ratio > 1:
            cash_quality_tag = "盈利质量极高（真金白银）"
        elif 0.5 <= cash_profit_ratio <= 1:
            cash_quality_tag = "盈利质量一般"
        else:
            cash_quality_tag = "纸面富贵，警惕坏账"
    else:
        cash_profit_ratio = None
        cash_profit_ratio_note = "亏损状态下净现比失效"
        cash_quality_tag = "亏损状态下净现比失效"

    accounts_receivable_turnover = safe_divide(revenue, accounts_receivable)
    inventory_turnover = safe_divide(operating_cost, inventory)

    result = {
        "输入数据": {
            "营业收入": revenue,
            "净利润": net_profit,
            "营业成本": operating_cost,
            "资产总额": total_assets,
            "所有者权益": owner_equity,
            "应收账款": accounts_receivable,
            "存货": inventory,
            "固定成本总额": fixed_costs,
            "变动成本总额": variable_costs,
            "本期已缴增值税": vat_paid,
            "经营活动现金流量净额": operating_cash_flow,
            "目标利润": target_profit,
            "行业类型": industry_type,
        },
        "杜邦分析": {
            "销售净利率": sales_net_profit_margin,
            "总资产周转率": total_asset_turnover,
            "权益乘数": equity_multiplier,
            "ROE": roe,
            "因素贡献度": factor_contribution,
            "盈利基因标签": profit_gene_tags,
        },
        "本量利分析": {
            "变动成本率": variable_cost_rate,
            "贡献边际率": contribution_margin_rate,
            "保本点销售额": break_even_sales,
            "保本点风险提示": break_even_warning,
            "安全边际率": safety_margin_rate,
            "目标销售额": target_sales,
            "需额外提升的销售额": extra_sales_needed,
            "单因素敏感性分析": sensitivity_analysis,
            "安全等级标签": safety_level_tag,
        },
        "增值税负分析": {
            "增值税税负率": vat_burden_rate,
            "行业基准下限": vat_benchmark_lower,
            "行业基准上限": vat_benchmark_upper,
            "税负标签": vat_burden_tag,
            "毛利率": gross_margin,
            "毛利率配比预警": gross_margin_vat_warning,
        },
        "现金流与营运能力": {
            "净现比": cash_profit_ratio,
            "净现比说明": cash_profit_ratio_note,
            "应收账款周转率": accounts_receivable_turnover,
            "存货周转率": inventory_turnover,
            "盈利质量标签": cash_quality_tag,
        },
    }

    print("\n========== 企业财务三位一体健康体检计算结果 ==========")
    print(json.dumps(result, ensure_ascii=False, indent=4))
    print("====================================================\n")

    return result


def build_dupont_interpretation(profit_gene_tags):
    interpretations = []

    if "高利润型" in profit_gene_tags:
        interpretations.append("净利率高说明产品附加值较高，企业具备较强的盈利能力")
    if "高周转型" in profit_gene_tags:
        interpretations.append("周转快说明资产使用效率较好，运营节奏较快")
    if "高杠杆型" in profit_gene_tags:
        interpretations.append("权益乘数高说明企业更多依赖负债或外部资金放大收益")

    if interpretations:
        return "；".join(interpretations) + "。"
    else:
        return "当前未触发明显盈利基因标签，说明企业盈利能力、周转效率和杠杆水平整体未出现特别突出的单一特征。"


def build_safety_interpretation(safety_margin_rate):
    if not is_number(safety_margin_rate):
        return "由于营业收入小于等于 0、贡献边际率小于等于 0，或保本点为无穷大，安全边际率不适用，请检查输入数据。"
    elif safety_margin_rate > 0:
        return (
            f"安全边际率 {format_percent(safety_margin_rate)}，意味着理论上销售额即使下降 "
            f"{format_percent(safety_margin_rate)} 也不会亏损，安全边际越高，经营抗风险能力越强。"
        )
    else:
        return (
            f"安全边际率 {format_percent(safety_margin_rate)}，说明当前营业收入已经接近或低于保本点，"
            "企业需要重点关注成本控制和销售增长。"
        )


def build_vat_interpretation(vat_burden_tag):
    if vat_burden_tag == "进项缺口异常（税负偏低）":
        return "实际税负低于行业下限，可能存在进项抵扣异常、收入确认异常或申报口径异常，建议核查进项发票和申报数据。"
    elif vat_burden_tag == "可能存在多缴（税负偏高）":
        return "实际税负高于行业上限，可能存在可抵扣项目未充分利用或进项发票管理不足，建议检查进项抵扣链条。"
    elif vat_burden_tag == "无法判断":
        return "由于营业收入为 0，增值税税负率无法计算，系统已跳过该指标。"
    else:
        return "实际税负位于行业基准区间内，说明当前增值税负担整体处于相对合理水平。"


def build_linked_insights(
    profit_gene_tags,
    safety_margin_rate,
    vat_burden_tag,
    sales_net_profit_margin,
    cash_profit_ratio,
):
    has_high_profit = any("高利润" in tag for tag in profit_gene_tags)
    has_high_turnover = any("高周转" in tag for tag in profit_gene_tags)
    has_high_leverage = any("高杠杆" in tag for tag in profit_gene_tags)

    if has_high_profit and is_number(safety_margin_rate) and safety_margin_rate < 0.15:
        insight = "高利润伴随低安全边际，固定成本刚性过大，建议优化固定支出或扩销降本。"
    elif has_high_turnover and "进项缺口异常" in vat_burden_tag:
        insight = "薄利多销但税负过低，需重点核查进项发票合规性及收入完整性。"
    elif has_high_leverage and is_number(cash_profit_ratio) and cash_profit_ratio < 0.5:
        insight = "高负债经营但现金流质量差，偿债风险极大，建议立即改善回款政策或进行债务重组。"
    elif (
        is_number(safety_margin_rate)
        and safety_margin_rate > 0.30
        and ("税负合理" in vat_burden_tag or "税负正常" in vat_burden_tag)
        and is_number(cash_profit_ratio)
        and cash_profit_ratio > 1
    ):
        insight = "恭喜！企业处于极佳的健康状态，抗风险能力强，盈利质量高。"
    elif "可能存在多缴" in vat_burden_tag and is_number(sales_net_profit_margin) and sales_net_profit_margin < 0.08:
        insight = "税负偏高严重侵蚀微薄利润，建议立即进行税务筹划。"
    else:
        insight = "当前未触发重大联动风险场景，建议持续跟踪盈利基因、安全边际、税负水平和现金流质量的同步变化。"

    return [insight]


def build_markdown_report(result):
    inputs = result["输入数据"]
    dupont = result["杜邦分析"]
    cvp = result["本量利分析"]
    vat = result["增值税负分析"]
    cash = result["现金流与营运能力"]

    revenue = inputs["营业收入"]
    net_profit = inputs["净利润"]
    operating_cost = inputs["营业成本"]
    total_assets = inputs["资产总额"]
    owner_equity = inputs["所有者权益"]
    accounts_receivable = inputs["应收账款"]
    inventory = inputs["存货"]
    fixed_costs = inputs["固定成本总额"]
    variable_costs = inputs["变动成本总额"]
    vat_paid = inputs["本期已缴增值税"]
    operating_cash_flow = inputs["经营活动现金流量净额"]
    target_profit = inputs["目标利润"]

    net_profit_margin = dupont["销售净利率"]
    asset_turnover = dupont["总资产周转率"]
    equity_multiplier = dupont["权益乘数"]
    roe = dupont["ROE"]
    factor_contribution = dupont["因素贡献度"]

    variable_cost_ratio = cvp["变动成本率"]
    contribution_margin_ratio = cvp["贡献边际率"]
    breakeven_sales = cvp["保本点销售额"]
    margin_of_safety = cvp["安全边际率"]
    target_sales = cvp["目标销售额"]
    sensitivity_analysis = cvp["单因素敏感性分析"]
    safety_level_tag = cvp["安全等级标签"]

    tax_burden = vat["增值税税负率"]
    industry_lower = vat["行业基准下限"]
    industry_upper = vat["行业基准上限"]
    tax_tag = vat["税负标签"]
    gross_profit_margin = vat["毛利率"]
    gross_margin_vat_warning = vat["毛利率配比预警"]

    cash_profit_ratio = cash["净现比"]
    cash_profit_ratio_note = cash["净现比说明"]
    receivable_turnover = cash["应收账款周转率"]
    inventory_turnover = cash["存货周转率"]
    cash_quality_tag = cash["盈利质量标签"]

    def format_point(value):
        if is_number(value):
            sign = "+" if value >= 0 else "-"
            return f"{sign}{abs(value) * 100:.2f} 个百分点"
        return format_number(value)

    def format_ratio(value):
        return format_number(value)

    def format_money(value):
        return format_number(value)

    def metric_level(value, high_threshold, medium_threshold):
        if not is_number(value):
            return "不适用"
        if value >= high_threshold:
            return "高"
        if value >= medium_threshold:
            return "中"
        return "低"

    high_profit = is_number(net_profit_margin) and net_profit_margin > 0.15
    high_turnover = is_number(asset_turnover) and asset_turnover > 1.5
    high_leverage = is_number(equity_multiplier) and equity_multiplier > 2.5
    low_turnover = is_number(asset_turnover) and asset_turnover < 1.0
    vat_normal = is_number(tax_burden) and industry_lower <= tax_burden <= industry_upper

    gene_lines = []
    final_gene_tags = []
    if high_profit:
        gene_lines.append("✅ 高利润型（净利率 > 15%）")
        final_gene_tags.append("高利润")
    if high_turnover:
        gene_lines.append("✅ 高周转型（周转率 > 1.5）")
        final_gene_tags.append("高周转")
    if high_leverage:
        gene_lines.append("✅ 高杠杆型（权益乘数 > 2.5）")
        final_gene_tags.append("高杠杆")
    if not gene_lines:
        gene_lines.append("✅ 均衡型（各项指标中等）")
        final_gene_tags.append("均衡型")
    gene_judgement_text = "\n".join(gene_lines)
    final_gene_text = " + ".join(final_gene_tags)

    roe_effect_items = {
        "净利率改善": factor_contribution["净利率变动"]["绝对影响值"],
        "周转率改善": factor_contribution["周转率变动"]["绝对影响值"],
        "权益乘数变化": factor_contribution["权益乘数变动"]["绝对影响值"],
    }
    numeric_roe_effects = {name: abs(value) for name, value in roe_effect_items.items() if is_number(value)}
    main_roe_driver = max(numeric_roe_effects, key=numeric_roe_effects.get) if numeric_roe_effects else "无法判断"

    breakeven_operation_rate = safe_divide(breakeven_sales, revenue)
    if is_number(target_sales) and revenue > 0:
        target_growth_rate = (target_sales - revenue) / revenue
    else:
        target_growth_rate = NOT_APPLICABLE

    if target_profit > 0:
        target_profit_text = (
            f"若想实现目标利润 **{format_money(target_profit)} 万元**，需实现销售额 "
            f"**{format_money(target_sales)} 万元**，即需在现有基础上提升 **{format_percent(target_growth_rate)}**。"
        )
    else:
        target_profit_text = "用户未设定目标利润，本次不展示目标利润倒推。"

    sensitivity_rows = []
    for scenario, new_breakeven in sensitivity_analysis.items():
        if is_number(new_breakeven) and is_number(breakeven_sales) and breakeven_sales != 0:
            change_rate = (new_breakeven - breakeven_sales) / breakeven_sales
            change_text = f"{'↓' if change_rate < 0 else '↑'} {abs(change_rate) * 100:.1f}%"
            impact_value = abs(change_rate)
        else:
            change_text = "不适用"
            impact_value = -1
        sensitivity_rows.append({
            "情景": scenario,
            "保本点变动幅度": change_text,
            "新保本点": format_money(new_breakeven),
            "影响值": impact_value,
        })

    valid_sensitivity_rows = sorted(
        [row for row in sensitivity_rows if row["影响值"] >= 0],
        key=lambda row: row["影响值"],
        reverse=True,
    )
    rank_labels = ["最高", "次高", "最低"]
    rank_map = {}
    for index, row in enumerate(valid_sensitivity_rows):
        rank_map[row["情景"]] = rank_labels[index] if index < len(rank_labels) else "较低"
    sensitivity_table_rows = []
    for row in sensitivity_rows:
        sensitivity_table_rows.append(
            f"| {row['情景']} | {row['保本点变动幅度']} | {row['新保本点']} | {rank_map.get(row['情景'], '不适用')} |"
        )
    sensitivity_table = "\n".join(sensitivity_table_rows)

    if tax_tag == "税负合理":
        tax_diagnosis = "✅ 正常"
    elif "进项缺口异常" in tax_tag:
        tax_diagnosis = "⚠️ 进项缺口异常（偏低）"
    elif "可能存在多缴" in tax_tag:
        tax_diagnosis = "⚠️ 可能存在多缴（偏高）"
    else:
        tax_diagnosis = f"⚠️ {tax_tag}"

    gross_tax_warning_text = (
        "🚨 高毛利低税负异常，存在重大税务合规风险（虚增进项或隐匿收入）"
        if gross_margin_vat_warning == "高毛利低税负异常，存在重大税务合规风险"
        else "未触发高毛利低税负重大预警"
    )

    if cash_profit_ratio_note:
        cash_profit_ratio_text = cash_profit_ratio_note
    else:
        cash_profit_ratio_text = format_ratio(cash_profit_ratio)

    if high_leverage and is_number(margin_of_safety) and margin_of_safety < 0.2 and is_number(cash_profit_ratio) and cash_profit_ratio < 0.5:
        diagnosis_priority = "1"
        diagnosis_condition = "高杠杆 + 安全边际率 < 20% + 净现比 < 0.5"
        diagnosis = "【最高风险】“财务杠杆、经营杠杆、现金流三重风险叠加——高杠杆意味着债务利息刚性支付，低安全边际意味着收入稍有下滑即触发亏损，低净现比意味着账面利润无现金支撑。三重因素叠加下，企业偿债能力极度脆弱，一旦银行抽贷将直接引发流动性危机。建议立即暂停一切非必要资本支出，优先用经营现金流偿还短期债务，并主动与主要债权人沟通展期可能。”"
    elif high_profit and is_number(margin_of_safety) and margin_of_safety < 0.15:
        diagnosis_priority = "2"
        diagnosis_condition = "高利润 + 安全边际率 < 15%"
        diagnosis = "【高风险】“高利润类型通常伴随高固定成本（研发摊销、品牌营销、高端人才薪酬），这些成本形成了高进入壁垒但也构成了高保本门槛。一旦销量下滑 15% 以上，企业将从盈利滑入亏损，且亏损幅度会被固定成本成倍放大。建议尽快将部分固定成本转化为变动成本——如将自建工厂转为外包生产、将全职销售转为底薪+高提成模式、将自持物业转为租赁，以降低经营杠杆系数。”"
    elif high_turnover and is_number(tax_burden) and tax_burden < industry_lower * 0.8:
        diagnosis_priority = "3"
        diagnosis_condition = "高周转 + 税负率 < 行业下限 × 0.8"
        diagnosis = "【中高风险】“高周转模式的核心特征是‘薄利多销’——收入基数大但单位利润薄，对成本（包括税收）高度敏感。税负率显著偏低在高周转企业中往往意味着进项端异常（大量采购取得了不应抵扣的发票），或收入端不完整（部分销售未开具发票）。建议立即对照纳税申报表与财务报表，核对毛利率与税负率的逻辑一致性，若发现差异需主动补充申报以降低后续稽查风险。”"
    elif is_number(tax_burden) and tax_burden > industry_upper * 1.2 and is_number(net_profit_margin) and net_profit_margin < 0.08:
        diagnosis_priority = "4"
        diagnosis_condition = "税负率 > 行业上限 × 1.2 + 净利率 < 8%"
        diagnosis = "【中风险】“低净利率叠加高税负率意味着企业处于‘利润微薄但税负重’的困境。建议全面梳理可享受的税收优惠政策：研发费用加计扣除、高新技术企业所得税率优惠、安置残疾人工资加计扣除、固定资产加速折旧等，尽快启动或补办资质认定。”"
    elif is_number(margin_of_safety) and margin_of_safety > 0.3 and vat_normal and is_number(cash_profit_ratio) and cash_profit_ratio > 1:
        diagnosis_priority = "5"
        diagnosis_condition = "安全边际率 > 30% + 税负正常 + 净现比 > 1"
        diagnosis = "【健康状态】“恭喜！企业处于极佳的健康状态——抗风险能力强（收入可承受 30%+ 下滑），盈利质量高（利润均有现金支撑），税负合理（无涉税风险）。在当前健康窗口期，可考虑：①把握行业整合机遇，在对手陷入困境时进行低价并购扩张；②增加研发或数字化转型投入，构筑更深的长期护城河；③在保证经营安全的前提下适度提高分红比例或实施股权激励。”"
    else:
        diagnosis_priority = "6"
        diagnosis_condition = "以上均不触发"
        diagnosis = "【一般状态】“各项指标总体可控，未出现极端风险信号。但建议建立季度复检机制，重点监测两个先行指标——安全边际率（经营风险的‘温度计’）和净现比（盈利质量的‘试金石’）——一旦连续两个季度恶化，应及时启动预案分析。”"

    report_time = datetime.now().strftime("%Y-%m-%d %H:%M")

    report = f"""
<h1 style="text-align:center;">企业财务健康体检报告</h1>
<p style="text-align:center;"><em>三维立体诊断（杜邦 + 本量利 + 税务现金流）</em></p>

---

## 一、盈利基因 – 杜邦分析

**核心指标**
- 销售净利率 = 净利润 ÷ 营业收入 = **{format_percent(net_profit_margin)}**
- 总资产周转率 = 营业收入 ÷ 资产总额 = **{format_ratio(asset_turnover)} 次**
- 权益乘数 = 资产总额 ÷ 所有者权益 = **{format_ratio(equity_multiplier)}**
- **净资产收益率（ROE）= {format_percent(roe)}**

**基因判定**（可多选）：
{gene_judgement_text}
➡️ **最终标签：** `{final_gene_text}`

**深度解读**
- 净利率 **{format_percent(net_profit_margin)}**，高于制造业平均水平（约 8%~12%）时，说明产品溢价能力或成本控制较强。
- 总资产周转率 **{format_ratio(asset_turnover)} 次**，表明资产利用效率（{metric_level(asset_turnover, 1.5, 1.0)}），若偏低需排查是否存在闲置资产或应收账款积压。
- 权益乘数 **{format_ratio(equity_multiplier)}**，反映财务杠杆水平，高于 2.5 则依赖负债扩张，需关注偿债压力。
- **ROE 拆解贡献**（与模拟基期对比）：
  - 净利率变动贡献 {format_point(factor_contribution['净利率变动']['绝对影响值'])}
  - 周转率变动贡献 {format_point(factor_contribution['周转率变动']['绝对影响值'])}
  - 权益乘数变动贡献 {format_point(factor_contribution['权益乘数变动']['绝对影响值'])}
  ⇒ 本期 ROE 提升主要来自 **{main_roe_driver}**。

**行动建议与原因分析**

| 行动建议 | 原因分析 |
|:---|:---|
| **若为“高利润型”**：建议将超额利润部分再投资于研发或品牌建设，巩固竞争壁垒；同时可适度加大营销投入扩大市场份额。 | 高利润型企业的核心竞争力通常来自技术专利、品牌溢价或独家资源，这些优势具有边际收益递增特征——追加投入能带来超比例产出。但若固守高定价策略而忽视市场渗透，竞争对手可能通过低价替代侵蚀份额，导致净利率优势逐年收窄。 |
| **若为“低周转型”**（周转率 < 1.0）：建议全面排查资产结构，重点关注应收账款账龄分析和存货库龄分析，对超期应收款启动专项催收或法律程序，对滞销存货计提减值并折价清仓。 | 低周转的本质是资金被低效资产占用——大量资本沉淀在应收账款、存货或闲置固定资产中。这些资产不仅不产生收益，还要承担资金成本和持有成本，形成“双重损耗”。加速周转相当于在不增加投入的情况下释放现金流，是性价比最高的融资方式。 |
| **若为“高杠杆型”**（权益乘数 > 2.5）：建议测算利息保障倍数（EBIT/利息费用），若低于 3 倍则应主动降杠杆，优先偿还高息债务，或通过增发股权引入战略投资者。 | 高杠杆是把双刃剑——景气时放大收益，衰退时放大亏损。当权益乘数超过 2.5 时，企业对外部资金依赖较高，一旦 EBITDA 下滑，净利润可能被杠杆效应快速放大下行。 |
| **若为“均衡型”**（各项指标中等）：建议采取“守正出奇”策略——维持现有业务现金流稳定的同时，用 10%~15% 的资源投入新兴赛道或数字化转型试点。 | 均衡型意味着没有明显短板，但也缺乏突出的竞争优势。在快速变化的市场环境中，“中庸”往往意味着被边缘化。企业应在主业仍然健康时主动培育新增长点。 |

---

## 二、安全底线 – 本量利（CVP）分析

**关键参数**
- 变动成本率 = 变动成本 ÷ 营业收入 = **{format_percent(variable_cost_ratio)}**
- 贡献边际率 = 1 - 变动成本率 = **{format_percent(contribution_margin_ratio)}**
- **保本点销售额** = 固定成本 ÷ 贡献边际率 = **{format_money(breakeven_sales)} 万元**
- **安全边际率** = （营业收入 - 保本点）÷ 营业收入 = **{format_percent(margin_of_safety)}**

**安全等级**：{safety_level_tag}

**风险解读**
- 当前安全边际率为 **{format_percent(margin_of_safety)}**，意味着营业收入可承受 **{format_percent(margin_of_safety)}** 的下降而不发生亏损。
- 保本点作业率 = 保本点 ÷ 营业收入 = **{format_percent(breakeven_operation_rate)}**，即现有产能需达到 **{format_percent(breakeven_operation_rate)}** 的利用率才能保本。
- **目标利润倒推**（若用户设定目标利润）：{target_profit_text}

**敏感性分析（单因素变动 ±5%）**

| 情景 | 保本点变动幅度 | 新保本点（万元） | 敏感性系数 |
|:---|:---|:---|:---|
{sensitivity_table}

*敏感性系数越高，说明该变量对保本点的影响越大，应优先管控。*

**行动建议与原因分析**

| 行动建议 | 原因分析 |
|:---|:---|
| **若安全边际率 < 10%（危险警戒）**：立即启动“固定成本瘦身计划”——逐项审视房租、行政人员薪酬、广告费、差旅费等固定支出，砍掉 ROI 低于 1.5 的费用项目；同时评估提价可行性。 | 当安全边际率低于 10% 时，营业收入一旦因淡季、竞品冲击或宏观波动下滑超过 10%，企业即陷入亏损。固定成本是刚性支付义务，是经营风险的核心来源。 |
| **若安全边际率在 10%~20%（一般安全）**：建议建立“月度经营预警机制”——每月跟踪安全边际率变动，若连续两个月下降超过 2 个百分点，立即启动应急方案。 | 安全边际率处于该区间意味着容错空间有限，一次小规模客户流失或价格战就可能导致临界状态。 |
| **若变动成本率 > 70%**：建议启动“供应商竞争性谈判”或“替代材料验证”，目标是每季度降低变动成本率 1~2 个百分点；同时审查产品结构，主动缩减低毛利产品线。 | 变动成本率高于 70% 意味着收入大部分被直接成本吞噬，降低变动成本可直接改善贡献边际率并降低保本点。 |
| **若敏感性分析显示“售价”影响最大**：建议制定差异化定价策略——对价格敏感度低的客户提价 3%~5%，同时推出简配版产品覆盖价格敏感型客户。 | 售价变动同时影响收入和边际贡献两个变量，通常对保本点影响较大。 |

---

## 三、合规与现金流质量 – 税务及营运能力

**增值税负分析**
- 实际税负率 = 已缴增值税 ÷ 营业收入 = **{format_percent(tax_burden)}**
- 行业基准区间（内置）：制造业 [1.5%, 3.0%]；零售业 [1.0%, 2.5%]；建筑业 [2.0%, 4.0%]；服务业 [3.0%, 5.5%]
- **诊断结论**：{tax_diagnosis}

**毛利率配比预警**
- 毛利率 = （营业收入 - 营业成本）÷ 营业收入 = **{format_percent(gross_profit_margin)}**
- 若毛利率 > 30% 且 税负率 < 行业下限 → **{gross_tax_warning_text}**

**现金流与营运能力**
- 净现比 = 经营活动现金流净额 ÷ 净利润 = **{cash_profit_ratio_text}**
  - ＞1：盈利质量极高（真金白银）
  - 0.5~1：质量一般
  - ＜0.5：纸面富贵，需警惕坏账与库存积压
- 应收账款周转率 = 营业收入 ÷ 应收账款 = **{format_ratio(receivable_turnover)} 次**（行业参考：制造业 ≥ 5 次）
- 存货周转率 = 营业成本 ÷ 存货 = **{format_ratio(inventory_turnover)} 次**（行业参考：制造业 ≥ 4 次）

**综合解读**
- 若净现比偏低，说明利润含金量不足，应排查大额应收未收或非付现费用。
- 若应收账款周转过慢，建议收紧信用政策或开展保理业务。
- 若存货周转过慢，可能存在滞销风险，需计提跌价准备。

**行动建议与原因分析**

| 行动建议 | 原因分析 |
|:---|:---|
| **若税负率 < 行业下限 × 0.8（显著偏低）**：建议立即开展增值税自查，重点核查进项发票是否全部对应真实交易、是否有大量固定资产一次性抵扣、是否存在视同销售未申报收入。 | 税负率过低的直接原因不外乎“进项过大”或“销项过小”。在毛利率正常的情况下，进项抵扣应与收入规模匹配，占比异常意味着隐匿收入或虚抵进项。 |
| **若税负率 > 行业上限 × 1.2（显著偏高）**：建议逐票核查成本发票获取情况，尤其关注是否有大额无票成本、是否充分享受进项加计抵减政策、是否符合增值税留抵退税条件。 | 税负率偏高的本质是进项抵扣不充分，采购端负担了进项税却未能取得专用发票，导致企业实际上承担了不该承担的税负成本。 |
| **若毛利率 > 30% 且税负率偏低**：建议完善证据链管理，确保每笔进项抵扣都有完整的“合同-发票-付款-物流”四流合一证明。 | 高毛利意味着产品存在较高附加值，理论上企业应缴纳更高比例的增值税；高毛利低税负组合容易成为税务稽查重点风险画像。 |
| **若净现比 < 0.5**：建议立即执行“应收账款百日攻坚行动”，对长期应收款重点催收，并将销售人员绩效与回款率挂钩。 | 净现比低于 0.5 意味着每 1 元账面利润，实际收回现金不足 0.5 元，利润可能转化为应收账款或存货积压。 |
| **若应收账款周转率低于行业参考值（如制造业 < 3 次）**：建议建立“客户信用分级制度”，对超账期客户冻结信用额度，同时探索应收账款保理或证券化。 | 应收账款周转率低意味着企业给予客户的信用期过长或客户违约率上升，资金被客户占用相当于企业提供无息贷款。 |
| **若存货周转率低于行业参考值（如制造业 < 3 次）**：建议实施“以销定产”计划，设置安全库存上限，对库龄较长的成品启动止损清仓。 | 存货周转率低意味着原材料或产成品在仓库中长期滞留，既占用资金，也承担仓储、保险和跌价风险。 |

---

## 四、三维联动智能诊断（优先级排序）

基于以上计算结果，自动触发以下 **核心结论**（按风险程度由高到低排列）：

| 优先级 | 触发条件 | 诊断结论（含原因分析） |
|:---:|:---|:---|
| **{diagnosis_priority}** | {diagnosis_condition} | **{diagnosis}** |

---

**报告生成时间**：{report_time}
"""
    return report


if "report_ready" not in st.session_state:
    st.session_state.report_ready = False
if "markdown_report" not in st.session_state:
    st.session_state.markdown_report = ""
if "calculation_result" not in st.session_state:
    st.session_state.calculation_result = None


st.sidebar.title("体检输入")
st.sidebar.caption("所有金额单位均为万元。")

with st.sidebar.form("health_check_form"):
    st.subheader("基础数据")
    revenue = st.number_input("营业收入（万元）", value=0.0, step=1.0, format="%.2f")
    operating_cost = st.number_input("营业成本（万元）", value=0.0, step=1.0, format="%.2f")
    net_profit = st.number_input("净利润（万元）", value=0.0, step=1.0, format="%.2f")
    total_assets = st.number_input("资产总额（万元）", value=0.0, step=1.0, format="%.2f")
    owner_equity = st.number_input("所有者权益（万元）", value=0.0, step=1.0, format="%.2f")
    accounts_receivable = st.number_input("应收账款（万元）", value=0.0, step=1.0, format="%.2f")
    inventory = st.number_input("存货（万元）", value=0.0, step=1.0, format="%.2f")
    fixed_costs = st.number_input("固定成本总额（万元）", value=0.0, step=1.0, format="%.2f")
    variable_costs = st.number_input("变动成本总额（万元）", value=0.0, step=1.0, format="%.2f")

    st.subheader("税务与现金流数据")
    vat_paid = st.number_input("本期已缴增值税（万元）", value=0.0, step=1.0, format="%.2f")
    operating_cash_flow = st.number_input("经营活动现金流量净额（万元）", value=0.0, step=1.0, format="%.2f")
    industry_type = st.selectbox("行业类型", ["制造业", "零售业", "服务业", "建筑业"])

    st.subheader("可选拓展（用于目标倒推）")
    target_profit = st.number_input("目标利润（万元，可不填）", value=0.0, step=1.0, format="%.2f")

    submitted = st.form_submit_button("开始体检")

if submitted:
    st.session_state.report_ready = False
    st.session_state.markdown_report = ""
    st.session_state.calculation_result = None

    input_errors, input_warnings = validate_inputs(
        revenue,
        net_profit,
        operating_cost,
        total_assets,
        owner_equity,
        accounts_receivable,
        inventory,
        fixed_costs,
        variable_costs,
        vat_paid,
        operating_cash_flow,
        target_profit,
    )

    if input_errors:
        for error in input_errors:
            st.sidebar.error(error)
    else:
        for warning in input_warnings:
            st.sidebar.warning(warning)

        with st.spinner("计算中..."):
            calculation_result = calculate_finance_health(
                revenue,
                net_profit,
                operating_cost,
                total_assets,
                owner_equity,
                accounts_receivable,
                inventory,
                fixed_costs,
                variable_costs,
                vat_paid,
                operating_cash_flow,
                target_profit,
                industry_type,
            )
            markdown_report = build_markdown_report(calculation_result)

        st.session_state.report_ready = True
        st.session_state.markdown_report = markdown_report
        st.session_state.calculation_result = calculation_result

if st.session_state.report_ready:
    st.success("计算完成")
    apply_report_style()
    st.markdown(f"""{st.session_state.markdown_report}""", unsafe_allow_html=True)
    st.download_button(
        label="下载报告",
        data=st.session_state.markdown_report,
        file_name="企业财务三位一体健康体检报告.txt",
        mime="text/plain",
    )
    if st.button("继续计算"):
        reset_to_start()
else:
    st.title("企业财务三位一体健康体检")
    st.info("请在左侧输入企业财务数据，然后点击“开始体检”。计算完成后，报告将在主区域显示。")
