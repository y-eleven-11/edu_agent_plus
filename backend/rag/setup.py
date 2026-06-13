"""
向量库初始化模块 - 使用Chroma持久化存储教学知识
"""
import os
import logging
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from core.config import settings
from core.llm_factory import embeddings

logger = logging.getLogger(__name__)

# 12条教学知识数据
TEACHING_KNOWLEDGE = [
    "Python基础：变量与数据类型。Python中常见的数据类型包括int（整数）、float（浮点数）、str（字符串）、bool（布尔值）、list（列表）、tuple（元组）、dict（字典）和set（集合）。变量无需声明类型，由赋值自动推断。",
    "Python基础：条件语句。if-elif-else语句用于条件判断。Python使用缩进表示代码块，条件表达式不需要括号。三元运算符语法为：value_if_true if condition else value_if_false。",
    "Python基础：循环语句。for循环用于遍历可迭代对象，while循环用于条件循环。break跳出整个循环，continue跳过当前迭代。range()函数生成整数序列，常用于for循环。",
    "Python基础：列表与元组。列表(list)是可变有序序列，支持增删改查；元组(tuple)是不可变有序序列，一旦创建不能修改。列表方法包括append、extend、insert、remove、pop、sort等。列表推导式提供了简洁的创建方式。",
    "Python基础：字典与集合。字典(dict)是键值对的无序集合，通过键快速查找值。集合(set)是无序不重复元素的集合，支持交集、并集、差集运算。字典推导式和集合推导式与列表推导式类似。",
    "Python基础：函数定义。使用def关键字定义函数，支持默认参数、关键字参数、可变参数(*args)和关键字可变参数(**kwargs)。lambda表达式创建匿名函数。函数是一等公民，可以作为参数传递。",
    "Python进阶：面向对象编程。类使用class关键字定义，__init__为构造方法。支持继承、多态、封装。@property装饰器将方法变为属性，@staticmethod和@classmethod定义静态方法和类方法。魔术方法如__str__、__repr__、__len__等定制类行为。",
    "Python进阶：文件操作。使用open()函数打开文件，推荐with语句自动管理资源。读模式'r'、写模式'w'、追加模式'a'。csv模块处理CSV文件，json模块处理JSON文件。Path对象(pathlib)提供更现代的路径操作方式。",
    "Python进阶：异常处理。try-except-else-finally语句捕获和处理异常。常见异常类型：TypeError、ValueError、KeyError、IndexError、FileNotFoundError等。自定义异常继承Exception类。raise语句主动抛出异常。",
    "Python进阶：模块与包。import语句导入模块，from...import导入特定对象。__name__=='__main__'判断主模块。pip安装第三方包，requirements.txt管理依赖。虚拟环境venv隔离项目依赖。",
    "Python进阶：迭代器与生成器。迭代器实现__iter__和__next__方法。生成器使用yield关键字，是简化版的迭代器。生成器表达式类似列表推导式但使用圆括号。itertools模块提供常用迭代工具。",
    "Python进阶：装饰器与上下文管理器。装饰器是修改函数行为的语法糖，使用@语法。上下文管理器实现__enter__和__exit__方法，contextlib模块提供简化工具。functools.wraps保留被装饰函数的元信息。",
]

_vectorstore = None


def get_text_splitter() -> RecursiveCharacterTextSplitter:
    """获取文本分割器"""
    return RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
        separators=["\n\n", "\n", "。", "；", "，", " ", ""],
    )


def _create_documents():
    """将教学知识转换为Document对象"""
    from langchain_core.documents import Document
    documents = []
    for i, text in enumerate(TEACHING_KNOWLEDGE, 1):
        documents.append(
            Document(
                page_content=text,
                metadata={"source": "teaching_knowledge", "doc_id": i, "category": "Python"},
            )
        )
    return documents


def init_vectorstore() -> Chroma:
    """初始化向量库（如已存在则加载）"""
    global _vectorstore

    if _vectorstore is not None:
        return _vectorstore

    persist_dir = settings.CHROMA_PERSIST_DIR

    # 如果已有持久化数据，直接加载
    if os.path.exists(persist_dir) and os.listdir(persist_dir):
        logger.info(f"加载已有向量库: {persist_dir}")
        _vectorstore = Chroma(
            persist_directory=persist_dir,
            embedding_function=embeddings,
        )
        return _vectorstore

    # 首次运行：创建向量库并灌入数据
    logger.info("创建新向量库并灌入教学知识...")
    os.makedirs(persist_dir, exist_ok=True)

    documents = _create_documents()
    splitter = get_text_splitter()
    splits = splitter.split_documents(documents)

    _vectorstore = Chroma.from_documents(
        documents=splits,
        embedding=embeddings,
        persist_directory=persist_dir,
    )

    logger.info(f"向量库初始化完成，共 {len(splits)} 个文档片段")
    return _vectorstore


def get_vectorstore() -> Chroma:
    """获取向量库实例"""
    if _vectorstore is None:
        return init_vectorstore()
    return _vectorstore
