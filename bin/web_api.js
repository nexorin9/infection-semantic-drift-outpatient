"use strict";
var __createBinding = (this && this.__createBinding) || (Object.create ? (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    var desc = Object.getOwnPropertyDescriptor(m, k);
    if (!desc || ("get" in desc ? !m.__esModule : desc.writable || desc.configurable)) {
      desc = { enumerable: true, get: function() { return m[k]; } };
    }
    Object.defineProperty(o, k2, desc);
}) : (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    o[k2] = m[k];
}));
var __setModuleDefault = (this && this.__setModuleDefault) || (Object.create ? (function(o, v) {
    Object.defineProperty(o, "default", { enumerable: true, value: v });
}) : function(o, v) {
    o["default"] = v;
});
var __importStar = (this && this.__importStar) || (function () {
    var ownKeys = function(o) {
        ownKeys = Object.getOwnPropertyNames || function (o) {
            var ar = [];
            for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) ar[ar.length] = k;
            return ar;
        };
        return ownKeys(o);
    };
    return function (mod) {
        if (mod && mod.__esModule) return mod;
        var result = {};
        if (mod != null) for (var k = ownKeys(mod), i = 0; i < k.length; i++) if (k[i] !== "default") __createBinding(result, mod, k[i]);
        __setModuleDefault(result, mod);
        return result;
    };
})();
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.app = void 0;
exports.startServer = startServer;
const express_1 = __importDefault(require("express"));
const fs = __importStar(require("fs-extra"));
const path = __importStar(require("path"));
const LOG_LEVEL = process.env.LOG_LEVEL || 'info';
const LOG_FILE = process.env.LOG_FILE || 'logs/web_api.log';
function log(level, message) {
    const timestamp = new Date().toISOString();
    const formatted = `[${timestamp}] [${level.toUpperCase()}] ${message}`;
    if (level === 'error') {
        console.error(`[${timestamp}] [ERROR] ${message}`);
    }
    else if (level === 'warn') {
        console.warn(`[${timestamp}] [WARN] ${message}`);
    }
    else if (LOG_LEVEL === 'debug') {
        console.log(`[${timestamp}] [DEBUG] ${message}`);
    }
    else if (level === 'info') {
        console.log(`[${timestamp}] [INFO] ${message}`);
    }
    // Write to log file
    try {
        fs.appendFileSync(LOG_FILE, formatted + '\n');
    }
    catch {
        // Ignore file write errors
    }
}
const app = (0, express_1.default)();
exports.app = app;
const PORT = process.env.PORT || 3000;
// Middleware
app.use(express_1.default.json());
app.use(express_1.default.static('public'));
// API Endpoints
app.get('/api/drift_status', async (req, res) => {
    try {
        log('info', 'GET /api/drift_status');
        const dataPath = 'results.json';
        if (await fs.pathExists(dataPath)) {
            const data = await fs.readJson(dataPath);
            res.json({
                success: true,
                date: data.date,
                status: data.departments || {}
            });
        }
        else {
            res.status(404).json({ success: false, message: 'No data available' });
        }
    }
    catch (error) {
        log('error', `Server error: ${error}`);
        res.status(500).json({ success: false, message: 'Server error' });
    }
});
app.get('/api/alerts', async (req, res) => {
    try {
        const dataPath = 'results.json';
        if (await fs.pathExists(dataPath)) {
            const data = await fs.readJson(dataPath);
            const level = req.query.level;
            let alerts = data.alerts || [];
            if (level) {
                alerts = alerts.filter(a => a.level === level);
            }
            res.json({ success: true, alerts });
        }
        else {
            res.status(404).json({ success: false, message: 'No data available' });
        }
    }
    catch (error) {
        log('error', `Server error: ${error}`);
        res.status(500).json({ success: false, message: 'Server error' });
    }
});
app.get('/api/departments', async (req, res) => {
    try {
        const dataPath = 'results.json';
        if (await fs.pathExists(dataPath)) {
            const data = await fs.readJson(dataPath);
            const departments = Object.keys(data.departments || {});
            res.json({ success: true, departments });
        }
        else {
            res.status(404).json({ success: false, message: 'No data available' });
        }
    }
    catch (error) {
        log('error', `Server error: ${error}`);
        res.status(500).json({ success: false, message: 'Server error' });
    }
});
app.get('/api/history', async (req, res) => {
    try {
        const historyPath = 'output/history.json';
        if (await fs.pathExists(historyPath)) {
            const data = await fs.readJson(historyPath);
            res.json({ success: true, history: data });
        }
        else {
            res.json({ success: true, history: [] });
        }
    }
    catch (error) {
        log('error', `Server error: ${error}`);
        res.status(500).json({ success: false, message: 'Server error' });
    }
});
// Dashboard route
app.get('/', (req, res) => {
    res.sendFile(path.join(__dirname, '../templates/dashboard.ejs'));
});
app.get('/dashboard', (req, res) => {
    res.sendFile(path.join(__dirname, '../templates/dashboard.ejs'));
});
// Start server
function startServer(port) {
    const serverPort = port || PORT;
    app.listen(serverPort, () => {
        console.log(`🌐 Server running at http://localhost:${serverPort}`);
        console.log(`📊 Dashboard: http://localhost:${serverPort}/dashboard`);
    });
}
// Start if run directly
if (require.main === module) {
    startServer();
}
//# sourceMappingURL=web_api.js.map