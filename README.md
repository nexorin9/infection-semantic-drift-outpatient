# 门诊主诉语义漂移院感先行预警系统

## 项目简介

本系统利用 Jensen-Shannon divergence 检测门诊主诉词频分布的语义漂移，结合 EWMA 控制图建立历史基线，在院感确诊数据产生之前发出早期预警信号。系统提供 CLI 彩色告警报告和 Web 可视化看板，帮助院感科提前干预。

## 核心技术

- **Python**：核心引擎（数据适配、NLP、统计分析、EWMA 控制图）
- **TypeScript/Node.js**：CLI 工具和 Web 可视化服务

## 工作原理

1. **数据采集**：从门诊系统获取主诉数据，按日期和科室分组
2. **NLP 处理**：使用 jieba 分词 + TF-IDF 向量化计算词频分布
3. **漂移检测**：计算当前窗口与历史基线的 JS-divergence
4. **异常识别**：通过 EWMA 控制图检测超出基线的漂移
5. **分级告警**：根据漂移程度触发 INFO/WARNING/CRITICAL 告警

## 安装

### Python 依赖

```bash
pip install -r requirements.txt
```

### Node.js 依赖

```bash
npm install
```

## 使用

### CLI 分析

```bash
# 分析所有科室
python python/main.py --config config.yaml

# 指定科室
python python/main.py --department 内科 --date 2024-01-15

# 输出JSON
python python/main.py --output result.json
```

### TypeScript CLI

```bash
# 编译 TypeScript
npm run build

# 分析今日漂移
npx cli analyze

# 指定日期分析
npx cli analyze --date 2024-01-15

# 指定输出路径
npx cli analyze --output result.json

# 使用示例数据快速演示
npx cli analyze --sample

# 生成告警报告（所有告警）
npx cli report

# 筛选特定科室的告警
npx cli report --department 内科

# 筛选告警级别
npx cli report --level WARNING

# 组合筛选：内科 + WARNING 及以上
npx cli report --department 内科 --level WARNING

# 查看当前配置
npx cli config --show

# 显示帮助
npx cli --help
npx cli analyze --help
npx cli report --help
```

### Web 可视化

```bash
# 启动服务
npm start

# 访问 http://localhost:3000
```

## 配置

本系统通过 `config.yaml` 文件进行配置。示例配置文件位于项目根目录。

### 完整配置项说明

```yaml
# 数据源配置
data:
  source_file: "data/outpatient_chief_complaints.csv"  # 门诊主诉数据文件路径
  sample_file: "data/sample_data.csv"                   # 示例数据文件路径

# 科室配置
departments:
  - 内科
  - 外科
  - 儿科
  - 妇产科
  - 急诊科

# 滑动窗口配置
window:
  size_days: 7        # 滑动窗口大小（天）
  stride_days: 1      # 滑动步长（天）

# EWMA 配置
ewma:
  lambda_: 0.3        # EWMA 平滑系数（0-1，越小越注重历史）
  baseline_days: 30   # 基线建立天数

# 告警阈值配置
alert:
  info_threshold: 0.05      # INFO 级别：JS-divergence > 0.05
  warning_threshold: 0.10   # WARNING 级别：JS-divergence > 0.10
  critical_threshold: 0.20  # CRITICAL 级别：JS-divergence > 0.20

# 医学术语词典路径
nlp:
  medical_dict: "data/medical_terms.txt"  # 医学术语词典路径
```

### 配置热更新

系统支持配置文件热更新：修改 `config.yaml` 后，无需重启服务，下次分析将自动加载新配置。

## 架构

### ASCII 架构图

```
┌─────────────┐     ┌──────────────┐     ┌────────────────┐
│  门诊数据    │────▶│  数据适配层   │────▶│  NLP引擎       │
└─────────────┘     └──────────────┘     └──────────────┘
                                               │
                    ┌──────────────────────────┘
                    ▼
              ┌──────────────┐     ┌────────────────┐
              │ JS-divergence│────▶│  EWMA控制图     │
              └──────────────┘     └────────────────┘
                                           │
                    ┌──────────────────────┘
                    ▼
              ┌──────────────┐     ┌────────────────┐
              │  告警引擎      │────▶│  CLI / Web     │
              └──────────────┘     └────────────────┘
```

### Mermaid 流程图

```mermaid
flowchart TD
    A[门诊主诉数据] --> B[数据适配层]
    B --> C[NLP引擎<br/>jieba分词 + TF-IDF]
    C --> D[JS-divergence漂移检测]
    D --> E[EWMA控制图]
    E --> F[告警引擎]
    F --> G[CLI彩色报告]
    F --> H[Web可视化看板]
    G --> I[终端输出]
    H --> J[浏览器]
```

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |