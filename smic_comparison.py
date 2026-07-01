"""
中芯国际 A股(688981.SH) vs 港股(00981.HK) 对比面板
获取近一年日线数据，生成对比K线图面板
"""
import requests
import json
import os
import csv
from datetime import datetime

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))


def fetch_kline(secid, name):
    """从东方财富获取日线数据"""
    url = (
        f'http://push2his.eastmoney.com/api/qt/stock/kline/get?'
        f'secid={secid}&fields1=f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f13&'
        f'fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61&'
        f'klt=101&fqt=0&beg=20240701&end=20250701'
    )
    resp = requests.get(url, timeout=30, proxies={'http': None, 'https': None})
    r = resp.json()
    if not r.get('data') or not r['data'].get('klines'):
        print(f'  {name} 获取失败')
        return None
    records = []
    for line in r['data']['klines']:
        parts = line.split(',')
        records.append({
            'trade_date': parts[0],
            'open': float(parts[1]),
            'close': float(parts[2]),
            'low': float(parts[3]),
            'high': float(parts[4]),
            'vol': float(parts[5]),
            'amount': float(parts[6]),
            'amplitude': float(parts[7]),
            'pct_change': float(parts[8]),
            'change': float(parts[9]),
            'turnover': float(parts[10]),
        })
    print(f'  {name}: {len(records)} 条日线')
    return records


def save_csv(records, filepath):
    with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=records[0].keys())
        w.writeheader()
        w.writerows(records)


def align_data(a_data, hk_data):
    """对齐两个市场的日期，填充缺失日期"""
    all_dates = sorted(set(r['trade_date'] for r in a_data) | set(r['trade_date'] for r in hk_data))
    a_map = {r['trade_date']: r for r in a_data}
    hk_map = {r['trade_date']: r for r in hk_data}

    rows = []
    for d in all_dates:
        a = a_map.get(d)
        h = hk_map.get(d)
        rows.append({
            'date': d,
            'a_open': a['open'] if a else None,
            'a_close': a['close'] if a else None,
            'a_low': a['low'] if a else None,
            'a_high': a['high'] if a else None,
            'a_vol': a['vol'] if a else None,
            'a_amount': a['amount'] if a else None,
            'a_pct': a['pct_change'] if a else None,
            'hk_open': h['open'] if h else None,
            'hk_close': h['close'] if h else None,
            'hk_low': h['low'] if h else None,
            'hk_high': h['high'] if h else None,
            'hk_vol': h['vol'] if h else None,
            'hk_amount': h['amount'] if h else None,
            'hk_pct': h['pct_change'] if h else None,
            'has_a': a is not None,
            'has_hk': h is not None,
        })
    return rows


def generate_html(a_data, hk_data, html_path):
    """生成对比 K线图面板"""
    # 对齐数据
    aligned = align_data(a_data, hk_data)

    dates = [r['date'] for r in aligned]
    counts = {
        'a': sum(1 for r in aligned if r['has_a']),
        'hk': sum(1 for r in aligned if r['has_hk']),
    }

    # A股 K线 + 成交量
    a_ohlc = [[r['a_open'], r['a_close'], r['a_low'], r['a_high']] if r['has_a'] else None for r in aligned]
    a_vol = [{'value': r['a_vol'], 'itemStyle': {'color': '#ef232a' if r.get('a_close') and r['a_close'] >= r.get('a_open', 0) else '#14b143'}} if r['has_a'] else None for r in aligned]

    # 港股 K线 + 成交量（港元价格）
    hk_ohlc = [[r['hk_open'], r['hk_close'], r['hk_low'], r['hk_high']] if r['has_hk'] else None for r in aligned]
    hk_vol = [{'value': r['hk_vol'], 'itemStyle': {'color': '#f39c12' if r.get('hk_close') and r['hk_close'] >= r.get('hk_open', 0) else '#3498db'}} if r['has_hk'] else None for r in aligned]

    # 按百分比归一化的 price（以首日为基准 = 100）
    # 只取两日同时有数据的点
    first_a = next((r for r in aligned if r['has_a']), None)
    first_hk = next((r for r in aligned if r['has_hk']), None)
    a_base = first_a['a_close'] if first_a else 100
    hk_base = first_hk['hk_close'] if first_hk else 100

    norm_a = [round(r['a_close'] / a_base * 100, 2) if r['has_a'] else None for r in aligned]
    norm_hk = [round(r['hk_close'] / hk_base * 100, 2) if r['has_hk'] else None for r in aligned]

    # 统计信息
    a_valid = [r for r in aligned if r['has_a']]
    hk_valid = [r for r in aligned if r['has_hk']]
    a_last = a_valid[-1] if a_valid else None
    hk_last = hk_valid[-1] if hk_valid else None
    a_first = a_valid[0] if a_valid else None
    hk_first = hk_valid[0] if hk_valid else None

    def pct(begin, end):
        if begin and end: return round((end - begin) / begin * 100, 2)
        return 0

    a_chg = pct(a_first['a_close'] if a_first else 0, a_last['a_close'] if a_last else 0)
    hk_chg = pct(hk_first['hk_close'] if hk_first else 0, hk_last['hk_close'] if hk_last else 0)
    a_high_val = max(r['a_high'] for r in a_valid)
    a_low_val = min(r['a_low'] for r in a_valid)
    hk_high_val = max(r['hk_high'] for r in hk_valid)
    hk_low_val = min(r['hk_low'] for r in hk_valid)
    a_total_vol = sum(r['a_vol'] for r in a_valid)
    hk_total_vol = sum(r['hk_vol'] for r in hk_valid)

    data_json = json.dumps({
        'dates': dates,
        'a_ohlc': a_ohlc, 'a_vol': a_vol,
        'hk_ohlc': hk_ohlc, 'hk_vol': hk_vol,
        'norm_a': norm_a, 'norm_hk': norm_hk,
        'counts': counts,
        'a_last_close': a_last['a_close'] if a_last else 0,
        'hk_last_close': hk_last['hk_close'] if hk_last else 0,
        'a_last_date': a_last['date'] if a_last else '',
        'hk_last_date': hk_last['date'] if hk_last else '',
        'a_chg': a_chg, 'hk_chg': hk_chg,
        'a_high': a_high_val, 'a_low': a_low_val,
        'hk_high': hk_high_val, 'hk_low': hk_low_val,
        'a_total_vol': round(a_total_vol / 10000, 1),  # 万手
        'hk_total_vol': round(hk_total_vol / 10000, 1),
    }, ensure_ascii=False)

    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>中芯国际 A股 vs 港股 对比面板</title>
