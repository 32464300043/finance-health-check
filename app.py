import json

import streamlit as st


st.set_page_config(
    page_title="企业财务三位一体健康体检",
    layout="wide",
)


def safe_divide(numerator, denominator):
    if denominator == 0:
        return 0
    return numerator / denominator


def format_percent(value):
    return f"{value * 100:.2f}%"


def format_number(value):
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
    total_assets,
    owner_equity,
    fixed_costs,
    variable_costs,
    vat_paid,
):
    errors = []
    warnings = []

    if revenue <= 0:
        errors.append("营业收入必须大于 0，否则无法计算销售净利率、变动成本率、安全边际率和税负率。")
    if total_assets <= 0:
        errors.append("资产总额必须大于 0，否则无法计算总资产周转率。")
    if owner_equity <= 0:
        errors.append("所有者权益必须大于 0，否则无法计算权益乘数。")
    if fixed_costs < 0:
        errors.append("固定成本总额不能为负数。")
    if variable_costs < 0:
        errors.append("变动成本总额不能为负数。")
    if vat_paid < 0:
        errors.append("本期已缴增值税不能为负数。")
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
    if revenue > 0 and variable_costs >= revenue:
        errors.append("变动成本总额不能大于或等于营业收入，否则边际贡献率小于或等于 0，无法计算合理保本点。")

    return errors, warnings


