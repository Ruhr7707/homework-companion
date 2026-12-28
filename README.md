# 作业陪练 Homework Companion

一个离线小工具，帮学生把作业做顺：排截止日期、记错题、按间隔复习，
并把“这题不会”变成一句辅导老师或 AI 能真正帮上忙的提问。

它不登录学习平台、不替人答题、不替人提交。题目还是自己做，
工具负责陪练：先想、先试、卡住再要提示，做错了记下来复习。

## 能做什么

- **排作业**：记下科目、截止日期和预计用时，按紧急程度排先后，
  自动拆成 25 分钟小段。
- **错题本**：记录题目、自己的答案、正确思路和错因；
  复习答对就拉长间隔（1、3、7、14、30 天），答错就回到第一档。
- **三级提示提问**：把题目、已尝试的做法和卡点整理成提问，
  可选只给小提示、讲第一步、或完整讲解加同类练习。

不需要账号、不需要联网、不需要 API 钥匙，数据只存在本地 JSON 文件里。

## 快速开始

需要 Python 3.10 或更新版本。

```bash
git clone https://github.com/Ruhr7707/homework-companion.git
cd homework-companion

# 记一份作业
python3 homework_companion.py add-task --subject 英语 --title "Unit 2" --due 2026-12-31 --minutes 50

# 看先做哪份
python3 homework_companion.py plan

# 卡住时生成提问（等级 1 只给小提示）
python3 homework_companion.py prompt \
  --question "这句为什么用过去式？" \
  --attempt "我选了现在式" \
  --stuck "看不出时间线索" \
  --level 1

# 记一道错题
python3 homework_companion.py add-mistake \
  --question "这句为什么用过去式？" \
  --my-answer "现在式" \
  --correct-idea "句中有 yesterday，要用过去式" \
  --reason "没看时间状语" \
  --tag 英语语法

# 复习错题
python3 homework_companion.py list-mistakes
python3 homework_companion.py review --id 1 --result correct
```

数据默认存在当前目录的 `homework-companion.json`，
也可以用 `--data 路径` 指定别的位置。

## 给 AI 助手用

仓库里带了 `SKILL.md`，AI 助手可以按里面的规矩陪学生做作业：
先问学生试过什么，按三级提示慢慢给，讲完出同类题检查，
错题记进错题本；不代答整份作业、不代提交。

## 测试

```bash
python3 -m unittest discover -s tests -v
```

## 许可证

MIT
