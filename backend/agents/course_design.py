from agents.base import BaseAgent
from graph.state import TeachingState
from models.schemas import CoursePlan
from rag.retriever import retrieve_knowledge
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableConfig

COURSE_PROMPT = """你是一位课程设计专家。请根据以下信息设计课程方案。

参考知识：
{knowledge}

课程信息：
- 科目：{subject}
- 主题：{topic}
- 目标受众：{target_audience}
- 课时：{duration}
- 教学目标：{objectives}

请严格按照结构化格式输出课程方案。"""

COLLECT_PROMPT = """你是一位课程设计专家。用户希望设计一门课程，但提供的信息不完整。

已有信息：
- 科目：{subject}
- 主题：{topic}
- 目标受众：{target_audience}
- 课时：{duration}
- 教学目标：{objectives}

缺失的字段：{missing_fields}

请用友好的语气询问用户补充缺失信息，每次只问最重要的1-2个问题。"""

# 课程设计所需字段
REQUIRED_FIELDS = ["subject", "topic", "target_audience", "duration", "objectives"]

# 字段中文映射
FIELD_LABELS = {
    "subject": "科目",
    "topic": "主题/知识点",
    "target_audience": "目标受众",
    "duration": "课时",
    "objectives": "教学目标",
}


class CourseDesignAgent(BaseAgent):
    def __init__(self):
        super().__init__("course_design", "课程设计")

    async def process(self, state: TeachingState, config: RunnableConfig) -> dict:
        # 获取或初始化任务数据
        task_data = state.get("task_data") or {}
        task_step = state.get("task_step") or "init"

        if task_step == "init":
            return await self._handle_init(state, task_data)
        elif task_step == "collecting":
            return await self._handle_collecting(state, task_data)
        elif task_step == "generating":
            return await self._handle_generating(state, task_data)
        else:
            return await self._handle_init(state, task_data)

    async def _handle_init(self, state: TeachingState, task_data: dict) -> dict:
        """初始步骤：解析用户输入，提取课程信息"""
        last_msg = state["messages"][-1].content

        # 尝试从消息中提取信息
        extracted = await self._extract_info(last_msg)
        task_data.update(extracted)

        # 检查缺失字段
        missing = [f for f in REQUIRED_FIELDS if not task_data.get(f)]

        if missing:
            # 信息不全，进入收集模式
            return await self._ask_for_missing(state, task_data, missing)

        # 信息完整，直接生成
        return await self._generate_course(state, task_data)

    async def _handle_collecting(self, state: TeachingState, task_data: dict) -> dict:
        """收集模式：处理用户补充的信息"""
        last_msg = state["messages"][-1].content

        # 尝试解析用户补充的信息
        extracted = await self._extract_info(last_msg)
        task_data.update(extracted)

        # 检查是否还有缺失
        missing = [f for f in REQUIRED_FIELDS if not task_data.get(f)]

        if missing:
            return await self._ask_for_missing(state, task_data, missing)

        return await self._generate_course(state, task_data)

    async def _handle_generating(self, state: TeachingState, task_data: dict) -> dict:
        """生成步骤：直接生成课程"""
        return await self._generate_course(state, task_data)

    async def _ask_for_missing(
        self, state: TeachingState, task_data: dict, missing: list[str]
    ) -> dict:
        """询问缺失字段"""
        missing_labels = [FIELD_LABELS.get(f, f) for f in missing]

        prompt = COLLECT_PROMPT.format(
            subject=task_data.get("subject", "未指定"),
            topic=task_data.get("topic", "未指定"),
            target_audience=task_data.get("target_audience", "未指定"),
            duration=task_data.get("duration", "未指定"),
            objectives=task_data.get("objectives", "未指定"),
            missing_fields="、".join(missing_labels),
        )

        response = await self.llm.ainvoke(prompt)

        return {
            "messages": [AIMessage(content=response.content)],
            "current_task": "course_design",
            "task_data": task_data,
            "task_step": "collecting",
        }

    async def _generate_course(self, state: TeachingState, task_data: dict) -> dict:
        """生成课程方案"""
        subject = task_data.get("subject", "Python")
        topic = task_data.get("topic", "")

        # 检索知识
        query = f"{subject} {topic}" if topic else subject
        knowledge = await retrieve_knowledge(query, subject)

        prompt = COURSE_PROMPT.format(
            knowledge=knowledge or "暂无参考知识，请根据通用知识设计。",
            subject=task_data.get("subject", "未指定"),
            topic=task_data.get("topic", "未指定"),
            target_audience=task_data.get("target_audience", "未指定"),
            duration=task_data.get("duration", "未指定"),
            objectives=task_data.get("objectives", "未指定"),
        )

        # 结构化输出
        structured_llm = self.llm.with_structured_output(CoursePlan)
        result = await structured_llm.ainvoke(prompt)

        # 格式化输出
        output_lines = [f"# {result.title}\n"]
        output_lines.append("## 教学目标")
        for obj in result.objectives:
            output_lines.append(f"- {obj}")
        output_lines.append("\n## 课程大纲")
        for i, item in enumerate(result.outline, 1):
            output_lines.append(f"{i}. {item}")
        output_lines.append("\n## 教学材料")
        for mat in result.materials:
            output_lines.append(f"- {mat}")
        output_lines.append(f"\n## 评估方式\n{result.assessment}")
        if result.notes:
            output_lines.append(f"\n## 备注\n{result.notes}")

        return {
            "messages": [AIMessage(content="\n".join(output_lines))],
            "task_data": result.model_dump(),
            "task_step": "completed",
            "current_task": None,
        }

    async def _extract_info(self, text: str) -> dict:
        """从用户消息中提取课程信息"""
        extract_prompt = """从以下用户消息中提取课程设计相关信息，以JSON格式返回。
可提取字段：subject(科目), topic(主题), target_audience(目标受众), duration(课时), objectives(教学目标)。
如果某个字段无法提取，则不包含该字段。只返回JSON，不要其他内容。

用户消息：{text}"""

        response = await self.llm.ainvoke(extract_prompt.format(text=text))
        import json

        try:
            content = response.content.strip()
            # 尝试提取JSON部分
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            return json.loads(content)
        except (json.JSONDecodeError, IndexError):
            self.logger.warning("信息提取失败，返回空字典")
            return {}
