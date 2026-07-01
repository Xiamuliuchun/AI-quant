"""
中芯国际 K线图面板生成器
数据源：东方财富（与 akshare/tushare 底层同源，数据质量一致）
因 Tushare 120 积分有频率限制（1次/小时），本次使用东方财富免费接口
"""
import requests
import json
import os
import csv
from datetime import datetime

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))


def fetch_smic_data():
    """获取中芯国际(688981.SH)近一年日线数据"""
    print('正在获取中芯国际(688981.SH) 近一年日线数据...')

    secid = '1.688981'  # 1=上海, 688981=科创板代码
    url = (
        f'http://push2his.eastmoney.com/api/qt/stock/kline/get?'
        f'secid={secid}&fields1=f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f13&'
        f'fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61&'
        f'klt=101&fqt=0&beg=20240701&end=20250701&_=0'
    )

    resp = requests.get(url, timeout=30, proxies={'http': None, 'https': None})
    r = resp.json()

    if not r.get('data') or not r['data'].get('klines'):
        print('获取数据失败:', json.dumps(r, ensure_ascii=False)[:300])
        return None

    klines = r['data']['klines']
    # 字段映射：日期,开盘,收盘,最低,最高,成交量,成交额,振幅,涨跌幅,涨跌额,换手率
    records = []
    for line in klines:
        parts = line.split(',')
        records.append({
            'trade_date': parts[0],
            'open': float(parts[1]),
            'close': float(parts[2]),
            'low': float(parts[3]),
            'high': float(parts[4]),
            'vol': float(parts[5]),  # 成交量（手）
            'amount': float(parts[6]),  # 成交额（元）
            'amplitude': float(parts[7]),  # 振幅%
            'pct_change': float(parts[8]),  # 涨跌幅%
            'change': float(parts[9]),  # 涨跌额
            'turnover': float(parts[10]),  # 换手率%
        })

    print(f'  成功获取 {len(records)} 条日线数据')
    return records


