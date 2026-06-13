from agents.base import BaseAgent
from graph.state import TeachingState
from models.schemas import HomeworkScore, ExamReport
from rag.retriever import retrieve_knowledge
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig

GRADE_HOMEWORK_PROMPT = """你是一位专业的作业批改专家。请根据以下信息批改学生作业。

参考知识：
{knowledge}

题目：{question}
标准答案：{standard_answer}
学生答案：{student_answer}

请严格按照结构化格式输出评分结果，包括：
1. total_score: 总分(0-100)
2. rubric_items: 各评分维度(正确性、完整性、规范性等)
3. overall_feedback: 总体反馈
4. confidence: 置信度(0-1)
5. suggestions: 改进建议列表"""

GRADE_EXAM_PROMPT = """你是一位专业的试卷批改专家。请根据以下信息批改试卷。

参考知识：
{knowledge}

题目列表：
{questions}

学生答案列表：
{student_answers}

请严格按照结构化格式输出评分结果，包括：
1. total_score: 总分(0-100)
2. question_scores: 每题评分
3. overall_feedback: 总体反馈
4. confidence: 置信度(0-1)"""


class GraderAgent(BaseAgent):
    def __init__(self):
        super().__init__("grader", "智能批改")

    async def process(self, state: TeachingState, config: RunnableConfig) -> dict:
        intent = state.get("intent", "")

        if intent == "grade_exam":
            return await self._grade_exam(state)
        else:
            return await self._grade_homework(state)

    async def _grade_homework(self, state: TeachingState) -> dict:
        """批改单道作业"""
        task_data = state.get("task_data") or {}
        last_msg = state["messages"][-1].content

        # 从task_data或消息中获取信息
        question = task_data.get("question", last_msg)
        student_answer = task_data.get("student_answer", "")
        standard_answer = task_data.get("standard_answer", "")
        subject = task_data.get("subject", "Python")

        if not student_answer:
            # 尝试从消息中解析
            parsed = await self._parse_grade_input(last_msg)
            question = parsed.get("question", question)
            student_answer = parsed.get("student_answer", student_answer)
            standard_answer = parsed.get("standard_answer", standard_answer)

        # 检索知识
        knowledge = await retrieve_knowledge(question, subject)

        prompt = GRADE_HOMEWORK_PROMPT.format(
            knowledge=knowledge or "暂无参考知识。",
            question=question,
            standard_answer=standard_answer or "无标准答案，请根据专业知识评判",
            student_answer=student_answer,
        )

        # 结构化输出
        structured_llm = self.llm.with_structured_output(HomeworkScore)
        result = await structured_llm.ainvoke(prompt)

        # 格式化输出
        output_lines = [f"## 批改结果\n"]
        output_lines.append(f"**总分：{result.total_score}/100**\n")
        output_lines.append("### 评分详情")
        for item in result.rubric_items:
            output_lines.append(f"- {item.dimension}：{item.score}分 - {item.feedback}")
        output_lines.append(f"\n### 总体反馈\n{result.overall_feedback}")
        output_lines.append(f"\n**置信度：{result.confidence:.2f}**")
        if result.suggestions:
            output_lines.append("\n### 改进建议")
            for s in result.suggestions:
                output_lines.append(f"- {s}")

        return {
            "messages": [AIMessage(content="\n".join(output_lines))],
            "task_data": result.model_dump(),
        }

    async def _grade_exam(self, state: TeachingState) -> dict:
        """批改整份试卷"""
        task_data = state.get("task_data") or {}
        last_msg = state["messages"][-1].content

        questions = task_data.get("questions", [])
        student_answers = task_data.get("student_answers", [])
        subject = task_data.get("subject", "Python")

        if not questions or not student_answers:
            parsed = await self._parse_exam_input(last_msg)
            questions = parsed.get("questions", questions)
            student_answers = parsed.get("student_answers", student_answers)

        # 格式化题目和学生答案
        q_text = "\n".join([f"第{i+1}题：{q}" for i, q in enumerate(questions)])
        a_text = "\n".join([f"第{i+1}题答案：{a}" for i, a in enumerate(student_answers)])

        # 检索知识
        knowledge = await retrieve_knowledge(q_text, subject)

        prompt = GRADE_EXAM_PROMPT.format(
            knowledge=knowledge or "暂无参考知识。",
            questions=q_text,
            student_answers=a_text,
        )

        # 结构化输出
        structured_llm = self.llm.with_structured_output(ExamReport)
        result = await structured_llm.ainvoke(prompt)

        # 格式化输出
        output_lines = [f"## 试卷批改结果\n"]
        output_lines.append(f"**总分：{result.total_score}/100**\n")
        output_lines.append("### 各题评分")
        for qs in result.question_scores:
            output_lines.append(
                f"- 第{qs.question_index+1}题：{qs.score}分 - {qs.feedback}"
            )
        output_lines.append(f"\n### 总体反馈\n{result.overall_feedback}")
        output_lines.append(f"\n**置信度：{result.confidence:.2f}**")

        return {
            "messages": [AIMessage(content="\n".join(output_lines))],
            "task_data": result.model_dump(),
        }

    async def _parse_grade_input(self, text: str) -> dict:
        """解析批改输入"""
        parse_prompt = """从以下文本中提取批改相关信息，以JSON格式返回。
可提取字段：question(题目), student_answer(学生答案), standard_answer(标准答案)。
如果某个字段无法提取，则设为空字符串。只返回JSON。

文本：{text}"""

        response = await self.llm.ainvoke(parse_prompt.format(text=text))
        import json

        try:
            content = response.content.strip()
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            return json.loads(content)
        except (json.JSONDecodeError, IndexError):
            return {}

    async def _parse_exam_input(self, text: str) -> dict:
        """解析试卷批改输入"""
        parse_prompt = """从以下文本中提取试卷批改相关信息，以JSON格式返回。
可提取字段：questions(题目列表，字符串数组), student_answers(学生答案列表，字符串数组)。
如果某个字段无法提取，则设为空数组。只返回JSON。

文本：{text}"""

        response = await self.llm.ainvoke(parse_prompt.format(text=text))
        import json

        try:
            content = response.content.strip()
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            return json.loads(content)
        except (json.JSONDecodeError, IndexError):
            return {}
