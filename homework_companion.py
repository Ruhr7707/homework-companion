#!/usr/bin/env python3
"""Homework Companion: plan homework, record mistakes, and ask for hints.

This is a study aid. It does not log in to school platforms, answer graded
work for you, or submit anything. It helps you organise tasks, review what
you got wrong, and turn a stuck question into a good tutoring prompt.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

DEFAULT_DATA = Path("homework-companion.json")
REVIEW_INTERVALS = [1, 3, 7, 14, 30]


def parse_day(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            f"日期要用 YYYY-MM-DD，例如 2026-12-31，收到的是：{value}"
        ) from exc


def load_data(path: Path) -> dict:
    if not path.exists():
        return {"tasks": [], "mistakes": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    data.setdefault("tasks", [])
    data.setdefault("mistakes", [])
    return data


def save_data(path: Path, data: dict) -> None:
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def next_id(items: list[dict]) -> int:
    return max((int(item.get("id", 0)) for item in items), default=0) + 1


def add_task(data: dict, title: str, subject: str, due: date, minutes: int) -> dict:
    if minutes <= 0:
        raise ValueError("预计分钟数要大于 0")
    task = {
        "id": next_id(data["tasks"]),
        "title": title,
        "subject": subject,
        "due": due.isoformat(),
        "minutes": minutes,
        "done": False,
    }
    data["tasks"].append(task)
    return task


def sorted_tasks(data: dict) -> list[dict]:
    return sorted(
        data["tasks"],
        key=lambda t: (bool(t.get("done")), t["due"], int(t["id"])),
    )


def add_mistake(
    data: dict,
    question: str,
    my_answer: str,
    correct_idea: str,
    reason: str,
    tag: str,
    today: date,
) -> dict:
    mistake = {
        "id": next_id(data["mistakes"]),
        "question": question,
        "my_answer": my_answer,
        "correct_idea": correct_idea,
        "reason": reason,
        "tag": tag,
        "stage": 0,
        "next_review": (today + timedelta(days=REVIEW_INTERVALS[0])).isoformat(),
    }
    data["mistakes"].append(mistake)
    return mistake


def review_mistake(data: dict, mistake_id: int, correct: bool, today: date) -> dict:
    for mistake in data["mistakes"]:
        if int(mistake["id"]) == mistake_id:
            if correct:
                mistake["stage"] = min(
                    int(mistake.get("stage", 0)) + 1, len(REVIEW_INTERVALS) - 1
                )
            else:
                mistake["stage"] = 0
            days = REVIEW_INTERVALS[int(mistake["stage"])]
            mistake["next_review"] = (today + timedelta(days=days)).isoformat()
            return mistake
    raise ValueError(f"没找到编号为 {mistake_id} 的错题")


def make_tutor_prompt(question: str, attempt: str, stuck: str, level: int) -> str:
    if level not in (1, 2, 3):
        raise ValueError("提示等级只能是 1、2 或 3")
    level_text = {
        1: "只给一个小提示，指出该看题目里的哪个条件，不要直接给答案。",
        2: "讲清解题思路的第一步，并让我自己接着做，不要一次做完。",
        3: "完整讲解这道题为什么这样做，讲完再出一道同类小题让我练。",
    }[level]
    return "\n".join(
        [
            "你来当我的辅导老师，陪我把这道题弄懂。",
            f"题目：{question}",
            f"我已经试过：{attempt or '还没思路'}",
            f"我卡住的地方：{stuck or '不知道从哪一步开始'}",
            f"这次请这样帮我：{level_text}",
            "请用中文，讲得具体一点；不要替我登录任何学习平台，也不要替我提交作业。",
        ]
    )


def make_plan(data: dict, today: date) -> list[dict]:
    plan = []
    for task in sorted_tasks(data):
        if task.get("done"):
            continue
        due = date.fromisoformat(task["due"])
        days_left = (due - today).days
        sessions = max(1, (int(task["minutes"]) + 24) // 25)
        if days_left < 0:
            urgency = "已逾期"
        elif days_left == 0:
            urgency = "今天截止"
        elif days_left <= 2:
            urgency = "抓紧"
        else:
            urgency = "正常排"
        plan.append(
            {
                **task,
                "days_left": days_left,
                "sessions_25min": sessions,
                "urgency": urgency,
            }
        )
    return plan


def cmd_add_task(args: argparse.Namespace) -> int:
    data = load_data(args.data)
    task = add_task(data, args.title, args.subject, args.due, args.minutes)
    save_data(args.data, data)
    print(f"已记下 #{task['id']} {task['subject']}《{task['title']}》，{task['due']} 截止。")
    return 0


def cmd_list_tasks(args: argparse.Namespace) -> int:
    data = load_data(args.data)
    tasks = sorted_tasks(data)
    if not tasks:
        print("还没有作业。用 add-task 先记一份。")
        return 0
    for task in tasks:
        mark = "✓" if task.get("done") else "○"
        print(
            f"{mark} #{task['id']} [{task['subject']}] {task['title']} "
            f"截止 {task['due']}，预计 {task['minutes']} 分钟"
        )
    return 0


def cmd_done(args: argparse.Namespace) -> int:
    data = load_data(args.data)
    for task in data["tasks"]:
        if int(task["id"]) == args.id:
            task["done"] = True
            save_data(args.data, data)
            print(f"#{args.id} 已标记完成。")
            return 0
    print(f"没找到编号为 {args.id} 的作业。", file=sys.stderr)
    return 1


def cmd_plan(args: argparse.Namespace) -> int:
    data = load_data(args.data)
    plan = make_plan(data, args.today)
    if not plan:
        print("没有未完成的作业。")
        return 0
    for item in plan:
        print(
            f"[{item['urgency']}] #{item['id']} {item['subject']}《{item['title']}》"
            f"还剩 {item['days_left']} 天，建议拆成 {item['sessions_25min']} 个 25 分钟小段。"
        )
    return 0


def cmd_add_mistake(args: argparse.Namespace) -> int:
    data = load_data(args.data)
    mistake = add_mistake(
        data,
        args.question,
        args.my_answer,
        args.correct_idea,
        args.reason,
        args.tag,
        args.today,
    )
    save_data(args.data, data)
    print(f"错题 #{mistake['id']} 已记下，{mistake['next_review']} 再复习。")
    return 0


def cmd_list_mistakes(args: argparse.Namespace) -> int:
    data = load_data(args.data)
    mistakes = sorted(data["mistakes"], key=lambda m: (m["next_review"], int(m["id"])))
    if not mistakes:
        print("错题本还是空的。")
        return 0
    for mistake in mistakes:
        print(
            f"#{mistake['id']} [{mistake['tag']}] {mistake['question']} "
            f"错因：{mistake['reason']}，下次复习 {mistake['next_review']}"
        )
    return 0


def cmd_review(args: argparse.Namespace) -> int:
    data = load_data(args.data)
    try:
        mistake = review_mistake(data, args.id, args.result == "correct", args.today)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    save_data(args.data, data)
    print(f"错题 #{mistake['id']} 已复习，下次复习 {mistake['next_review']}。")
    return 0


def cmd_prompt(args: argparse.Namespace) -> int:
    print(make_tutor_prompt(args.question, args.attempt, args.stuck, args.level))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="homework-companion",
        description="作业陪练：排作业、记错题、把卡住的题变成好提问。",
    )
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="数据文件路径")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("add-task", help="记一份作业")
    p.add_argument("--title", required=True)
    p.add_argument("--subject", required=True)
    p.add_argument("--due", required=True, type=parse_day)
    p.add_argument("--minutes", type=int, default=50)
    p.set_defaults(func=cmd_add_task)

    p = sub.add_parser("list-tasks", help="看作业清单")
    p.set_defaults(func=cmd_list_tasks)

    p = sub.add_parser("done", help="把一份作业标记完成")
    p.add_argument("--id", type=int, required=True)
    p.set_defaults(func=cmd_done)

    p = sub.add_parser("plan", help="按截止日期排先后")
    p.add_argument("--today", type=parse_day, default=date.today())
    p.set_defaults(func=cmd_plan)

    p = sub.add_parser("add-mistake", help="记一道错题")
    p.add_argument("--question", required=True)
    p.add_argument("--my-answer", required=True)
    p.add_argument("--correct-idea", required=True)
    p.add_argument("--reason", required=True)
    p.add_argument("--tag", default="未分类")
    p.add_argument("--today", type=parse_day, default=date.today())
    p.set_defaults(func=cmd_add_mistake)

    p = sub.add_parser("list-mistakes", help="看错题本")
    p.set_defaults(func=cmd_list_mistakes)

    p = sub.add_parser("review", help="复习一道错题")
    p.add_argument("--id", type=int, required=True)
    p.add_argument("--result", choices=["correct", "wrong"], required=True)
    p.add_argument("--today", type=parse_day, default=date.today())
    p.set_defaults(func=cmd_review)

    p = sub.add_parser("prompt", help="生成给辅导老师/AI的提问")
    p.add_argument("--question", required=True)
    p.add_argument("--attempt", default="")
    p.add_argument("--stuck", default="")
    p.add_argument("--level", type=int, choices=[1, 2, 3], default=1)
    p.set_defaults(func=cmd_prompt)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
