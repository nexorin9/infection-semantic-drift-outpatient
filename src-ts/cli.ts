#!/usr/bin/env node

import { program } from 'commander';
import chalk from 'chalk';
import * as fs from 'fs-extra';
import * as path from 'path';

interface DriftAnalysis {
  date: string;
  department: string;
  jsDivergence: number;
  ewmaScore: number;
  alertLevel: 'INFO' | 'WARNING' | 'CRITICAL';
  topDriftingTerms: string[];
}

interface Alert {
  level: 'INFO' | 'WARNING' | 'CRITICAL';
  department: string;
  date: string;
  message: string;
  terms: string[];
}

program
  .name('infection-semantic-drift')
  .description('门诊主诉语义漂移院感先行预警系统 CLI\n\n用法示例:\n  # 分析今日漂移\n  infection-semantic-drift analyze\n\n  # 指定日期分析\n  infection-semantic-drift analyze --date 2024-01-15\n\n  # 生成告警报告\n  infection-semantic-drift report\n\n  # 查看特定科室告警\n  infection-semantic-drift report --department 内科 --level WARNING\n\n  # 显示当前配置\n  infection-semantic-drift config --show')
  .version('1.0.0')
  .usage('<command> [options]');

program
  .command('analyze')
  .description('运行门诊主诉语义漂移分析')
  .helpOption('-h, --help', '显示 analyze 命令帮助')
  .option('-d, --date <date>', '分析日期，格式: YYYY-MM-DD (默认: 今日)')
  .option('-o, --output <path>', '输出文件路径 (默认: output/drift_result.json)')
  .option('-s, --sample', '使用示例数据 data/sample_data.csv 运行分析')
  .action(async (options) => {
    console.log(chalk.blue('🔍 开始门诊主诉语义漂移分析...'));

    const outputPath = options.output || 'output/drift_result.json';

    // If --sample flag is set, generate sample data first
    if (options.sample) {
      console.log(chalk.cyan('📦 使用示例数据模式...'));
      const sampleDataPath = 'data/sample_data.csv';

      // Check if sample data exists, if not generate it
      if (!(await fs.pathExists(sampleDataPath))) {
        console.log(chalk.yellow('⚠️ 示例数据不存在，正在生成...'));
        const { spawn } = require('child_process');
        await new Promise((resolve, reject) => {
          const proc = spawn('python', ['-c', `
import sys
sys.path.insert(0, 'src')
from data_simulator import DataSimulator
simulator = DataSimulator(start_date='2026-04-01', days=37, base_daily_count=80, seed=42)
simulator.generate('data/sample_data.csv')
print('Sample data generated successfully')
`], { cwd: '.', stdio: 'inherit', shell: true });
          proc.on('close', (code: number) => code === 0 ? resolve(void 0) : reject(new Error(`Process exited with code ${code}`)));
        });
      }

      console.log(chalk.green('✅ 示例数据已就绪'));
    }

    // Check if Python engine output exists
    const engineOutputPath = 'output/drift_result.json';
    if (await fs.pathExists(engineOutputPath)) {
      const data = await fs.readJson(engineOutputPath);
      console.log(chalk.green('✅ 分析完成'));
      console.log(chalk.cyan('📊 漂移状态:'), data.driftStatus);
      console.log(chalk.cyan('📅 分析日期:'), data.date);
    } else {
      console.log(chalk.yellow('⚠️ 请先运行 Python 分析引擎生成结果'));
      console.log(chalk.dim('提示: python python/main.py --config config.yaml'));
      if (options.sample) {
        console.log(chalk.dim('提示: 使用 --sample 时请运行: python python/main.py --data data/sample_data.csv --config config.yaml'));
      }
    }
  });

program
  .command('report')
  .description('从已有分析结果生成彩色告警报告')
  .helpOption('-h, --help', '显示 report 命令帮助')
  .option('-d, --department <name>', '筛选指定科室的告警')
  .option('-l, --level <level>', '筛选告警级别: INFO, WARNING 或 CRITICAL')
  .action(async (options) => {
    console.log(chalk.blue('📋 生成告警报告...'));

    const engineOutputPath = 'output/drift_result.json';
    if (await fs.pathExists(engineOutputPath)) {
      const data = await fs.readJson(engineOutputPath);

      console.log('\n' + chalk.bold('═══════════════════════════════════════'));
      console.log(chalk.bold('     门诊主诉语义漂移告警报告'));
      console.log(chalk.bold('═══════════════════════════════════════\n'));

      if (data.alerts && data.alerts.length > 0) {
        data.alerts.forEach((alert: Alert) => {
          const levelColor = {
            'INFO': chalk.blue,
            'WARNING': chalk.yellow,
            'CRITICAL': chalk.red
          }[alert.level] || chalk.white;

          console.log(levelColor(`[${alert.level}] ${alert.department} - ${alert.date}`));
          console.log(chalk.white(`  告警信息: ${alert.message}`));
          if (alert.terms && alert.terms.length > 0) {
            console.log(chalk.cyan(`  漂移词汇: ${alert.terms.join(', ')}`));
          }
          console.log();
        });
      } else {
        console.log(chalk.green('✅ 当前无告警'));
      }

      console.log(chalk.dim('═══════════════════════════════════════'));
    } else {
      console.log(chalk.yellow('⚠️ 未找到分析结果，请先运行 analyze 命令'));
    }
  });

program
  .command('config')
  .description('查看当前配置文件内容')
  .helpOption('-h, --help', '显示 config 命令帮助')
  .option('-s, --show', '显示当前配置 (默认: true)')
  .action(async (options) => {
    const configPath = 'config.yaml';
    if (await fs.pathExists(configPath)) {
      const config = await fs.readFile(configPath, 'utf-8');
      console.log(chalk.blue('📄 当前配置:'));
      console.log(config);
    } else {
      console.log(chalk.yellow('⚠️ 未找到配置文件'));
      console.log(chalk.dim('提示: 参考 config.yaml.sample 创建配置文件'));
    }
  });

program.parse(process.argv);