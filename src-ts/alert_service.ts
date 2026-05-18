import chalk from 'chalk';

const LOG_LEVEL = process.env.LOG_LEVEL || 'info';
const LOG_FILE = process.env.LOG_FILE || 'logs/alert_service.log';

function log(level: 'info' | 'warn' | 'error' | 'debug', message: string): void {
  const timestamp = new Date().toISOString();
  const formatted = `[${timestamp}] [${level.toUpperCase()}] ${message}`;

  if (level === 'error') {
    console.error(chalk.red(formatted));
  } else if (level === 'warn') {
    console.warn(chalk.yellow(formatted));
  } else if (LOG_LEVEL === 'debug') {
    console.log(chalk.dim(formatted));
  } else if (level === 'info') {
    console.log(chalk.blue('[INFO]'), message);
  }

  // Write to log file if directory exists
  try {
    const fs = require('fs-extra');
    fs.appendFileSync(LOG_FILE, formatted + '\n');
  } catch {
    // Ignore file write errors
  }
}

export function setLogLevel(level: string): void {
  (global as any).__LOG_LEVEL__ = level;
}

export type AlertLevel = 'INFO' | 'WARNING' | 'CRITICAL';

export interface Alert {
  level: AlertLevel;
  department: string;
  date: string;
  message: string;
  terms: string[];
  timestamp: number;
}

class AlertService {
  private alerts: Alert[] = [];
  private deduplicationCache: Map<string, number> = new Map();
  private readonly DEDUP_WINDOW_MS = 5 * 60 * 1000; // 5 minutes

  addAlert(alert: Omit<Alert, 'timestamp'>): void {
    const alertKey = `${alert.level}-${alert.department}-${alert.date}`;

    // Deduplication check
    const lastTime = this.deduplicationCache.get(alertKey);
    if (lastTime && Date.now() - lastTime < this.DEDUP_WINDOW_MS) {
      log('info', `[去重] 跳过重复告警: ${alertKey}`);
      return;
    }

    this.deduplicationCache.set(alertKey, Date.now());

    const fullAlert: Alert = {
      ...alert,
      timestamp: Date.now()
    };

    this.alerts.push(fullAlert);
    log('info', `新增告警: ${alertKey}`);
    this.notify(fullAlert);
  }

  private notify(alert: Alert): void {
    const levelConfig = {
      'INFO': { color: chalk.blue, sound: false },
      'WARNING': { color: chalk.yellow, sound: false },
      'CRITICAL': { color: chalk.red, sound: true }
    };

    const config = levelConfig[alert.level];
    const colorFn = config.color;

    console.log('\n' + colorFn('┌─────────────────────────────────────────┐'));
    console.log(colorFn(`│ [${alert.level}] ${alert.department} - ${alert.date}`));
    console.log(colorFn('├─────────────────────────────────────────┤'));
    console.log(chalk.white(`│ ${alert.message}`));
    if (alert.terms && alert.terms.length > 0) {
      console.log(chalk.cyan(`│ 漂移词汇: ${alert.terms.join(', ')}`));
    }
    console.log(colorFn('└─────────────────────────────────────────┘\n'));

    // Sound alert for CRITICAL
    if (config.sound) {
      console.log('\x07'); // Console beep
      console.log(chalk.bgRed.bold('🔔 CRITICAL 告警 - 请立即处理!'));
    }
  }

  getAlerts(level?: AlertLevel): Alert[] {
    if (!level) return this.alerts;
    return this.alerts.filter(a => a.level === level);
  }

  clear(): void {
    this.alerts = [];
    this.deduplicationCache.clear();
  }

  // Aggregation: merge similar alerts
  aggregateAlerts(alerts: Alert[]): Alert[] {
    const grouped = new Map<string, Alert[]>();

    alerts.forEach(alert => {
      const key = `${alert.level}-${alert.department}`;
      if (!grouped.has(key)) {
        grouped.set(key, []);
      }
      grouped.get(key)!.push(alert);
    });

    const aggregated: Alert[] = [];
    grouped.forEach((group, key) => {
      if (group.length > 1) {
        // Merge into one alert
        const first = group[0];
        aggregated.push({
          ...first,
          message: `${first.department} 累计 ${group.length} 条${first.level}告警`,
          terms: [...new Set(group.flatMap(a => a.terms || []))].slice(0, 10)
        });
      } else {
        aggregated.push(group[0]);
      }
    });

    return aggregated;
  }
}

export const alertService = new AlertService();
export { AlertService };