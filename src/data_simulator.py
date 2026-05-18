"""
门诊主诉数据模拟器：生成脱敏的模拟门诊主诉数据。
包含正常主诉分布和语义漂移场景（临近院感爆发时词汇变化）。
输出 CSV 格式：date, patient_id, chief_complaint, department
"""

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Tuple
import argparse


# 正常主诉词汇池（按科室分组）
DEPT_CHIEF_COMPLAINTS = {
    "呼吸科": [
        "咳嗽", "发热", "咽痛", "流涕", "鼻塞", "头痛", "全身酸痛",
        "咳痰", "胸闷", "气促", "喘息", "喷嚏", "喉咙不适", "声音嘶哑",
        "畏寒", "乏力", "食欲不振", "肌肉酸痛", "关节疼痛"
    ],
    "消化科": [
        "腹痛", "腹胀", "恶心", "呕吐", "腹泻", "便秘", "食欲不振",
        "消化不良", "胃灼热", "嗳气", "反酸", "大便异常", "腹部不适",
        "恶心呕吐", "排气增多", "肠鸣音亢进", "里急后重"
    ],
    "心血管科": [
        "胸痛", "心悸", "胸闷", "气短", "头晕", "头痛", "血压升高",
        "胸憋", "呼吸困难", "乏力", "下肢水肿", "心慌", "睡眠差",
        "夜间阵发性呼吸困难", "活动后气促"
    ],
    "神经内科": [
        "头痛", "头晕", "失眠", "记忆力减退", "四肢麻木", "肢体无力",
        "言语不清", "视物模糊", "面部麻木", "行走不稳", "抽搐",
        "意识障碍", "嗜睡", "精神异常", "睡眠障碍"
    ],
    "内分泌科": [
        "多饮多尿", "口干", "体重下降", "乏力", "视物模糊", "皮肤瘙痒",
        "手足麻木", "外阴瘙痒", "肥胖", "月经紊乱", "泌乳", "骨质疏松",
        "怕热多汗", "情绪波动"
    ],
    "感染科": [
        "发热", "头痛", "腹痛", "腹泻", "恶心", "呕吐", "黄疸",
        "皮疹", "肝区不适", "乏力", "纳差", "尿黄", "畏寒",
        "出汗", "关节痛", "肌肉酸痛"
    ],
    "儿科": [
        "发热", "咳嗽", "腹泻", "呕吐", "哭闹", "食欲不振", "皮疹",
        "鼻塞", "流涕", "咽痛", "喘息", "腹胀", "便秘", "尿布疹",
        "鼻翼扇动", "精神差"
    ],
    "急诊科": [
        "胸痛", "腹痛", "发热", "头晕", "呕吐", "外伤", "出血",
        "昏迷", "抽搐", "呼吸困难", "休克", "中毒", "心悸",
        "意识障碍", "严重创伤", "急性过敏"
    ]
}

# 漂移相关词汇（感染爆发前会出现频率变化的词汇）
INFECTION_DRIFT_WORDS = [
    "发热", "咳嗽", "乏力", "肌肉酸痛", "头痛", "畏寒", "咽痛",
    "全身酸痛", "关节疼痛", "食欲不振", "腹泻", "呕吐"
]

# 漂移科室配置（模拟某科室在院感爆发前的词汇变化）
DRIFT_CONFIG = {
    "呼吸科": {
        "drift_days": 7,  # 爆发前7天开始漂移
        "drift_intensity": 0.4  # 40%的正常词汇被替换为感染相关词汇
    },
    "儿科": {
        "drift_days": 5,
        "drift_intensity": 0.5
    },
    "急诊科": {
        "drift_days": 6,
        "drift_intensity": 0.35
    }
}


