# AI Quant - 中芯国际 K线分析面板

本项目通过 Python 脚本获取中芯国际（SMIC）A股与港股近一年日线交易数据，生成交互式 K线图对比面板。

## 在线预览

👉 [点击访问 K线对比面板](https://waanng.github.io/ai-quant/)

## 数据来源

- **A股**: 688981.SH（科创板）— 东方财富接口
- **港股**: 00981.HK — 东方财富接口

## 文件说明

| 文件 | 说明 |
|------|------|
| `index.html` | 主页面：A股 vs 港股 交互式对比面板 |
| `smic_comparison_panel.html` | 同上（备份） |
| `smic_kline_panel.html` | 中芯国际 A股 单股 K线图 |
| `smic_a_share.csv` | A股 688981.SH 原始日线数据（243条） |
| `smic_hk_share.csv` | 港股 00981.HK 原始日线数据（245条） |
| `smic_daily_data.csv` | 中芯国际 A股 日线数据（另一份） |
| `smic_comparison.py` | A股 vs 港股 面板生成脚本 |
| `smic_kline_panel.py` | A股单股 面板生成脚本 |

## 面板特性

- 📈 **双市场 K线图**：分别展示 A股和港股日K线 + 成交量
- 📊 **归一化走势对比**：以首日收盘价为基准=100，直观对比涨跌同步性
- 🖱️ **鼠标悬停详情**：显示每日开盘价/收盘价/最高价/最低价/成交量
- 🔍 **底部缩放滑块**：可拖拽查看任意时段
- 🇨🇳 **中国惯例**：红涨绿跌

## 技术栈

- Python + requests（数据获取）
- ECharts 5.4（图表渲染）
- 东方财富免费数据接口

## 使用方式

```bash
# 生成 A股 vs 港股对比面板
python smic_comparison.py

# 生成 A股单股 K线图面板
python smic_kline_panel.py
```

## 免责声明

本项目仅供学习和研究使用，不构成投资建议。股市有风险，投资需谨慎。