def calculate_finance_health(
    revenue,
    net_profit,
    total_assets,
    owner_equity,
    fixed_costs,
    variable_costs,
    vat_paid,
    industry_type,
):
    # 1. 杜邦分析
    sales_net_profit_margin = safe_divide(net_profit, revenue)
    total_asset_turnover = safe_divide(revenue, total_assets)
    equity_multiplier = safe_divide(total_assets, owner_equity)
    roe = sales_net_profit_margin * total_asset_turnover * equity_multiplier

    profit_gene_tags = []
    if sales_net_profit_margin > 0.20:
        profit_gene_tags.append("高利润型")
    if total_asset_turnover > 1.5:
        profit_gene_tags.append("高周转型")
    if equity_multiplier > 3:
        profit_gene_tags.append("高杠杆型")

    # 2. 本量利分析
    variable_cost_rate = safe_divide(variable_costs, revenue)
    contribution_margin_rate = 1 - variable_cost_rate
    break_even_sales = safe_divide(fixed_costs, contribution_margin_rate)
    safety_margin_rate = safe_divide(revenue - break_even_sales, revenue)

    if safety_margin_rate > 0.30:
        safety_level_tag = "非常安全"
    elif 0.10 <= safety_margin_rate <= 0.30:
        safety_level_tag = "一般安全"
    else:
        safety_level_tag = "危险警戒"

    # 3. 增值税负分析
    vat_burden_rate = safe_divide(vat_paid, revenue)
    vat_benchmark = {
        "制造业": {"lower": 0.020, "upper": 0.030},
        "零售业": {"lower": 0.013, "upper": 0.023},
        "服务业": {"lower": 0.035, "upper": 0.055},
    }
    benchmark = vat_benchmark.get(industry_type, vat_benchmark["制造业"])
    vat_benchmark_lower = benchmark["lower"]
    vat_benchmark_upper = benchmark["upper"]

    if vat_burden_rate < vat_benchmark_lower:
        vat_burden_tag = "进项缺口异常（税负偏低）"
    elif vat_burden_rate > vat_benchmark_upper:
        vat_burden_tag = "可能存在多缴（税负偏高）"
    else:
        vat_burden_tag = "税负正常"

    result = {
        "输入数据": {
            "营业收入": revenue,
            "净利润": net_profit,
            "资产总额": total_assets,
            "所有者权益": owner_equity,
            "固定成本总额": fixed_costs,
            "变动成本总额": variable_costs,
            "本期已缴增值税": vat_paid,
            "行业类型": industry_type,
        },
        "杜邦分析": {
            "销售净利率": sales_net_profit_margin,
            "总资产周转率": total_asset_turnover,
            "权益乘数": equity_multiplier,
            "ROE": roe,
            "盈利基因标签": profit_gene_tags,
        },
        "本量利分析": {
            "变动成本率": variable_cost_rate,
            "保本点销售额": break_even_sales,
            "安全边际率": safety_margin_rate,
            "安全等级标签": safety_level_tag,
        },
        "增值税负分析": {
            "增值税税负率": vat_burden_rate,
            "行业基准下限": vat_benchmark_lower,
            "行业基准上限": vat_benchmark_upper,
            "税负标签": vat_burden_tag,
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
    if safety_margin_rate > 0:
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
    else:
        return "实际税负位于行业基准区间内，说明当前增值税负担整体处于相对合理水平。"


def build_linked_insights(
    profit_gene_tags,
    safety_margin_rate,
    vat_burden_tag,
    vat_burden_rate,
    vat_benchmark_upper,
    sales_net_profit_margin,
):
    insights = []

    if "高利润型" in profit_gene_tags:
        if safety_margin_rate < 0.10:
            insights.append(
                "您属于高利润型，但保本点极高，固定成本负担过重，一旦销量下滑极易亏损。建议优化固定成本结构或提高销量以摊薄单位固定成本。"
            )

    if "高周转型" in profit_gene_tags:
        if vat_burden_tag == "进项缺口异常（税负偏低）":
            insights.append(
                "您属于高周转型企业，利润薄，税负偏低可能意味着进项抵扣过多，但也可能漏抵。请结合毛利率核查进项发票是否应抵尽抵。"
            )

    if "高杠杆型" in profit_gene_tags:
        if safety_margin_rate < 0.20:
            insights.append(
                "高杠杆叠加低安全边际，财务风险和经营风险双高，建议降低负债率或增加权益资本。"
            )

    if safety_margin_rate > 0.30:
        if vat_burden_tag == "税负正常":
            insights.append("经营安全性高且税负合理，整体财务健康度良好。")

    if vat_burden_rate > vat_benchmark_upper:
        if sales_net_profit_margin < 0.10:
            insights.append("税负偏高已侵蚀净利，建议检查是否有可抵扣项目未充分利用。")

    if len(insights) == 0:
        insights.append("当前未触发重大联动风险规则，企业可继续关注盈利能力、安全边际和税负水平的同步变化。")

    if len(insights) == 1:
        if safety_margin_rate < 0.10:
            insights.append("安全边际偏低是当前最需要关注的经营底线问题，建议优先复盘固定成本和保本销售额。")
        else:
            insights.append("建议持续跟踪净利率、周转率和税负率，避免单项指标改善但整体健康度下降。")

    return insights[:3]


def build_markdown_report(result):
    inputs = result["输入数据"]
    dupont = result["杜邦分析"]
    cvp = result["本量利分析"]
    vat = result["增值税负分析"]

    revenue = inputs["营业收入"]
    net_profit = inputs["净利润"]
    total_assets = inputs["资产总额"]
    owner_equity = inputs["所有者权益"]
    fixed_costs = inputs["固定成本总额"]
    variable_costs = inputs["变动成本总额"]
    vat_paid = inputs["本期已缴增值税"]
    industry_type = inputs["行业类型"]

    sales_net_profit_margin = dupont["销售净利率"]
    total_asset_turnover = dupont["总资产周转率"]
    equity_multiplier = dupont["权益乘数"]
    roe = dupont["ROE"]
    profit_gene_tags = dupont["盈利基因标签"]

    variable_cost_rate = cvp["变动成本率"]
    break_even_sales = cvp["保本点销售额"]
    safety_margin_rate = cvp["安全边际率"]
    safety_level_tag = cvp["安全等级标签"]

    vat_burden_rate = vat["增值税税负率"]
    vat_benchmark_lower = vat["行业基准下限"]
    vat_benchmark_upper = vat["行业基准上限"]
    vat_burden_tag = vat["税负标签"]

    profit_gene_text = "、".join(profit_gene_tags) if profit_gene_tags else "暂无明显基因标签"
    dupont_interpretation = build_dupont_interpretation(profit_gene_tags)
    safety_interpretation = build_safety_interpretation(safety_margin_rate)
    vat_interpretation = build_vat_interpretation(vat_burden_tag)
    linked_insights = build_linked_insights(
        profit_gene_tags,
        safety_margin_rate,
        vat_burden_tag,
        vat_burden_rate,
        vat_benchmark_upper,
        sales_net_profit_margin,
    )
    linked_insights_text = "\n".join([f"{index + 1}. {item}" for index, item in enumerate(linked_insights)])

    report = f"""
# 企业财务三位一体健康体检报告

## 一、杜邦分析 – 盈利基因

- 销售净利率：{format_percent(sales_net_profit_margin)}
- 总资产周转率：{format_number(total_asset_turnover)}
- 权益乘数：{format_number(equity_multiplier)}
- ROE：{format_percent(roe)}
- 盈利基因标签：{profit_gene_text}

**公式计算过程：**

- 销售净利率 = 净利润 / 营业收入 = {format_number(net_profit)} / {format_number(revenue)} = {format_percent(sales_net_profit_margin)}
- 总资产周转率 = 营业收入 / 资产总额 = {format_number(revenue)} / {format_number(total_assets)} = {format_number(total_asset_turnover)}
- 权益乘数 = 资产总额 / 所有者权益 = {format_number(total_assets)} / {format_number(owner_equity)} = {format_number(equity_multiplier)}
- ROE = 销售净利率 × 总资产周转率 × 权益乘数 = {format_percent(sales_net_profit_margin)} × {format_number(total_asset_turnover)} × {format_number(equity_multiplier)} = {format_percent(roe)}

**智能分析结论：** {dupont_interpretation}

## 二、本量利分析 – 安全底线

- 变动成本率：{format_percent(variable_cost_rate)}
- 保本点销售额：{format_number(break_even_sales)} 万元
- 安全边际率：{format_percent(safety_margin_rate)}
- 安全等级标签：{safety_level_tag}

**公式计算过程：**

- 变动成本率 = 变动成本总额 / 营业收入 = {format_number(variable_costs)} / {format_number(revenue)} = {format_percent(variable_cost_rate)}
- 保本点销售额 = 固定成本总额 / (1 - 变动成本率) = {format_number(fixed_costs)} / (1 - {format_percent(variable_cost_rate)}) = {format_number(break_even_sales)} 万元
- 安全边际率 = (营业收入 - 保本点销售额) / 营业收入 = ({format_number(revenue)} - {format_number(break_even_sales)}) / {format_number(revenue)} = {format_percent(safety_margin_rate)}

**智能分析结论：** {safety_interpretation}

## 三、增值税负分析 – 合规体检

- 实际税负率：{format_percent(vat_burden_rate)}
- 行业基准区间：{format_percent(vat_benchmark_lower)} – {format_percent(vat_benchmark_upper)}
- 异常标签：{vat_burden_tag}

**公式计算过程：**

- 实际税负率 = 本期已缴增值税 / 营业收入 = {format_number(vat_paid)} / {format_number(revenue)} = {format_percent(vat_burden_rate)}
- 行业类型 = {industry_type}
- 行业基准区间 = {format_percent(vat_benchmark_lower)} – {format_percent(vat_benchmark_upper)}

**智能分析结论：** {vat_interpretation}

## 四、三维联动诊断（核心亮点）

{linked_insights_text}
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
    revenue = st.number_input("营业收入（万元）", value=0.0, step=1.0, format="%.2f")
    net_profit = st.number_input("净利润（万元）", value=0.0, step=1.0, format="%.2f")
    total_assets = st.number_input("资产总额（万元）", value=0.0, step=1.0, format="%.2f")
    owner_equity = st.number_input("所有者权益（万元）", value=0.0, step=1.0, format="%.2f")
    fixed_costs = st.number_input("固定成本总额（万元）", value=0.0, step=1.0, format="%.2f")
    variable_costs = st.number_input("变动成本总额（万元）", value=0.0, step=1.0, format="%.2f")
    vat_paid = st.number_input("本期已缴增值税（万元）", value=0.0, step=1.0, format="%.2f")
    industry_type = st.selectbox("行业类型", ["制造业", "零售业", "服务业"])

    submitted = st.form_submit_button("开始体检")

if submitted:
    st.session_state.report_ready = False
    st.session_state.markdown_report = ""
    st.session_state.calculation_result = None

    input_errors, input_warnings = validate_inputs(
        revenue,
        net_profit,
        total_assets,
        owner_equity,
        fixed_costs,
        variable_costs,
        vat_paid,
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
                total_assets,
                owner_equity,
                fixed_costs,
                variable_costs,
                vat_paid,
                industry_type,
            )
            markdown_report = build_markdown_report(calculation_result)

        st.session_state.report_ready = True
        st.session_state.markdown_report = markdown_report
        st.session_state.calculation_result = calculation_result

if st.session_state.report_ready:
    st.success("计算完成")
    apply_report_style()
    st.markdown(st.session_state.markdown_report)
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