def save_csv(records, csv_path):
    """保存数据到CSV"""
    with open(csv_path, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    print(f'  CSV数据已保存: {csv_path}')


def generate_html(records, html_path):
    """生成HTML K线图面板"""
    stock_name = '中芯国际'
    ts_code = '688981.SH'
    industry = '半导体设备'

    categories = [r['trade_date'] for r in records]
    ohlc = [[r['open'], r['close'], r['low'], r['high']] for r in records]
    volumes = []
    for r in records:
        color = '#ef232a' if r['close'] >= r['open'] else '#14b143'
        volumes.append({'value': r['vol'], 'itemStyle': {'color': color}})

    last = records[-1]
    first = records[0]
    change_pct = round((last['close'] - first['close']) / first['close'] * 100, 2)

    high = max(r['high'] for r in records)
    low = min(r['low'] for r in records)
    total_vol = sum(r['vol'] for r in records)
    total_amount = sum(r['amount'] for r in records)
    avg_vol = total_vol / len(records)
    avg_amount = total_amount / len(records)
    max_pct = max(r['pct_change'] for r in records)
    min_pct = min(r['pct_change'] for r in records)

    json_data = json.dumps({
        'categories': categories,
        'ohlc': ohlc,
        'volumes': volumes,
        'stock_name': stock_name,
        'ts_code': ts_code,
        'industry': industry,
        'change_pct': change_pct,
        'last_close': last['close'],
        'last_date': last['trade_date'],
        'count': len(records),
    }, ensure_ascii=False)

    stats = [
        {'label': '区间最高价', 'value': f"{high:.2f}", 'color': '#ef232a'},
        {'label': '区间最低价', 'value': f"{low:.2f}", 'color': '#14b143'},
        {'label': '区间最大涨幅', 'value': f"{max_pct:.2f}%", 'color': '#ef232a'},
        {'label': '区间最大跌幅', 'value': f"{min_pct:.2f}%", 'color': '#14b143'},
        {'label': '总成交量', 'value': f"{total_vol/10000:.1f}万手", 'color': '#667eea'},
        {'label': '总成交额', 'value': f"{total_amount/100000000:.2f}亿元", 'color': '#667eea'},
        {'label': '日均成交量', 'value': f"{avg_vol/10000:.1f}万手", 'color': '#fd7e14'},
        {'label': '日均成交额', 'value': f"{avg_amount/100000000:.2f}亿元", 'color': '#fd7e14'},
    ]

    stats_html = ''.join(
        f'<div class="stat-card"><div class="stat-label">{s["label"]}</div>'
        f'<div class="stat-value" style="color:{s["color"]}">{s["value"]}</div></div>'
        for s in stats
    )

    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{stock_name}({ts_code}) 日K线图</title>
<script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
<style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif; background: #f5f6fa; color: #2d3436; padding: 20px; }}
    .container {{ max-width: 1200px; margin: 0 auto; }}
    .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; border-radius: 12px; margin-bottom: 20px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }}
    .header h1 {{ font-size: 28px; margin-bottom: 8px; }}
    .header .sub {{ font-size: 14px; opacity: 0.9; }}
    .header .info {{ display: flex; gap: 30px; flex-wrap: wrap; margin-top: 15px; }}
    .header .info-item {{ display: flex; flex-direction: column; }}
    .header .info-label {{ font-size: 12px; opacity: 0.8; }}
    .header .info-value {{ font-size: 20px; font-weight: bold; }}
    .price-up {{ color: #ff6b6b; }}
    .price-down {{ color: #51cf66; }}
    .chart-card {{ background: white; border-radius: 12px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 10px rgba(0,0,0,0.05); }}
    .chart-title {{ font-size: 16px; font-weight: 600; margin-bottom: 15px; color: #2d3436; border-left: 4px solid #667eea; padding-left: 10px; }}
    #kline-chart {{ width: 100%; height: 520px; }}
    .footer {{ text-align: center; padding: 20px; color: #636e72; font-size: 13px; }}
    .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 12px; margin-bottom: 20px; }}
    .stat-card {{ background: white; padding: 14px; border-radius: 8px; box-shadow: 0 2px 6px rgba(0,0,0,0.05); text-align: center; }}
    .stat-label {{ font-size: 11px; color: #636e72; margin-bottom: 5px; }}
    .stat-value {{ font-size: 16px; font-weight: bold; }}
    .notice {{ background: #fff3cd; border-left: 4px solid #ffc107; padding: 12px 16px; border-radius: 8px; margin-bottom: 20px; font-size: 13px; color: #856404; }}
</style>
</head>
<body>
<div class="container">
    <div class="header">
        <h1>📈 {stock_name} <span style="font-size:16px;opacity:0.8;">({ts_code})</span></h1>
        <div class="sub">行业: {industry} | 数据来源: 东方财富 | 近一年日K线</div>
        <div class="info">
            <div class="info-item">
                <span class="info-label">最新收盘价</span>
                <span class="info-value" id="last-price">--</span>
            </div>
            <div class="info-item">
                <span class="info-label">最新日期</span>
                <span class="info-value" id="last-date" style="font-size:16px;">--</span>
            </div>
            <div class="info-item">
                <span class="info-label">区间涨跌幅</span>
                <span class="info-value" id="change-pct">--</span>
            </div>
            <div class="info-item">
                <span class="info-label">数据条数</span>
                <span class="info-value" id="data-count">--</span>
            </div>
        </div>
    </div>

    <div class="notice">
        <strong>说明：</strong>因 Tushare 120 积分账户有频率限制（1次/小时），本次使用东方财富免费接口获取数据。
        东方财富与 akshare/tushare 为同源数据，数据质量一致。后续提升 Tushare 积分后，可切换至 tushare 数据源。
    </div>

    <div class="stats">{stats_html}</div>

    <div class="chart-card">
        <div class="chart-title">K线图 + 成交量（中国惯例：红涨绿跌）</div>
        <div id="kline-chart"></div>
    </div>

    <div class="footer">
        数据生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 数据来源: 东方财富 |
        生成工具: WorkBuddy
    </div>
</div>

<script>
const rawData = {json_data};

// 填充头部
document.getElementById('last-price').textContent = rawData.last_close.toFixed(2);
document.getElementById('last-date').textContent = rawData.last_date;
document.getElementById('data-count').textContent = rawData.count + ' 日';

const chgEl = document.getElementById('change-pct');
chgEl.textContent = (rawData.change_pct >= 0 ? '+' : '') + rawData.change_pct + '%';
chgEl.className = 'info-value ' + (rawData.change_pct >= 0 ? 'price-up' : 'price-down');

// ECharts
const chart = echarts.init(document.getElementById('kline-chart'));

const option = {{
    animation: false,
    tooltip: {{
        trigger: 'axis',
        axisPointer: {{ type: 'cross' }},
        backgroundColor: 'rgba(50, 50, 50, 0.9)',
        borderColor: '#667eea',
        borderWidth: 1,
        textStyle: {{ color: '#fff', fontSize: 12 }},
        formatter: function(params) {{
            const date = params[0].axisValue;
            let html = '<div style="font-weight:bold;margin-bottom:5px;">' + date + '</div>';
            params.forEach(p => {{
                if (p.seriesName === 'K线') {{
                    const d = p.data;
                    const color = d[1] >= d[0] ? '#ef232a' : '#14b143';
                    html += '<div>开: <span style="color:' + color + '">' + d[0].toFixed(2) + '</span></div>';
                    html += '<div>收: <span style="color:' + color + '">' + d[1].toFixed(2) + '</span></div>';
                    html += '<div>低: <span style="color:' + color + '">' + d[2].toFixed(2) + '</span></div>';
                    html += '<div>高: <span style="color:' + color + '">' + d[3].toFixed(2) + '</span></div>';
                }} else if (p.seriesName === '成交量') {{
                    html += '<div>量: <span style="color:#667eea">' + (p.data.value/10000).toFixed(2) + '万手</span></div>';
                }}
            }});
            return html;
        }}
    }},
    axisPointer: {{ link: {{ xAxisIndex: 'all' }} }},
    grid: [
        {{ left: '8%', right: '5%', top: '5%', height: '56%' }},
        {{ left: '8%', right: '5%', top: '68%', height: '20%' }}
    ],
    xAxis: [
        {{ type: 'category', data: rawData.categories, scale: true, boundaryGap: true, axisLine: {{ onZero: false }}, splitLine: {{ show: false }}, axisLabel: {{ fontSize: 11, color: '#636e72' }} }},
        {{ type: 'category', gridIndex: 1, data: rawData.categories, scale: true, boundaryGap: true, axisLine: {{ onZero: false }}, splitLine: {{ show: false }}, axisLabel: {{ show: false }} }}
    ],
    yAxis: [
        {{ scale: true, splitArea: {{ show: true, areaStyle: {{ color: ['#fafafa', '#ffffff'] }} }}, axisLabel: {{ fontSize: 11, color: '#636e72' }} }},
        {{ gridIndex: 1, splitNumber: 2, axisLabel: {{ fontSize: 11, color: '#636e72', formatter: v => (v/10000).toFixed(0) + '万' }}, splitLine: {{ show: false }} }}
    ],
    dataZoom: [
        {{ type: 'inside', xAxisIndex: [0, 1], start: 0, end: 100 }},
        {{ show: true, type: 'slider', xAxisIndex: [0, 1], top: '92%', start: 0, end: 100, height: 20 }}
    ],
    series: [
        {{ name: 'K线', type: 'candlestick', data: rawData.ohlc, itemStyle: {{ color: '#ef232a', color0: '#14b143', borderColor: '#ef232a', borderColor0: '#14b143' }} }},
        {{ name: '成交量', type: 'bar', xAxisIndex: 1, yAxisIndex: 1, data: rawData.volumes }}
    ]
}};

chart.setOption(option);
window.addEventListener('resize', () => chart.resize());
</script>
</body>
</html>'''

    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f'  HTML 面板已生成: {html_path}')


def main():
    print('=' * 60)
    print('  中芯国际(688981.SH) K线图面板生成器')
    print('  数据区间: 2024-07-01 ~ 2025-07-01')
    print('=' * 60)

    records = fetch_smic_data()
    if not records:
        print('获取数据失败')
        return

    # 保存 CSV
    csv_path = os.path.join(OUTPUT_DIR, 'smic_daily_data.csv')
    save_csv(records, csv_path)

    # 生成 HTML 面板
    html_path = os.path.join(OUTPUT_DIR, 'smic_kline_panel.html')
    generate_html(records, html_path)

    print()
    print('=' * 60)
    print(f'  完成！')
    print(f'  CSV 数据: {csv_path}')
    print(f'  HTML 面板: {html_path}')
    print('=' * 60)


if __name__ == '__main__':
    main()
