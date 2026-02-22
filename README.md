# 黄金交易助手 (Gold Trading Assistant)

这是一个基于 Python Flask 和 Lightweight Charts 的实时黄金价格监控与技术分析工具。它能够从多个数据源获取黄金价格（包括国际现货黄金 XAU/USD 和黄金期货 GC=F），并计算多种技术指标，帮助交易者做出决策。

## 🌟 主要功能

### 🖥️ 前端功能 (用户界面)
- **实时图表**: 使用 TradingView 的 Lightweight Charts 库渲染高性能的交互式 K 线图。
- **多周期支持**: 支持切换 1分钟、5分钟、1小时、1天 等多个时间周期。
- **丰富指标**:
  - **SMA 50**: 50周期简单移动平均线（蓝色实线）。
  - **Bollinger Bands**: 布林带（上中下轨，淡蓝色区域）。
  - **ZigZag**: 趋势线，高低点连接（黄色虚线）。
  - **MACD**: 异同移动平均线，包含柱状图、DIFF线和DEA线（独立副图）。
  - **RSI**: 相对强弱指标，包含 70/30 超买超卖参考线（独立副图）。
- **交互式标记**:
  - **买卖信号**: 图表上自动标记买入（绿色箭头）和卖出（红色箭头）信号。
  - **顶底分型**: 自动识别局部高点（阻力位）和局部低点（支撑位）。
  - **十字光标同步**: 主图、MACD、RSI 图表的十字光标完全同步，方便对比分析。
- **实时数据**:
  - **自动刷新**: 每 60 秒自动获取最新数据。
  - **手动刷新**: 顶部工具栏提供手动刷新按钮。
- **信号面板**: 右下角实时显示 AI 分析出的交易信号（买入/卖出/观望）及其强度。
- **调试模式**: 可开启调试日志窗口查看底层数据流。

### ⚙️ 后端功能 (API & 数据处理)
- **多源数据获取**:
  - **国际现货 (XAU/USD)**: 通过 `gold-api.com` 获取实时现货价格。
  - **黄金期货 (GC=F)**: 通过 `yfinance` 获取历史 K 线数据，弥补现货数据在某些时间段的缺失（如周末）。
- **技术分析引擎**: 使用 `ta` 库计算各类指标 (RSI, MACD, Bollinger Bands, SMA)。
- **分形算法**: 自定义算法识别顶底分型 (Fractals) 和 ZigZag 趋势。
- **信号生成**: 基于指标状态（如 RSI 超买超卖、MACD 金叉死叉、均线突破）自动生成交易信号。
- **REST API**: 提供 `/api/data` 接口供前端调用，支持 `interval` 参数。

## 🛠️ 安装与部署

### 环境要求
- Python 3.9 或更高版本

### 1. 克隆或下载项目
```bash
git clone <your-repo-url>
cd huangjin_trade
```

### 2. 创建并激活虚拟环境 (推荐)
```bash
# macOS / Linux
python3 -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

### 3. 安装依赖
```bash
pip install -r requirements.txt
```

### 4. 运行应用
```bash
python app.py
```
启动成功后，终端会显示运行地址，通常为：
`http://127.0.0.1:5001`

### 5. 访问
在浏览器中打开 `http://127.0.0.1:5001` 即可使用。

## 📂 项目结构
- `app.py`: Flask 主程序，包含 API 接口和数据处理逻辑。
- `templates/index.html`: 前端页面，包含图表逻辑和 UI 交互。
- `get_gold_price.py`: 独立的命令行工具，用于快速查询当前金价。
- `get_gold_technical.py`: 独立的命令行工具，用于生成技术分析报告。
- `static/`: 静态资源文件（如 JS 库）。
- `requirements.txt`: 项目依赖列表。

## 📝 注意事项
- 由于使用 Yahoo Finance 和免费 API，数据可能会有少量延迟。
- 周末国际黄金市场休市，价格可能不会频繁变动，此时图表会显示最近一个交易日的数据。

## 🤝 贡献
欢迎提交 Issue 或 Pull Request 来改进这个工具！
