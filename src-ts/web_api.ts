import express, { Request, Response } from 'express';
import * as fs from 'fs-extra';
import * as path from 'path';

const LOG_LEVEL = process.env.LOG_LEVEL || 'info';
const LOG_FILE = process.env.LOG_FILE || 'logs/web_api.log';

function log(level: 'info' | 'warn' | 'error' | 'debug', message: string): void {
  const timestamp = new Date().toISOString();
  const formatted = `[${timestamp}] [${level.toUpperCase()}] ${message}`;

  if (level === 'error') {
    console.error(`[${timestamp}] [ERROR] ${message}`);
  } else if (level === 'warn') {
    console.warn(`[${timestamp}] [WARN] ${message}`);
  } else if (LOG_LEVEL === 'debug') {
    console.log(`[${timestamp}] [DEBUG] ${message}`);
  } else if (level === 'info') {
    console.log(`[${timestamp}] [INFO] ${message}`);
  }

  // Write to log file
  try {
    fs.appendFileSync(LOG_FILE, formatted + '\n');
  } catch {
    // Ignore file write errors
  }
}

const app = express();
const PORT = process.env.PORT || 3000;

interface DriftData {
  date: string;
  departments: Record<string, {
    jsDivergence: number;
    ewmaScore: number;
    alertLevel: string;
    driftingTerms: string[];
  }>;
  alerts: Array<{
    level: string;
    department: string;
    date: string;
    message: string;
    terms: string[];
  }>;
}

// Middleware
app.use(express.json());
app.use(express.static('public'));

// API Endpoints
app.get('/api/drift_status', async (req: Request, res: Response) => {
  try {
    log('info', 'GET /api/drift_status');
    const dataPath = 'results.json';
    if (await fs.pathExists(dataPath)) {
      const data = await fs.readJson(dataPath) as DriftData;
      res.json({
        success: true,
        date: data.date,
        status: data.departments || {}
      });
    } else {
      res.status(404).json({ success: false, message: 'No data available' });
    }
  } catch (error) {
    log('error', `Server error: ${error}`);
    res.status(500).json({ success: false, message: 'Server error' });
  }
});

app.get('/api/alerts', async (req: Request, res: Response) => {
  try {
    const dataPath = 'results.json';
    if (await fs.pathExists(dataPath)) {
      const data = await fs.readJson(dataPath) as DriftData;
      const level = req.query.level as string | undefined;
      let alerts = data.alerts || [];
      if (level) {
        alerts = alerts.filter(a => a.level === level);
      }
      res.json({ success: true, alerts });
    } else {
      res.status(404).json({ success: false, message: 'No data available' });
    }
  } catch (error) {
    log('error', `Server error: ${error}`);
    res.status(500).json({ success: false, message: 'Server error' });
  }
});

app.get('/api/departments', async (req: Request, res: Response) => {
  try {
    const dataPath = 'results.json';
    if (await fs.pathExists(dataPath)) {
      const data = await fs.readJson(dataPath) as DriftData;
      const departments = Object.keys(data.departments || {});
      res.json({ success: true, departments });
    } else {
      res.status(404).json({ success: false, message: 'No data available' });
    }
  } catch (error) {
    log('error', `Server error: ${error}`);
    res.status(500).json({ success: false, message: 'Server error' });
  }
});

app.get('/api/history', async (req: Request, res: Response) => {
  try {
    const historyPath = 'output/history.json';
    if (await fs.pathExists(historyPath)) {
      const data = await fs.readJson(historyPath);
      res.json({ success: true, history: data });
    } else {
      res.json({ success: true, history: [] });
    }
  } catch (error) {
    log('error', `Server error: ${error}`);
    res.status(500).json({ success: false, message: 'Server error' });
  }
});

// Dashboard route
app.get('/', (req: Request, res: Response) => {
  res.sendFile(path.join(__dirname, '../templates/dashboard.ejs'));
});

app.get('/dashboard', (req: Request, res: Response) => {
  res.sendFile(path.join(__dirname, '../templates/dashboard.ejs'));
});

// Start server
export function startServer(port?: number): void {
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

export { app };