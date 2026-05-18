"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.AlertService = exports.alertService = void 0;
exports.setLogLevel = setLogLevel;
const chalk_1 = __importDefault(require("chalk"));
const LOG_LEVEL = process.env.LOG_LEVEL || 'info';
const LOG_FILE = process.env.LOG_FILE || 'logs/alert_service.log';
function log(level, message) {
    const timestamp = new Date().toISOString();
    const formatted = `[${timestamp}] [${level.toUpperCase()}] ${message}`;
    if (level === 'error') {
        console.error(chalk_1.default.red(formatted));
    }
    else if (level === 'warn') {
        console.warn(chalk_1.default.yellow(formatted));
    }
    else if (LOG_LEVEL === 'debug') {
        console.log(chalk_1.default.dim(formatted));
    }
    else if (level === 'info') {
        console.log(chalk_1.default.blue('[INFO]'), message);
    }
    // Write to log file if directory exists
    try {
        const fs = require('fs-extra');
        fs.appendFileSync(LOG_FILE, formatted + '\n');
    }
    catch {
        // Ignore file write errors
    }
}
function setLogLevel(level) {
    global.__LOG_LEVEL__ = level;
}
class AlertService {
    constructor() {
        this.alerts = [];
        this.deduplicationCache = new Map();
        this.DEDUP_WINDOW_MS = 5 * 60 * 1000; // 5 minutes
    }
    addAlert(alert) {
        const alertKey = `${alert.level}-${alert.department}-${alert.date}`;
        // Deduplication check
        const lastTime = this.deduplicationCache.get(alertKey);
        if (lastTime && Date.now() - lastTime < this.DEDUP_WINDOW_MS) {
            log('info', `[去重] 跳过重复告警: ${alertKey}`);
            return;
        }
        this.deduplicationCache.set(alertKey, Date.now());
        const fullAlert = {
            ...alert,
            timestamp: Date.now()
        };
        this.alerts.push(fullAlert);
        log('info', `新增告警: ${alertKey}`);
        this.notify(fullAlert);
    }
    notify(alert) {
        const levelConfig = {
            'INFO': { color: chalk_1.default.blue, sound: false },
            'WARNING': { color: chalk_1.default.yellow, sound: false },
            'CRITICAL': { color: chalk_1.default.red, sound: true }
        };
        const config = levelConfig[alert.level];
        const colorFn = config.color;
        console.log('\n' + colorFn('┌─────────────────────────────────────────┐'));
        console.log(colorFn(`│ [${alert.level}] ${alert.department} - ${alert.date}`));
        console.log(colorFn('├─────────────────────────────────────────┤'));
        console.log(chalk_1.default.white(`│ ${alert.message}`));
        if (alert.terms && alert.terms.length > 0) {
            console.log(chalk_1.default.cyan(`│ 漂移词汇: ${alert.terms.join(', ')}`));
        }
        console.log(colorFn('└─────────────────────────────────────────┘\n'));
        // Sound alert for CRITICAL
        if (config.sound) {
            console.log('\x07'); // Console beep
            console.log(chalk_1.default.bgRed.bold('🔔 CRITICAL 告警 - 请立即处理!'));
        }
    }
    getAlerts(level) {
        if (!level)
            return this.alerts;
        return this.alerts.filter(a => a.level === level);
    }
    clear() {
        this.alerts = [];
        this.deduplicationCache.clear();
    }
    // Aggregation: merge similar alerts
    aggregateAlerts(alerts) {
        const grouped = new Map();
        alerts.forEach(alert => {
            const key = `${alert.level}-${alert.department}`;
            if (!grouped.has(key)) {
                grouped.set(key, []);
            }
            grouped.get(key).push(alert);
        });
        const aggregated = [];
        grouped.forEach((group, key) => {
            if (group.length > 1) {
                // Merge into one alert
                const first = group[0];
                aggregated.push({
                    ...first,
                    message: `${first.department} 累计 ${group.length} 条${first.level}告警`,
                    terms: [...new Set(group.flatMap(a => a.terms || []))].slice(0, 10)
                });
            }
            else {
                aggregated.push(group[0]);
            }
        });
        return aggregated;
    }
}
exports.AlertService = AlertService;
exports.alertService = new AlertService();
//# sourceMappingURL=alert_service.js.map