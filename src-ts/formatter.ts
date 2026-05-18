import chalk from 'chalk';

const LOG_LEVEL = process.env.LOG_LEVEL || 'info';

function log(level: 'info' | 'warn' | 'error' | 'debug', message: string): void {
  if (level === 'error') {
    console.error(`[${new Date().toISOString()}] [ERROR] ${message}`);
  } else if (level === 'warn') {
    console.warn(`[${new Date().toISOString()}] [WARN] ${message}`);
  } else if (LOG_LEVEL === 'debug') {
    console.log(`[${new Date().toISOString()}] [DEBUG] ${message}`);
  } else if (level === 'info') {
    console.log(`[${new Date().toISOString()}] [INFO] ${message}`);
  }
}

export interface DriftResult {
  department: string;
  date: string;
  jsDivergence: number;
  ewmaScore: number;
  alertLevel: 'INFO' | 'WARNING' | 'CRITICAL';
  driftingTerms: string[];
}

export interface FormattedReport {
  title: string;
  timestamp: string;
  summary: {
    totalDepartments: number;
    alerts: {
      critical: number;
      warning: number;
      info: number;
    };
  };
  departments: Array<{
    name: string;
    status: 'normal' | 'warning' | 'critical';
    jsDivergence: number;
    ewmaScore: number;
    driftingTerms: string[];
  }>;
}

// Color schemes for different alert levels
const alertColors = {
  'INFO': chalk.blue,
  'WARNING': chalk.yellow,
  'CRITICAL': chalk.red
};

const statusColors = {
  'normal': chalk.green,
  'warning': chalk.yellow,
  'critical': chalk.red
};

export function formatEWMATable(ewmaData: Array<{ date: string; score: number; ucl: number; lcl: number }>): string {
  const lines: string[] = [];

  lines.push(chalk.bold('\n📈 EWMA 控制图数据\n'));
  lines.push('日期'.padEnd(12) + '得分'.padEnd(10) + 'UCL'.padEnd(10) + 'LCL'.padEnd(10) + '状态');
  lines.push('─'.repeat(52));

  ewmaData.forEach(d => {
    let status = '✅ 正常';
    let statusColor = chalk.green;

    if (d.score > d.ucl || d.score < d.lcl) {
      status = '⚠️ 异常';
      statusColor = chalk.red;
    }

    lines.push(
      d.date.padEnd(12) +
      d.score.toFixed(4).padEnd(10) +
      d.ucl.toFixed(4).padEnd(10) +
      d.lcl.toFixed(4).padEnd(10) +
      statusColor(status)
    );
  });

  return lines.join('\n');
}

export function formatDepartmentDrift(departments: Array<{
  name: string;
  status: string;
  jsDivergence: number;
  driftingTerms: string[];
}>): string {
  const lines: string[] = [];

  lines.push(chalk.bold('\n🏥 科室漂移状态\n'));
  lines.push('科室'.padEnd(15) + '状态'.padEnd(10) + 'JS散度'.padEnd(12) + '漂移词汇');
  lines.push('─'.repeat(70));

  departments.forEach(dept => {
    const statusColor = statusColors[dept.status as keyof typeof statusColors] || chalk.white;
    const statusText = {
      'normal': '✅ 正常',
      'warning': '⚠️ 预警',
      'critical': '🚨 严重'
    }[dept.status] || dept.status;

    const terms = dept.driftingTerms.slice(0, 5).join(', ') || '无';

    lines.push(
      dept.name.padEnd(15) +
      statusColor(statusText.padEnd(10)) +
      dept.jsDivergence.toFixed(4).padEnd(12) +
      chalk.cyan(terms)
    );
  });

  return lines.join('\n');
}

export function formatAlertSummary(alerts: Array<{
  level: string;
  department: string;
  date: string;
  message: string;
}>): string {
  const lines: string[] = [];

  lines.push(chalk.bold('\n🚨 告警摘要\n'));

  const critical = alerts.filter(a => a.level === 'CRITICAL');
  const warning = alerts.filter(a => a.level === 'WARNING');
  const info = alerts.filter(a => a.level === 'INFO');

  lines.push(chalk.red(`  严重 (CRITICAL): ${critical.length}`));
  lines.push(chalk.yellow(`  警告 (WARNING): ${warning.length}`));
  lines.push(chalk.blue(`  提示 (INFO): ${info.length}`));

  return lines.join('\n');
}

export function formatJSON(data: object): string {
  return JSON.stringify(data, null, 2);
}

export function formatMarkdownReport(report: FormattedReport): string {
  const lines: string[] = [];

  lines.push(`# ${report.title}`);
  lines.push(`\n生成时间: ${report.timestamp}\n`);
  lines.push('## 告警摘要');
  lines.push(`- CRITICAL: ${report.summary.alerts.critical}`);
  lines.push(`- WARNING: ${report.summary.alerts.warning}`);
  lines.push(`- INFO: ${report.summary.alerts.info}`);
  lines.push('\n## 科室详情\n');
  lines.push('| 科室 | 状态 | JS散度 | 漂移词汇 |');
  lines.push('|------|------|--------|----------|');

  report.departments.forEach(dept => {
    const status = {
      'normal': '✅ 正常',
      'warning': '⚠️ 预警',
      'critical': '🚨 严重'
    }[dept.status] || dept.status;
    const terms = dept.driftingTerms.slice(0, 3).join(', ') || '-';
    lines.push(`| ${dept.name} | ${status} | ${dept.jsDivergence.toFixed(4)} | ${terms} |`);
  });

  return lines.join('\n');
}

export { chalk };