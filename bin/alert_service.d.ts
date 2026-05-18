export declare function setLogLevel(level: string): void;
export type AlertLevel = 'INFO' | 'WARNING' | 'CRITICAL';
export interface Alert {
    level: AlertLevel;
    department: string;
    date: string;
    message: string;
    terms: string[];
    timestamp: number;
}
declare class AlertService {
    private alerts;
    private deduplicationCache;
    private readonly DEDUP_WINDOW_MS;
    addAlert(alert: Omit<Alert, 'timestamp'>): void;
    private notify;
    getAlerts(level?: AlertLevel): Alert[];
    clear(): void;
    aggregateAlerts(alerts: Alert[]): Alert[];
}
export declare const alertService: AlertService;
export { AlertService };
//# sourceMappingURL=alert_service.d.ts.map