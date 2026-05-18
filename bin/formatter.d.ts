import chalk from 'chalk';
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
export declare function formatEWMATable(ewmaData: Array<{
    date: string;
    score: number;
    ucl: number;
    lcl: number;
}>): string;
export declare function formatDepartmentDrift(departments: Array<{
    name: string;
    status: string;
    jsDivergence: number;
    driftingTerms: string[];
}>): string;
export declare function formatAlertSummary(alerts: Array<{
    level: string;
    department: string;
    date: string;
    message: string;
}>): string;
export declare function formatJSON(data: object): string;
export declare function formatMarkdownReport(report: FormattedReport): string;
export { chalk };
//# sourceMappingURL=formatter.d.ts.map