class DataSimulator:
    """门诊主诉数据模拟器"""

    def __init__(
        self,
        start_date: str = "2026-04-01",
        days: int = 37,
        base_daily_count: int = 80,
        seed: int = 42
    ):
        """
        Args:
            start_date: 开始日期 (YYYY-MM-DD)
            days: 生成天数
            base_daily_count: 基础每日门诊量
            seed: 随机种子（保证可复现）
        """
        self.start_date = datetime.strptime(start_date, "%Y-%m-%d")
        self.days = days
        self.base_daily_count = base_daily_count
        self.seed = seed
        random.seed(seed)

        self.departments = list(DEPT_CHIEF_COMPLAINTS.keys())
        # 科室权重（呼吸科、儿科、急诊科门诊量大）
        self.dept_weights = {
            "呼吸科": 0.20,
            "消化科": 0.12,
            "心血管科": 0.10,
            "神经内科": 0.08,
            "内分泌科": 0.10,
            "感染科": 0.08,
            "儿科": 0.15,
            "急诊科": 0.17
        }

    def _get_daily_count(self, date: datetime, is_drift_period: bool = False) -> int:
        """生成某日的门诊量（有波动）"""
        # 周末门诊量减少
        weekday = date.weekday()
        if weekday >= 5:  # 周末
            base = int(self.base_daily_count * 0.6)
        else:
            base = self.base_daily_count

        # 添加随机波动 ±15%
        noise = random.uniform(0.85, 1.15)
        count = int(base * noise)

        # 漂移期间门诊量可能增加
        if is_drift_period:
            count = int(count * 1.1)

        return max(20, count)

    def _select_department(self) -> str:
        """根据权重选择科室"""
        r = random.random()
        cumulative = 0.0
        for dept, weight in self.dept_weights.items():
            cumulative += weight
            if r < cumulative:
                return dept
        return self.departments[-1]

    def _generate_normal_complaint(self, department: str) -> str:
        """生成正常主诉"""
        words = DEPT_CHIEF_COMPLAINTS[department]
        # 随机选择1-3个主诉词组合
        count = random.choices([1, 2, 3], weights=[0.5, 0.35, 0.15])[0]
        selected = random.sample(words, min(count, len(words)))
        return "、".join(selected)

    def _generate_drift_complaint(self, department: str) -> str:
        """生成漂移主诉（感染爆发前期的高频词汇组合）"""
        # 从感染相关词汇中随机选择
        count = random.choices([1, 2, 3], weights=[0.3, 0.5, 0.2])[0]
        selected = random.sample(INFECTION_DRIFT_WORDS, min(count, len(INFECTION_DRIFT_WORDS)))

        # 偶尔混入一些科室特色词
        if random.random() < 0.3:
            dept_words = DEPT_CHIEF_COMPLAINTS[department]
            extra = random.choice(dept_words)
            if extra not in selected:
                selected.append(extra)

        return "、".join(selected)

    def _is_drift_period(self, date: datetime) -> bool:
        """判断是否处于漂移期（院感爆发前）"""
        # 漂移期：最后7天
        drift_start = self.start_date + timedelta(days=self.days - 7)
        return date >= drift_start

    def _get_drift_department(self, date: datetime) -> Tuple[str, float]:
        """获取当日漂移科室及其强度

        drift_day: 从漂移期开始计算的天数 (0 = 漂移期第一天)
        intensity: 漂移强度，随时间逐渐增强
        """
        # 计算距离漂移期开始的天数
        drift_start = self.start_date + timedelta(days=self.days - 7)  # 漂移期开始
        drift_day = (date - drift_start).days  # 0到6

        if drift_day < 0:
            return None, 0.0

        for dept, config in DRIFT_CONFIG.items():
            if drift_day < config["drift_days"]:
                # 漂移强度逐渐增强：从0到config["drift_intensity"]
                progress = drift_day / config["drift_days"]
                intensity = config["drift_intensity"] * min(1.0, progress * 1.5)
                return dept, intensity

        return None, 0.0

    def generate(self, output_path: str) -> Dict:
        """
        生成模拟数据并写入CSV。

        Returns:
            生成统计信息
        """
        records = []
        patient_id = 1

        stats = {
            "total_records": 0,
            "drift_records": 0,
            "departments": {},
            "date_range": {
                "start": None,
                "end": None
            }
        }

        for day_offset in range(self.days):
            date = self.start_date + timedelta(days=day_offset)
            date_str = date.strftime("%Y-%m-%d")

            is_drift_period = self._is_drift_period(date)
            drift_dept, drift_intensity = self._get_drift_department(date)

            daily_count = self._get_daily_count(date, is_drift_period)

            for _ in range(daily_count):
                dept = self._select_department()

                # 根据漂移配置决定是否使用漂移主诉
                use_drift = (dept == drift_dept and random.random() < drift_intensity)

                if use_drift:
                    complaint = self._generate_drift_complaint(dept)
                    stats["drift_records"] += 1
                else:
                    complaint = self._generate_normal_complaint(dept)

                records.append({
                    "date": date_str,
                    "patient_id": f"P{patient_id:06d}",
                    "chief_complaint": complaint,
                    "department": dept
                })

                patient_id += 1

            # 统计
            if date_str not in stats["departments"]:
                stats["departments"][date_str] = {}
            stats["departments"][date_str][dept] = stats["departments"][date_str].get(dept, 0) + 1

        stats["total_records"] = len(records)
        stats["date_range"]["start"] = self.start_date.strftime("%Y-%m-%d")
        stats["date_range"]["end"] = (self.start_date + timedelta(days=self.days - 1)).strftime("%Y-%m-%d")

        # 写入CSV
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["date", "patient_id", "chief_complaint", "department"])
            writer.writeheader()
            writer.writerows(records)

        return stats

    def generate_infection_labels(self, output_path: str):
        """
        生成院感爆发标签文件（用于验证漂移检测效果）。
        标签：date, outbreak_start, outbreak_end, affected_departments
        """
        labels = []

        # 最后7天为院感爆发期
        outbreak_start = self.start_date + timedelta(days=self.days - 7)
        outbreak_end = self.start_date + timedelta(days=self.days - 1)

        # 受影响科室
        affected_depts = list(DRIFT_CONFIG.keys())

        labels.append({
            "date": outbreak_start.strftime("%Y-%m-%d"),
            "outbreak_start": outbreak_start.strftime("%Y-%m-%d"),
            "outbreak_end": outbreak_end.strftime("%Y-%m-%d"),
            "affected_departments": ",".join(affected_depts)
        })

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w", newline="", encoding="utf-8") as f:
            fieldnames = [
                "date", "outbreak_start", "outbreak_end", "affected_departments"
            ]
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(labels)


