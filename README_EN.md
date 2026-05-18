# Infection Semantic Drift Early Warning System for Outpatient Chief Complaints

## Project Overview

This system utilizes Jensen-Shannon divergence to detect semantic drift in outpatient chief complaint word frequency distributions, combined with EWMA control charts to establish historical baselines and generate early warning signals before infection control confirmation data becomes available. The system provides CLI colorized alert reports and Web visualization dashboards to help the infection control department intervene proactively.

## Core Technologies

- **Python**: Core engine (data adaptation, NLP, statistical analysis, EWMA control charts)
- **TypeScript/Node.js**: CLI tools and Web visualization service

## How It Works

1. **Data Collection**: Fetch chief complaint data from the outpatient system, grouped by date and department
2. **NLP Processing**: Use jieba word segmentation + TF-IDF vectorization to compute word frequency distributions
3. **Drift Detection**: Calculate JS-divergence between current window and historical baseline
4. **Anomaly Identification**: Detect drift exceeding baseline via EWMA control chart
5. **Tiered Alerting**: Trigger INFO/WARNING/CRITICAL alerts based on drift severity

## Installation

### Python Dependencies

```bash
pip install -r requirements.txt
```

### Node.js Dependencies

```bash
npm install
```

## Usage

### CLI Analysis

```bash
# Analyze all departments
python python/main.py --config config.yaml

# Specify department
python python/main.py --department 内科 --date 2024-01-15

# Output JSON
python python/main.py --output result.json
```

### TypeScript CLI

```bash
# Compile TypeScript
npm run build

# Analyze today's drift
npx cli analyze

# Analyze specific date
npx cli analyze --date 2024-01-15

# Specify output path
npx cli analyze --output result.json

# Quick demo with sample data
npx cli analyze --sample

# Generate alert report (all alerts)
npx cli report

# Filter by specific department
npx cli report --department 内科

# Filter by alert level
npx cli report --level WARNING

# Combined filter: 内科 + WARNING and above
npx cli report --department 内科 --level WARNING

# View current configuration
npx cli config --show

# Show help
npx cli --help
npx cli analyze --help
npx cli report --help
```

### Web Visualization

```bash
# Start the service
npm start

# Visit http://localhost:3000
```

## Configuration

The system is configured via the `config.yaml` file. A sample configuration file is located in the project root directory.

### Complete Configuration Reference

```yaml
# Data source configuration
data:
  source_file: "data/outpatient_chief_complaints.csv"  # Outpatient chief complaint data file path
  sample_file: "data/sample_data.csv"                 # Sample data file path

# Department configuration
departments:
  - 内科
  - 外科
  - 儿科
  - 妇产科
  - 急诊科

# Sliding window configuration
window:
  size_days: 7        # Sliding window size (days)
  stride_days: 1      # Sliding stride (days)

# EWMA configuration
ewma:
  lambda_: 0.3        # EWMA smoothing factor (0-1, smaller values emphasize history more)
  baseline_days: 30   # Baseline establishment period (days)

# Alert threshold configuration
alert:
  info_threshold: 0.05      # INFO level: JS-divergence > 0.05
  warning_threshold: 0.10   # WARNING level: JS-divergence > 0.10
  critical_threshold: 0.20  # CRITICAL level: JS-divergence > 0.20

# Medical terminology dictionary path
nlp:
  medical_dict: "data/medical_terms.txt"  # Medical terminology dictionary path
```

### Configuration Hot Reload

The system supports configuration file hot reload: after modifying `config.yaml`, no service restart is required; the next analysis will automatically load the new configuration.

## Architecture

### ASCII Architecture Diagram

```
┌─────────────┐     ┌──────────────┐     ┌────────────────┐
│  Outpatient  │────▶│  Data        │────▶│  NLP Engine    │
│  Data        │     │  Adapter     │     │                │
└─────────────┘     └──────────────┘     └──────────────┘
                                               │
                    ┌──────────────────────────┘
                    ▼
              ┌──────────────┐     ┌────────────────┐
              │ JS-divergence│────▶│  EWMA Control   │
              │              │     │  Chart          │
              └──────────────┘     └────────────────┘
                                           │
                    ┌──────────────────────┘
                    ▼
              ┌──────────────┐     ┌────────────────┐
              │  Alert       │────▶│  CLI / Web      │
              │  Engine      │     │                │
              └──────────────┘     └────────────────┘
```

### Mermaid Flowchart

```mermaid
flowchart TD
    A[Outpatient Chief Complaint Data] --> B[Data Adapter Layer]
    B --> C[NLP Engine<br/>jieba Segmentation + TF-IDF]
    C --> D[JS-divergence Drift Detection]
    D --> E[EWMA Control Chart]
    E --> F[Alert Engine]
    F --> G[CLI Colorized Report]
    F --> H[Web Visualization Dashboard]
    G --> I[Terminal Output]
    H --> J[Browser]
```

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
