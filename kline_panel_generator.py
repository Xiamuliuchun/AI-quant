"""
Tushare K线图面板生成器
使用 weekly 接口获取周K线数据，生成 HTML 可视化面板
"""
import requests
import json
import time
import os
from datetime import datetime

TOKEN = 'a2ababac8c61f35b7b85c9455cdfea9fc81dd89a1e2af011c8873ada'
URL = 'http://api.tushare.pro'
OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

def call_tushare(api_name, params, fields='', max_retries=3):
    """调用 tushare 接口，自动处理频率限制"""
    for attempt in range(max_retries):
        data = {'api_name': api_name, 'token': TOKEN, 'params': params, 'fields': fields}
        resp = requests.post(URL, json=data, timeout=30, proxies={'http': None, 'https': None})
        r = resp.json()
        if r.get('code') == 0:
            return r['data']
        # 频率限制，等待 65 秒后重试
        if '频率超限' in r.get('msg', ''):
            print(f'  频率限制，等待65秒... (尝试 {attempt+1}/{max_retries})')
            time.sleep(65)
            continue
        # 其他错误
        print(f'  错误: {r.get("msg", "")[:80]}')
        return None
    return None

def fetch_stock_data(ts_code, start_date, end_date):
    """获取股票周线数据"""
    print(f'获取 {ts_code} 周线数据 ({start_date} ~ {end_date})...')

    # 1. 获取股票基本信息
    print('  [1/2] 获取股票基本信息...')
    basic = call_tushare('stock_basic', {'ts_code': ts_code}, 'ts_code,name,industry,area')
    stock_name = ts_code
    industry = ''
    if basic and basic['items']:
        item = basic['items'][0]
        stock_name = item[1] or ts_code
        industry = item[2] or ''
        print(f'  股票名称: {stock_name} | 行业: {industry}')

    # 等待避免频率限制
    print('  等待65秒避免频率限制...')
    time.sleep(65)

    # 2. 获取周线数据
    print('  [2/2] 获取周线数据...')
    weekly = call_tushare('weekly', {'ts_code': ts_code, 'start_date': start_date, 'end_date': end_date})
    if not weekly:
        print('  获取周线数据失败!')
        return None

    fields = weekly['fields']
    items = weekly['items']
    print(f'  获取到 {len(items)} 条周线数据')

    # 转为字典列表
    records = [dict(zip(fields, item)) for item in items]
    # 按日期升序排列
    records.sort(key=lambda x: x['trade_date'])

    return {
        'ts_code': ts_code,
        'stock_name': stock_name,
        'industry': industry,
        'data': records,
        'fetch_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }

def generate_html(result, output_path):
    """生成 HTML K线图面板"""
    ts_code = result['ts_code']
    stock_name = result['stock_name']
    industry = result['industry']
    records = result['data']

    # 准备 ECharts 数据
    categories = [r['trade_date'] for r in records]  # 日期
    # K线数据: [open, close, low, high]
    ohlc = [[r['open'], r['close'], r['low'], r['high']] for r in records]
    # 成交量数据
    volumes = []
    for r in records:
        vol = r.get('vol', 0) or 0
        # 涨为红，跌为绿（中国股市惯例）
        color = '#ef232a' if r['close'] >= r['open'] else '#14b143'
        volumes.append({'value': vol, 'itemStyle': {'color': color}})

    # 最新价格信息
    last = records[-1] if records else {}
    first = records[0] if records else {}
    change_pct = ''
    if first and last and first.get('close') and last.get('close'):
        change_pct = round((last['close'] - first['close']) / first['close'] * 100, 2)

    json_data = json.dumps({
        'categories': categories,
        'ohlc': ohlc,
        'volumes': volumes,
        'stock_name': stock_name,
        'ts_code': ts_code,
        'industry': industry,
        'change_pct': change_pct,
        'last_close': last.get('close', 0),
        'last_date': last.get('trade_date', ''),
        'fetch_time': result['fetch_time'],
        'count': len(records)
    }, ensure_ascii=False)

    html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{stock_name}({ts_code}) 周K线图 - Tushare数据</title>
<script src="https://cdn.jsdelivr.net/npm/echarts@5.4.3/dist/echarts.min.js"></script>
<style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif; background: #f5f6fa; color: #2d3436; padding: 20px; }}
    .container {{ max-width: 1200px; margin: 0 auto; }}
    .header {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; border-radius: 12px; margin-bottom: 20px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }}
    .header h1 {{ font-size: 28px; margin-bottom: 8px; }}
    .header .info {{ display: flex; gap: 30px; flex-wrap: wrap; margin-top: 15px; }}
    .header .info-item {{ display: flex; flex-direction: column; }}
    .header .info-label {{ font-size: 12px; opacity: 0.8; }}
    .header .info-value {{ font-size: 20px; font-weight: bold; }}
    .price-up {{ color: #ff6b6b; }}
    .price-down {{ color: #51cf66; }}
    .chart-card {{ background: white; border-radius: 12px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 10px rgba(0,0,0,0.05); }}
    .chart-title {{ font-size: 16px; font-weight: 600; margin-bottom: 15px; color: #2d3436; border-left: 4px solid #667eea; padding-left: 10px; }}
    #kline-chart {{ width: 100%; height: 500px; }}
    .footer {{ text-align: center; padding: 20px; color: #636e72; font-size: 13px; }}
    .footer a {{ color: #667eea; text-decoration: none; }}
    .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 15px; margin-top: 15px; }}
    .stat-card {{ background: white; padding: 15px; border-radius: 8px; box-shadow: 0 2px 6px rgba(0,0,0,0.05); text-align: center; }}
    .stat-label {{ font-size: 12px; color: #636e72; margin-bottom: 5px; }}
    .stat-value {{ font-size: 18px; font-weight: bold; color: #2d3436; }}
</style>
</head>
<body>
<div class="container">
    <div class="header">
        <h1>📈 {stock_name} <span style="font-size:16px;opacity:0.8;">({ts_code})</span></h1>
        <div style="font-size:14px;opacity:0.9;">行业: {industry or '未知'} | 数据来源: Tushare | 周K线</div>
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

    <div class="stats" id="stats"></div>

    <div class="chart-card">
        <div class="chart-title">K线图 + 成交量（中国惯例：红涨绿跌）</div>
        <div id="kline-chart"></div>
    </div>

    <div class="footer">
        数据获取时间: {result['fetch_time']} | 数据来源: <a href="https://tushare.pro" target="_blank">Tushare</a> |
        生成工具: WorkBuddy
    </div>
</div>

<script>
const rawData = {json_data};

// 填充头部信息
document.getElementById('last-price').textContent = rawData.last_close.toFixed(2);
document.getElementById('last-date').textContent = rawData.last_date;
document.getElementById('data-count').textContent = rawData.count + ' 周';

const changeEl = document.getElementById('change-pct');
changeEl.textContent = (rawData.change_pct >= 0 ? '+' : '') + rawData.change_pct + '%';
changeEl.className = 'info-value ' + (rawData.change_pct >= 0 ? 'price-up' : 'price-down');

// 统计信息
const ohlcData = rawData.ohlc;
let high = -Infinity, low = Infinity, totalVol = 0;
ohlcData.forEach(d => {{
    if (d[3] > high) high = d[3];
    if (d[2] < low) low = d[2];
}});
rawData.volumes.forEach(v => totalVol += v.value);

const stats = [
    {{label: '区间最高价', value: high.toFixed(2), color: '#ef232a'}},
    {{label: '区间最低价', value: low.toFixed(2), color: '#14b143'}},
    {{label: '总成交量(手)', value: (totalVol/10000).toFixed(2) + '万', color: '#667eea'}},
    {{label: '平均周成交量', value: (totalVol/rawData.count/10000).toFixed(2) + '万', color: '#fd7e14'}},
];

document.getElementById('stats').innerHTML = stats.map(s =>
    `<div class="stat-card"><div class="stat-label">${{s.label}}</div><div class="stat-value" style="color:${{s.color}}">${{s.value}}</div></div>`
).join('');

// ECharts K线图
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
            let html = `<div style="font-weight:bold;margin-bottom:5px;">${{date}}</div>`;
            params.forEach(p => {{
                if (p.seriesName === 'K线') {{
                    const d = p.data;
                    const color = d[1] >= d[0] ? '#ef232a' : '#14b143';
                    const chg = d[1] >= d[0] ? '+' : '';
                    html += `<div>开: <span style="color:${{color}}">${{d[0].toFixed(2)}}</span></div>`;
                    html += `<div>收: <span style="color:${{color}}">${{d[1].toFixed(2)}}</span></div>`;
                    html += `<div>低: <span style="color:${{color}}">${{d[2].toFixed(2)}}</span></div>`;
                    html += `<div>高: <span style="color:${{color}}">${{d[3].toFixed(2)}}</span></div>`;
                }} else if (p.seriesName === '成交量') {{
                    html += `<div>量: <span style="color:#667eea">${{(p.data.value/10000).toFixed(2)}}万手</span></div>`;
                }}
            }});
            return html;
        }}
    }},
    axisPointer: {{ link: {{ xAxisIndex: 'all' }} }},
    grid: [
        {{ left: '8%', right: '5%', top: '5%', height: '58%' }},
        {{ left: '8%', right: '5%', top: '70%', height: '22%' }}
    ],
    xAxis: [
        {{
            type: 'category',
            data: rawData.categories,
            scale: true,
            boundaryGap: true,
            axisLine: {{ onZero: false }},
            splitLine: {{ show: false }},
            axisLabel: {{ fontSize: 11, color: '#636e72' }}
        }},
        {{
            type: 'category',
            gridIndex: 1,
            data: rawData.categories,
            scale: true,
            boundaryGap: true,
            axisLine: {{ onZero: false }},
            splitLine: {{ show: false }},
            axisLabel: {{ show: false }}
        }}
    ],
    yAxis: [
        {{
            scale: true,
            splitArea: {{ show: true, areaStyle: {{ color: ['#fafafa', '#ffffff'] }} }},
            axisLabel: {{ fontSize: 11, color: '#636e72' }}
        }},
        {{
            gridIndex: 1,
            splitNumber: 2,
            axisLabel: {{ fontSize: 11, color: '#636e72', formatter: v => (v/10000).toFixed(0) + '万' }},
            splitLine: {{ show: false }}
        }}
    ],
    dataZoom: [
        {{
            type: 'inside',
            xAxisIndex: [0, 1],
            start: 0,
            end: 100
        }},
        {{
            show: true,
            type: 'slider',
            xAxisIndex: [0, 1],
            top: '94%',
            start: 0,
            end: 100,
            height: 20
        }}
    ],
    series: [
        {{
            name: 'K线',
            type: 'candlestick',
            data: ohlcData,
            itemStyle: {{
                color: '#ef232a',        // 阳线（涨）- 红色
                color0: '#14b143',       // 阴线（跌）- 绿色
                borderColor: '#ef232a',
                borderColor0: '#14b143'
            }}
        }},
        {{
            name: '成交量',
            type: 'bar',
            xAxisIndex: 1,
            yAxisIndex: 1,
            data: rawData.volumes
        }}
    ]
}};

chart.setOption(option);
window.addEventListener('resize', () => chart.resize());
</script>
</body>
</html>'''

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f'  HTML 面板已生成: {output_path}')

def main():
    # 平安银行，近1年周线数据
    ts_code = '000001.SZ'
    start_date = '20240701'
    end_date = '20250701'

    print('='*60)
    print(f'  Tushare K线图面板生成器')
    print(f'  股票: {ts_code} | 区间: {start_date} ~ {end_date}')
    print(f'  注意: 120积分有频率限制(1次/分钟)，需耐心等待')
    print('='*60)

    result = fetch_stock_data(ts_code, start_date, end_date)
    if not result:
        print('获取数据失败，请稍后重试')
        return

    output_path = os.path.join(OUTPUT_DIR, 'kline_panel.html')
    generate_html(result, output_path)

    print()
    print('='*60)
    print(f'  完成！请打开查看: {output_path}')
    print('='*60)

if __name__ == '__main__':
    main()
