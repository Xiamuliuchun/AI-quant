import os
import sys
import tushare as ts

# 从项目目录读取 token
token_path = os.path.join(os.path.dirname(__file__), '.tushare_token.txt')
with open(token_path, 'r') as f:
    token = f.read().strip()

# 直接用 token 创建 pro_api，不调用 set_token (避免写 home 目录)
pro = ts.pro_api(token)

# 测试：获取股票基本信息
df = pro.stock_basic(exchange='', list_status='L', fields='ts_code,symbol,name,area,industry')
print(f'Tushare 连接成功！共有 {len(df)} 只股票')
print(df.head(10))