def main():
    parser = argparse.ArgumentParser(description="生成模拟门诊主诉数据")
    parser.add_argument("--output", "-o", default="data/outpatient_chief_complaints.csv",
                        help="输出CSV路径")
    parser.add_argument("--labels", "-l", default="data/infection_labels.csv",
                        help="院感标签CSV路径")
    parser.add_argument("--start-date", "-s", default="2026-04-01",
                        help="开始日期 (YYYY-MM-DD)")
    parser.add_argument("--days", "-d", type=int, default=37,
                        help="生成天数")
    parser.add_argument("--daily-count", "-c", type=int, default=80,
                        help="基础每日门诊量")

    args = parser.parse_args()

    print("生成模拟门诊主诉数据...")
    print(f"日期范围: {args.start_date} ~ (共{args.days}天)")

    simulator = DataSimulator(
        start_date=args.start_date,
        days=args.days,
        base_daily_count=args.daily_count
    )

    stats = simulator.generate(args.output)
    print("\n数据生成完成!")
    print(f"总记录数: {stats['total_records']}")
    print(f"漂移记录数: {stats['drift_records']}")
    print(f"日期范围: {stats['date_range']['start']} ~ {stats['date_range']['end']}")

    # 生成院感标签
    simulator.generate_infection_labels(args.labels)
    end_date = stats['date_range']['end']
    print(f"院感标签已生成: {args.labels}")
    print(f"爆发期: {end_date[:-1]}0 ~ {end_date} (最后7天)")


if __name__ == "__main__":
    main()