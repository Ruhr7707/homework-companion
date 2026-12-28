import unittest
from datetime import date

from homework_companion import (
    add_mistake,
    add_task,
    make_plan,
    make_tutor_prompt,
    review_mistake,
    sorted_tasks,
)


class HomeworkCompanionTests(unittest.TestCase):
    def test_tasks_sorted_by_due_date(self):
        data = {"tasks": [], "mistakes": []}
        add_task(data, "Unit 3", "英语", date(2026, 12, 31), 50)
        add_task(data, "Unit 2", "英语", date(2026, 12, 30), 50)
        self.assertEqual([t["title"] for t in sorted_tasks(data)], ["Unit 2", "Unit 3"])

    def test_plan_marks_urgency_and_sessions(self):
        data = {"tasks": [], "mistakes": []}
        add_task(data, "阅读理解", "英语", date(2026, 12, 28), 51)
        plan = make_plan(data, date(2026, 12, 28))
        self.assertEqual(plan[0]["urgency"], "今天截止")
        self.assertEqual(plan[0]["sessions_25min"], 3)

    def test_mistake_review_schedule_moves_forward_then_resets(self):
        data = {"tasks": [], "mistakes": []}
        mistake = add_mistake(
            data, "2+2=?", "5", "数清数量", "粗心", "数学", date(2026, 12, 28)
        )
        self.assertEqual(mistake["next_review"], "2026-12-29")
        reviewed = review_mistake(data, mistake["id"], True, date(2026, 12, 29))
        self.assertEqual(reviewed["next_review"], "2027-01-01")
        reset = review_mistake(data, mistake["id"], False, date(2027, 1, 1))
        self.assertEqual(reset["stage"], 0)
        self.assertEqual(reset["next_review"], "2027-01-02")

    def test_prompt_keeps_attempt_and_hint_level(self):
        prompt = make_tutor_prompt("为什么用过去式？", "我选了现在式", "看不出时间", 1)
        self.assertIn("我已经试过：我选了现在式", prompt)
        self.assertIn("只给一个小提示", prompt)
        self.assertIn("不要替我提交作业", prompt)

    def test_invalid_minutes_rejected(self):
        data = {"tasks": [], "mistakes": []}
        with self.assertRaises(ValueError):
            add_task(data, "作业", "英语", date(2026, 12, 31), 0)


if __name__ == "__main__":
    unittest.main()
