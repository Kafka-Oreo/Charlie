# Wind数据字段映射表

## 目录

- [前置条件](#前置条件)
- [模块1: 价格技术面+量价背离+筹码结构](#模块1-价格技术面量价背离筹码结构)
- [模块2: 外围联动情绪](#模块2-外围联动情绪)
- [模块3: 资金流时间切片](#模块3-资金流时间切片)
- [模块4: 板块核心标的联动](#模块4-板块核心标的联动)
- [模块5: 消息舆情](#模块5-消息舆情)
- [模块6: 大盘流动性+ETF对冲](#模块6-大盘流动性etf对冲)
- [模块7: 盘口细节+逆势补跌](#模块7-盘口细节逆势补跌)
- [Wind代码格式说明](#wind代码格式说明)
- [注意事项](#注意事项)

## 前置条件

使用Wind数据前，需确认:
1. 已安装Wind AIFin Market skill（发送"Read https://aifinmarket.wind.com.cn/skill.md to install Wind financial skills"）
2. 已配置WIND_API_KEY（从 https://aifinmarket.wind.com.cn/#/user/overview 获取）
3. wind-mcp-skill已可用（通过`node scripts/cli.mjs`调用）

若Wind不可用，回退到用户手动填空模式。

## 模块1: 价格技术面+量价背离+筹码结构

| 输入字段 | Wind MCP工具 | 参数 | 说明 |
|---------|-------------|------|------|
| 当前涨幅/日内最高涨幅 | stock_data: get_stock_price_indicators | windcode, indexes="涨跌幅,日内最高价" | 实时行情 |
| 5日线BIAS乖离 | stock_data: get_stock_technical_indicators | windcode, indicator="BIAS", period=5 | 乖离率 |
| 是否触碰阶段压力 | stock_data: get_stock_kline_data + get_stock_price_indicators | windcode, 近60日K线 | 对比前高/压力位 |
| 近3日长上影 | stock_data: get_stock_kline_data | windcode, period="3d", frequency="1d" | 判断上影线比例 |
| 60分钟MACD | stock_data: get_stock_technical_indicators | windcode, indicator="MACD", frequency="60min" | 60分钟级别 |
| RSI | stock_data: get_stock_technical_indicators | windcode, indicator="RSI" | RSI数值 |
| 量比 | stock_data: get_stock_price_indicators | windcode, indexes="量比" | 实时量比 |
| 成交额 | stock_data: get_stock_price_indicators | windcode, indexes="成交额" | 当日累计 |
| 近5日同时段成交额 | stock_data: get_stock_kline_data | windcode, period="5d", frequency="1d" | 对比同时段 |
| 量价顶背离 | stock_data: get_stock_price_indicators + get_stock_technical_indicators | 对比前高时成交量和MACD红柱 | 需综合判断 |
| 筹码套牢位 | stock_data: get_stock_kline_data | windcode, period="60d" | 寻找60日内放量断崖长阴 |

调用示例:
```bash
# 获取实时行情
node scripts/cli.mjs call stock_data get_stock_price_indicators '{"windcode":"000001.SZ","indexes":"最新成交价,涨跌幅,日内最高价,量比,成交额"}'

# 获取技术指标
node scripts/cli.mjs call stock_data get_stock_technical_indicators '{"windcode":"000001.SZ","indicator":"MACD","frequency":"60min"}'

# 获取近60日K线(判断套牢位)
node scripts/cli.mjs call stock_data get_stock_kline_data '{"windcode":"000001.SZ","period":"60d","frequency":"1d"}'
```

## 模块2: 外围联动情绪

| 输入字段 | Wind MCP工具 | 参数 | 说明 |
|---------|-------------|------|------|
| 日经225走势 | index_data: get_index_realtime_quotes | windcode="NI225.GI" | 日经指数 |
| KOSPI走势 | index_data: get_index_realtime_quotes | windcode="KS11.GI" | 韩国综合 |
| 美股映射(NVDA等) | stock_data: get_stock_price_indicators | windcode="NVDA.OF" | 隔夜涨跌 |
| 富时A50 | index_data: get_index_realtime_quotes | windcode="CHA50CFD.GI" | A50期货 |
| 人民币汇率 | macro_data: get_macro_indicators | 指标="美元兑人民币即期汇率" | 在岸汇率 |

调用示例:
```bash
# 获取日经指数
node scripts/cli.mjs call index_data get_index_realtime_quotes '{"windcode":"NI225.GI"}'

# 获取富时A50
node scripts/cli.mjs call index_data get_index_realtime_quotes '{"windcode":"CHA50CFD.GI"}'

# 获取美股映射
node scripts/cli.mjs call stock_data get_stock_price_indicators '{"windcode":"NVDA.OF","indexes":"涨跌幅,最新成交价"}'
```

## 模块3: 资金流时间切片

| 输入字段 | Wind MCP工具 | 参数 | 说明 |
|---------|-------------|------|------|
| 北向资金 | stock_data: get_stock_capital_flow | windcode, flow_type="northbound" | 北向净流入 |
| 主力/机构/大户/散户 | stock_data: get_stock_capital_flow | windcode, flow_type="all" | 各档资金流向 |
| 板块整体资金 | index_data: get_index_capital_flow | 板块指数windcode | 板块资金流 |
| 冲高切片资金(分钟级) | stock_data: get_stock_intraday_data | windcode, 最高点前后5-15分钟 | 分钟级资金流切片 |
| 大单流向 | stock_data: get_stock_capital_flow | windcode, order_type="large" | 大单净流向 |

调用示例:
```bash
# 获取个股资金流向
node scripts/cli.mjs call stock_data get_stock_capital_flow '{"windcode":"000001.SZ","flow_type":"all"}'

# 获取分钟级资金流(切片分析)
node scripts/cli.mjs call stock_data get_stock_intraday_data '{"windcode":"000001.SZ","type":"capital_flow"}'
```

## 模块4: 板块核心标的联动

| 输入字段 | Wind MCP工具 | 参数 | 说明 |
|---------|-------------|------|------|
| 中军/高标涨幅 | stock_data: get_stock_price_indicators | 各标的windcode, indexes="涨跌幅" | 批量获取 |
| 板块指数走势 | index_data: get_index_realtime_quotes | 板块指数windcode | 板块整体表现 |

调用示例:
```bash
# 批量获取板块核心标的涨幅
node scripts/cli.mjs call stock_data get_stock_price_indicators '{"windcode":"002371.SZ","indexes":"涨跌幅,最新成交价"}'
```

## 模块5: 消息舆情

| 输入字段 | Wind MCP工具 | 参数 | 说明 |
|---------|-------------|------|------|
| 公司公告 | document_data: get_company_announcements | windcode, period="recent" | 近期公告 |
| 行业新闻 | document_data: get_financial_news | keyword=行业名, period="today" | 当日新闻 |

调用示例:
```bash
# 获取公司公告
node scripts/cli.mjs call document_data get_company_announcements '{"windcode":"000001.SZ","period":"recent"}'

# 获取行业新闻
node scripts/cli.mjs call document_data get_financial_news '{"keyword":"芯片","period":"today"}'
```

## 模块6: 大盘流动性+ETF对冲

| 输入字段 | Wind MCP工具 | 参数 | 说明 |
|---------|-------------|------|------|
| 涨跌家数 | index_data: get_index_realtime_quotes | 全A指数 | 市场涨跌统计 |
| GC001逆回购 | bond_data: get_bond_quotes | windcode="GC001.GI" | 国债逆回购利率 |
| IF股指期货 | index_data: get_index_realtime_quotes | windcode="IF.CFE" | IF升贴水 |
| ETF溢价/折价 | fund_data: get_fund_realtime_quotes | ETF的windcode | ETF实时溢价率 |
| 行业ETF | fund_data: get_fund_realtime_quotes | 芯片/5G/PCB ETF windcode | 对应行业ETF |

常用ETF代码:
- 芯片ETF: 159995.SZ
- 5GETF: 515050.SH
- PCB相关: 可查对应行业ETF

调用示例:
```bash
# 获取IF股指期货
node scripts/cli.mjs call index_data get_index_realtime_quotes '{"windcode":"IF.CFE"}'

# 获取芯片ETF溢价率
node scripts/cli.mjs call fund_data get_fund_realtime_quotes '{"windcode":"159995.SZ"}'

# 获取GC001
node scripts/cli.mjs call bond_data get_bond_quotes '{"windcode":"GC001.GI"}'
```

## 模块7: 盘口细节+逆势补跌

| 输入字段 | Wind MCP工具 | 参数 | 说明 |
|---------|-------------|------|------|
| 分时成交明细 | stock_data: get_stock_intraday_data | windcode, type="tick" | 逐笔成交 |
| 大单砸盘 | stock_data: get_stock_capital_flow | windcode, order_type="large", intraday=true | 日内大单流向 |
| 板块分时(对比抗跌) | index_data: get_index_intraday_data | 板块指数windcode | 板块分时走势 |

调用示例:
```bash
# 获取分时数据
node scripts/cli.mjs call stock_data get_stock_intraday_data '{"windcode":"000001.SZ","type":"price_volume"}'

# 获取板块分时(对比用)
node scripts/cli.mjs call index_data get_index_intraday_data '{"windcode":"880001.WI"}'
```

## Wind代码格式说明

Wind代码格式为: `代码.市场后缀`
- 上交所: `.SH` (如 600519.SH)
- 深交所: `.SZ` (如 000001.SZ)
- 北交所: `.BJ`
- 中金所期货: `.CFE` (如 IF.CFE)
- 全球指数: `.GI` (如 NI225.GI)
- 场外基金/ETF: `.OF` 或 `.SZ/.SH`
- 板块指数: `.WI` (如 880001.WI)

## 注意事项

- Wind数据调用受积分限制(每日1000积分)，优先调用核心字段
- 分钟级数据(intraday)消耗积分较多，建议在关键时间点(冲高前后)集中调用
- 若Wind调用失败或积分不足，自动回退到用户手动填空模式
- 所有Wind数据以盘中实时切片为准，注意调用时间
- 具体工具参数以wind-mcp-skill/SKILL.md为准，本文档仅为映射参考
- 部分字段(如"小作文热度"、"一致性过热")需结合document_data数据由AI判断，Wind不直接提供