<script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
<style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif; background: #f5f6fa; color: #2d3436; padding: 20px; }}
    .container {{ max-width: 1400px; margin: 0 auto; }}
    .header {{ background: linear-gradient(135deg, #2c3e50 0%, #34495e 100%); color: white; padding: 30px; border-radius: 12px; margin-bottom: 20px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }}
    .header h1 {{ font-size: 26px; margin-bottom: 6px; }}
    .header .sub {{ font-size: 13px; opacity: 0.85; }}
    .compare-row {{ display: grid; grid-template-columns: 1fr 1fr; gap: 15px; margin-bottom: 20px; }}
    .card {{ background: white; border-radius: 12px; padding: 20px; box-shadow: 0 2px 10px rgba(0,0,0,0.05); }}
    .card-title {{ font-size: 15px; font-weight: 600; margin-bottom: 12px; border-left: 4px solid #3498db; padding-left: 10px; }}
    .card-title.cn {{ border-left-color: #e74c3c; }}
    .card-title.hk {{ border-left-color: #f39c12; }}
    .chart-box {{ width: 100%; height: 420px; }}
    .chart-box-compare {{ width: 100%; height: 380px; }}
    .info {{ display: flex; gap: 20px; flex-wrap: wrap; margin-bottom: 15px; }}
    .info-item {{ display: flex; flex-direction: column; }}
    .info-label {{ font-size: 11px; opacity: 0.8; }}
    .info-value {{ font-size: 16px; font-weight: bold; }}
    .up {{ color: #ef232a; }} .down {{ color: #14b143; }}
    .footer {{ text-align: center; padding: 20px; color: #636e72; font-size: 12px; }}
    .label-cn {{ background: #e74c3c; color: white; padding: 2px 8px; border-radius: 4px; font-size: 12px; margin-right: 8px; }}
    .label-hk {{ background: #f39c12; color: white; padding: 2px 8px; border-radius: 4px; font-size: 12px; margin-right: 8px; }}
</style>
</head>
<body>
<div class="container">
    <div class="header">
        <h1>中芯国际 SMIC — A股 vs 港股 对比</h1>
        <div class="sub">
            <span class="label-cn">A股 688981.SH</span> 人民币(RMB)
            <span class="label-hk" style="margin-left:20px;">港股 00981.HK</span> 港币(HKD)
        </div>
    </div>

    <!-- A股 / 港股 基本信息 -->
    <div class="compare-row">
        <div class="card">
            <div class="card-title cn">🇨🇳 A股 688981.SH 近一年日K线</div>
            <div class="info">
                <div class="info-item"><span class="info-label">最新收盘</span><span class="info-value" id="a-price">--</span></div>
                <div class="info-item"><span class="info-label">最高价</span><span class="info-value up" id="a-high">--</span></div>
                <div class="info-item"><span class="info-label">最低价</span><span class="info-value down" id="a-low">--</span></div>
                <div class="info-item"><span class="info-label">近一年涨跌</span><span class="info-value" id="a-chg">--</span></div>
                <div class="info-item"><span class="info-label">数据条数</span><span class="info-value" id="a-count">--</span></div>
            </div>
            <div class="chart-box" id="a-chart"></div>
        </div>
        <div class="card">
            <div class="card-title hk">🇭🇰 港股 00981.HK 近一年日K线</div>
            <div class="info">
                <div class="info-item"><span class="info-label">最新收盘</span><span class="info-value" id="hk-price">--</span></div>
                <div class="info-item"><span class="info-label">最高价</span><span class="info-value up" id="hk-high">--</span></div>
                <div class="info-item"><span class="info-label">最低价</span><span class="info-value down" id="hk-low">--</span></div>
                <div class="info-item"><span class="info-label">近一年涨跌</span><span class="info-value" id="hk-chg">--</span></div>
                <div class="info-item"><span class="info-label">数据条数</span><span class="info-value" id="hk-count">--</span></div>
            </div>
            <div class="chart-box" id="hk-chart"></div>
        </div>
    </div>

    <!-- 走势对比 -->
    <div class="card" style="margin-bottom:20px;">
        <div class="card-title">归一化走势对比（基准=100）</div>
        <div class="chart-box-compare" id="compare-chart"></div>
    </div>

    <div class="footer">
        数据生成: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 数据源: 东方财富 | 生成工具: WorkBuddy
    </div>
</div>

<script>
const D = {data_json};

// === 填充头部 ===
function setVal(id, val, cls) {{
    var el = document.getElementById(id);
    el.textContent = val;
    if (cls) el.className = 'info-value ' + cls;
}}
setVal('a-price', D.a_last_close.toFixed(2));
setVal('a-high', D.a_high.toFixed(2), 'up');
setVal('a-low', D.a_low.toFixed(2), 'down');
setVal('a-count', D.counts.a + ' 日');
setVal('a-chg', (D.a_chg >= 0 ? '+' : '') + D.a_chg + '%', D.a_chg >= 0 ? 'up' : 'down');
setVal('hk-price', D.hk_last_close.toFixed(2));
setVal('hk-high', D.hk_high.toFixed(2), 'up');
setVal('hk-low', D.hk_low.toFixed(2), 'down');
setVal('hk-count', D.counts.hk + ' 日');
setVal('hk-chg', (D.hk_chg >= 0 ? '+' : '') + D.hk_chg + '%', D.hk_chg >= 0 ? 'up' : 'down');

// === 通用 K线配置 ===
function klineOption(data, volData, dates, currency) {{
    return {{
        animation: false,
        tooltip: {{
            trigger: 'axis', axisPointer: {{ type: 'cross' }},
            backgroundColor: 'rgba(50,50,50,0.9)',
            formatter: function(ps) {{
                var date = ps[0].axisValue;
                var h = '<div style="font-weight:bold;margin-bottom:4px;">' + date + '</div>';
                ps.forEach(function(p) {{
                    if (p.seriesName === 'K') {{
                        var d = p.data; if (!d) return;
                        var c = d[1] >= d[0] ? '#ef232a' : '#14b143';
                        h += '开:' + d[0].toFixed(2) + ' 收:<span style="color:'+c+'">' + d[1].toFixed(2) + '</span><br>';
                        h += '低:' + d[2].toFixed(2) + ' 高:' + d[3].toFixed(2) + '<br>';
                    }} else if (p.seriesName === '量') {{
                        if (!p.data) return;
                        h += '量:' + (p.data.value/10000).toFixed(2) + '万手';
                    }}
                }});
                return h;
            }}
        }},
        grid: [{{ left: '8%', right: '5%', top: '5%', height: '52%' }}, {{ left: '8%', right: '5%', top: '64%', height: '18%' }}],
        xAxis: [
            {{ type: 'category', data: dates, scale: true, boundaryGap: true, splitLine: {{ show: false }}, axisLabel: {{ fontSize: 10, color: '#636e72', rotate: 30 }} }},
            {{ type: 'category', gridIndex: 1, data: dates, scale: true, boundaryGap: true, splitLine: {{ show: false }}, axisLabel: {{ show: false }} }}
        ],
        yAxis: [
            {{ scale: true, axisLabel: {{ fontSize: 10, formatter: v => v.toFixed(0) }} }},
            {{ gridIndex: 1, splitNumber: 2, axisLabel: {{ fontSize: 10, formatter: v => (v/10000).toFixed(0) + '万' }} }}
        ],
        dataZoom: [{{ type: 'inside', xAxisIndex: [0,1], start: 0, end: 100 }}],
        series: [
            {{ name: 'K', type: 'candlestick', data: data, itemStyle: {{ color: '#ef232a', color0: '#14b143', borderColor: '#ef232a', borderColor0: '#14b143' }}, connectNulls: false }},
            {{ name: '量', type: 'bar', xAxisIndex: 1, yAxisIndex: 1, data: volData }}
        ]
    }};
}}

// === A股 K线 ===
var aChart = echarts.init(document.getElementById('a-chart'));
aChart.setOption(klineOption(D.a_ohlc, D.a_vol, D.dates, 'RMB'));

// === 港股 K线 ===
var hkChart = echarts.init(document.getElementById('hk-chart'));
hkChart.setOption(klineOption(D.hk_ohlc, D.hk_vol, D.dates, 'HKD'));

// === 走势对比 ===
var cmpChart = echarts.init(document.getElementById('compare-chart'));
cmpChart.setOption({{
    animation: false,
    tooltip: {{ trigger: 'axis' }},
    legend: {{ data: ['A股(688981)','港股(00981)'], top: 5 }},
    grid: {{ left: '8%', right: '5%', top: '12%', bottom: '8%' }},
    xAxis: {{ type: 'category', data: D.dates, boundaryGap: false, axisLabel: {{ fontSize: 10, rotate: 30 }} }},
    yAxis: {{
        type: 'value', name: '归一化价格', axisLabel: {{ formatter: '{{value}}%' }},
        scale: true, splitLine: {{ lineStyle: {{ type: 'dashed', color: '#e0e0e0' }} }}
    }},
    dataZoom: [{{ type: 'inside', start: 0, end: 100 }}, {{ show: true, type: 'slider', bottom: 5, height: 18, start: 0, end: 100 }}],
    series: [
        {{ name: 'A股(688981)', type: 'line', data: D.norm_a, connectNulls: true, smooth: true, lineStyle: {{ color: '#e74c3c', width: 2 }}, itemStyle: {{ color: '#e74c3c' }}, symbol: 'none' }},
        {{ name: '港股(00981)', type: 'line', data: D.norm_hk, connectNulls: true, smooth: true, lineStyle: {{ color: '#f39c12', width: 2 }}, itemStyle: {{ color: '#f39c12' }}, symbol: 'none' }}
    ]
}});

window.addEventListener('resize', function() {{ aChart.resize(); hkChart.resize(); cmpChart.resize(); }});
</script>
</body>
</html>'''

    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html)


def main():
    print('=' * 60)
    print('  中芯国际 A股(688981.SH) vs 港股(00981.HK) 对比面板')
    print('=' * 60)

    # 1. 获取数据
    print('\n[1/3] 获取数据...')
    a_data = fetch_kline('1.688981', 'A股 688981.SH')
    hk_data = fetch_kline('116.00981', '港股 00981.HK')

    if not a_data or not hk_data:
        print('数据获取失败!')
        return

    # 2. 保存 CSV
    print('\n[2/3] 保存 CSV...')
    save_csv(a_data, os.path.join(OUTPUT_DIR, 'smic_a_share.csv'))
    save_csv(hk_data, os.path.join(OUTPUT_DIR, 'smic_hk_share.csv'))
    print('  smic_a_share.csv (A股)')
    print('  smic_hk_share.csv (港股)')

    # 3. 生成 HTML
    print('\n[3/3] 生成对比面板...')
    html_path = os.path.join(OUTPUT_DIR, 'smic_comparison_panel.html')
    generate_html(a_data, hk_data, html_path)

    print()
    print('=' * 60)
    print(f'  完成！')
    print(f'  A股数据: smic_a_share.csv')
    print(f'  港股数据: smic_hk_share.csv')
    print(f'  对比面板: smic_comparison_panel.html')
    print('=' * 60)


if __name__ == '__main__':
    main()
