from __future__ import annotations

from pathlib import Path
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

SKILL_DIR = Path("/Users/coding/.codex/plugins/cache/openai-primary-runtime/documents/26.430.10722/skills/documents")
sys.path.append(str(SKILL_DIR / "scripts"))
from table_geometry import apply_table_geometry, column_widths_from_weights  # noqa: E402


ROOT = Path("/Users/coding/Desktop/dhkb2")
OUT = ROOT / "DH-TechNavigator_DocEng_System_Overview.docx"
CONTENT_WIDTH_DXA = 9360
ACCENT = RGBColor(31, 78, 121)
MUTED = RGBColor(89, 89, 89)
LIGHT_BLUE = "EAF3FB"
LIGHT_GRAY = "F4F6F8"


def set_run_font(run, *, size: int | float | None = None, bold: bool | None = None, color: RGBColor | None = None) -> None:
    run.font.name = "Arial"
    r_pr = run._element.get_or_add_rPr()
    r_fonts = r_pr.rFonts
    if r_fonts is None:
        r_fonts = OxmlElement("w:rFonts")
        r_pr.append(r_fonts)
    r_fonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color:
        run.font.color.rgb = color


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_text(cell, text: str, *, bold: bool = False, color: RGBColor | None = None, size: int = 9) -> None:
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold, color=color)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def add_hyperlink(paragraph, text: str, url: str):
    part = paragraph.part
    r_id = part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    run = OxmlElement("w:r")
    r_pr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0563C1")
    r_pr.append(color)
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    r_pr.append(underline)
    run.append(r_pr)
    text_node = OxmlElement("w:t")
    text_node.text = text
    run.append(text_node)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def style_doc(doc: Document) -> None:
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(0.85)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(0.9)
    section.right_margin = Inches(0.9)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Arial"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    normal.font.size = Pt(10.5)
    normal.paragraph_format.line_spacing = 1.12
    normal.paragraph_format.space_after = Pt(5)

    for name, size, before, after in [
        ("Title", 22, 0, 10),
        ("Subtitle", 11, 0, 10),
        ("Heading 1", 15, 14, 6),
        ("Heading 2", 12.5, 10, 4),
        ("Heading 3", 10.5, 8, 3),
    ]:
        style = styles[name]
        style.font.name = "Arial"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        style.font.size = Pt(size)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        if name.startswith("Heading"):
            style.font.color.rgb = ACCENT
            style.font.bold = True

    header = section.header
    header_p = header.paragraphs[0]
    header_p.text = ""
    header_p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = header_p.add_run("DH-TechNavigator · DocEng Short Paper System Brief")
    set_run_font(run, size=8.5, color=MUTED)
    p_pr = header_p._p.get_or_add_pPr()
    border = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), "D9E2F3")
    border.append(bottom)
    p_pr.append(border)

    footer = section.footer
    footer_p = footer.paragraphs[0]
    footer_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer_p.text = ""
    footer_run = footer_p.add_run("Page ")
    set_run_font(footer_run, size=8.5)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer_p._p.append(field)


def paragraph(doc: Document, text: str = "", style: str | None = None, *, color: RGBColor | None = None, bold: bool = False):
    p = doc.add_paragraph(style=style)
    if text:
        r = p.add_run(text)
        set_run_font(r, bold=bold, color=color)
    return p


def bullet(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    set_run_font(r, size=10)


def numbered(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="List Number")
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    set_run_font(r, size=10)


def note_box(doc: Document, title: str, body: str) -> None:
    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    apply_table_geometry(table, [CONTENT_WIDTH_DXA], table_width_dxa=CONTENT_WIDTH_DXA)
    cell = table.cell(0, 0)
    set_cell_shading(cell, LIGHT_BLUE)
    cell.text = ""
    p1 = cell.paragraphs[0]
    r1 = p1.add_run(title)
    set_run_font(r1, size=10.5, bold=True, color=ACCENT)
    p2 = cell.add_paragraph()
    p2.paragraph_format.space_after = Pt(0)
    r2 = p2.add_run(body)
    set_run_font(r2, size=10)


def make_table(doc: Document, headers: list[str], rows: list[list[str]], weights: list[float]) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    widths = column_widths_from_weights(weights, CONTENT_WIDTH_DXA)
    for idx, header in enumerate(headers):
        cell = table.cell(0, idx)
        set_cell_shading(cell, LIGHT_GRAY)
        set_cell_text(cell, header, bold=True, color=ACCENT, size=9)
    for row in rows:
        cells = table.add_row().cells
        for idx, value in enumerate(row):
            set_cell_text(cells[idx], value, size=8.8)
    apply_table_geometry(table, widths, table_width_dxa=CONTENT_WIDTH_DXA)
    doc.add_paragraph()


def add_flow(doc: Document) -> None:
    headers = ["Stage", "Document operation", "System implementation"]
    rows = [
        ["1. Requirement capture", "把学生的模糊项目想法转为可计算的需求文档片段", "解析研究目标、对象、限制条件和期望成果"],
        ["2. Evidence retrieval", "从文献库、案例库和图谱中检索可引用的证据", "RAG 文献片段检索 + 图谱路径检索 + 案例匹配"],
        ["3. Route assembly", "生成结构化技术路线草案", "方法—技术—工具路径、约束匹配、风险提示"],
        ["4. Explanation and provenance", "把推荐理由、证据来源和推理路径写入文档", "evidence_chain、参考文献、案例超链接、候选审核"],
        ["5. Revision support", "为教师和学生提供可修改、可复用的路线文档", "Markdown 导出、元数据质检、人工审核和版本化扩展空间"],
    ]
    make_table(doc, headers, rows, [1.1, 2.0, 2.2])


def build() -> None:
    doc = Document()
    style_doc(doc)

    paragraph(doc, "DH-TechNavigator", "Title", color=ACCENT, bold=True)
    paragraph(
        doc,
        "面向 ACM DocEng Short Paper 的系统技术路线与功能说明",
        "Subtitle",
        color=MUTED,
    )
    paragraph(
        doc,
        "本文档用于说明当前数字人文技术与工具选型系统的研究定位、技术路线、组成模块、文档工程价值和投稿前评估准备。写法参考 DocEng Short Paper 常见的 problem-driven, system-oriented, evaluation-aware 逻辑，而不是单纯的平台介绍。",
    )
    make_table(
        doc,
        ["Item", "Content"],
        [
            ["Target venue", "ACM Symposium on Document Engineering (DocEng 2026), Short Papers / Demonstrations track"],
            ["Suggested title", "DH-TechNavigator: A Knowledge-Augmented Document Engineering System for Digital Humanities Technology Route Recommendation"],
            ["Primary scenario", "数字人文课程或项目式学习中，学生把模糊研究想法转化为可执行、可追溯、低成本的技术路线文档。"],
            ["Current system scale", "331 篇文献全部解析；104 个正式知识实体；45,392 条图谱关系；50,393 条待审核候选；24 个线上数字人文案例；21 个工具实体。"],
            ["Document status", "System brief and paper-preparation memo. 不是最终投稿稿件，可继续压缩为 4-page short paper。"],
        ],
        [1.2, 4.2],
    )

    doc.add_page_break()

    paragraph(doc, "1. Conference Fit and Writing Position", "Heading 1")
    paragraph(
        doc,
        "DocEng 的核心关切不是单纯的推荐算法，而是文档如何被建模、生成、转换、验证、解释和维护。当前系统最适合被表述为一个“文档工程系统”：它把学生的项目需求、数字人文文献、工具条目、案例来源和图谱推理路径组织成结构化文档，并最终生成可引用、可修改的技术路线推荐文档。",
    )
    note_box(
        doc,
        "Recommended positioning",
        "The contribution should be framed as a document-centered workflow for generating traceable technology route documents, rather than as a generic AI chatbot or a generic tool recommender.",
    )
    make_table(
        doc,
        ["DocEng theme", "How this system responds", "Evidence in current system"],
        [
            ["AI-powered document solutions", "用 RAG、知识图谱和外接 LLM 生成技术路线文档", "推荐页支持流式生成完整方案，并显示图谱推理过程"],
            ["LLM integration", "LLM 不直接裸答，而是在检索和图谱路径约束后生成文本", "模型接入页、solution agent、RAG retrieval、fallback template"],
            ["Trust", "来源标注、证据链、人工候选审核、元数据质检", "evidence_chain、候选实体审核、元数据质量等级"],
            ["Sustainability", "检索优先、模板回退、复用图谱路径，减少不必要 LLM 调用", "本地模板可离线生成，RAG 只传入相关证据"],
            ["Education and accessibility", "降低非技术背景学生选择工具和规划路线的门槛", "面向数字人文课程项目，输出可读方案而非技术名词堆叠"],
        ],
        [1.1, 2.2, 2.0],
    )

    paragraph(doc, "2. Problem Statement", "Heading 1")
    paragraph(
        doc,
        "数字人文课程项目通常要求学生同时处理研究问题、资料来源、工具选择、技术步骤和成果表达。对初学者而言，困难不在于某一个工具本身，而在于如何把项目想法转译为一份完整的技术路线文档。普通 LLM 可以生成建议，但容易出现不稳定、缺少来源、无法解释推荐理由、修改成本高等问题。",
    )
    paragraph(doc, "The paper can formulate the research problem as follows:", "Heading 2")
    bullet(doc, "How can a document engineering system transform vague digital humanities project requirements into structured, traceable, and sustainable technology route documents?")
    bullet(doc, "How can knowledge graphs, retrieval, and LLMs be combined so that generated route documents remain explainable and source-grounded?")
    bullet(doc, "How can the system reduce revision effort for students while preserving teacher oversight and provenance?")

    paragraph(doc, "3. System Overview", "Heading 1")
    paragraph(
        doc,
        "DH-TechNavigator 的总体路线是：先把文献和案例组织成结构化知识，再根据用户需求检索证据和图谱路径，最后生成技术路线文档。系统当前不是训练一个新模型，而是把文献解析、知识抽取、图谱推理、RAG 和大模型生成组合成一个可控工作流。",
    )
    add_flow(doc)

    paragraph(doc, "4. Document-Centered Data Model", "Heading 1")
    paragraph(
        doc,
        "为了贴合 DocEng，论文中应把系统的数据组织说成文档模型，而不仅仅是数据库表。系统中的核心对象可以抽象为以下结构：",
    )
    make_table(
        doc,
        ["Object", "Fields / representation", "Role in generated route document"],
        [
            ["Document", "title, authors, institutions, source, chunks, metadata quality", "提供文献证据、参考文献和可追溯片段"],
            ["Project requirement", "goal, domain, data object, task, constraints, expected output", "定义技术路线文档的输入和评价依据"],
            ["Knowledge entity", "scenario, problem, task, data object, method, technology, tool, case, instance", "构成图谱节点和推荐路径"],
            ["Knowledge relation", "uses_method, uses_technology, uses_tool, instance_of, related_to", "解释为什么某个工具或方法被推荐"],
            ["Route document", "methods, technologies, tools, workflow, risks, alternatives, evidence", "系统最终输出，可作为课程项目方案"],
            ["Review record", "candidate status, confidence, evidence text, accepted/rejected", "支持人工审核和知识库持续修正"],
        ],
        [1.1, 2.3, 1.9],
    )

    paragraph(doc, "5. Functional Components", "Heading 1")
    make_table(
        doc,
        ["Module", "Implemented functions", "DocEng significance"],
        [
            ["Literature ingestion", "PDF/DOCX/TXT/MD 上传、去重、MinIO 存储、文献列表和详情", "把原始材料转化为可管理的文档对象"],
            ["Metadata extraction and quality check", "自动识别标题、作者、机构、关键词；质检等级；建议修正", "提升引用和检索可靠性，避免错误元数据污染生成文档"],
            ["Text parsing and chunking", "正文抽取、文本切片、保留 chunk_id 和 evidence text", "为 RAG 和证据追溯提供文档片段粒度"],
            ["Hybrid knowledge extraction", "规则词表、本体关系、候选实体、候选关系、人工审核", "让知识抽取结果可解释、可修正、可持续维护"],
            ["Knowledge graph visualization", "总图谱、论文局部图谱、候选节点、候选关系、力导向可视化", "把文档知识结构显性化，支持审查与解释"],
            ["Recommendation and route generation", "需求解析、方法-技术-工具路径、约束匹配、证据链、完整方案生成", "把知识库转化为可读、可修改的技术路线文档"],
            ["Model integration", "DeepSeek 等外接模型配置，流式输出，本地模板回退", "兼顾 AI 生成能力和系统鲁棒性"],
        ],
        [1.2, 2.4, 1.9],
    )

    paragraph(doc, "6. Technical Route", "Heading 1")
    paragraph(doc, "6.1 Backend route", "Heading 2")
    numbered(doc, "Document service stores metadata and files, then triggers parsing tasks.")
    numbered(doc, "Parsing service extracts text, chunks it, stores chunks, and runs deterministic knowledge extraction.")
    numbered(doc, "Hybrid extraction service mines candidate entities and relations, especially concrete instances such as projects, works, places, people, and organizations.")
    numbered(doc, "Knowledge repository stores entities, mentions, relations, and candidate review status in PostgreSQL.")
    numbered(doc, "Recommendation service scores method paths by demand match, graph relation, centrality, path completeness, evidence, and user constraints.")
    numbered(doc, "Solution agent merges graph recommendation, RAG evidence, online cases, and LLM text generation into a structured report.")
    paragraph(doc, "6.2 Frontend route", "Heading 2")
    numbered(doc, "Document upload and list pages support ingestion, preview, editing, and parsing.")
    numbered(doc, "Metadata quality page shows risk levels and suggested fixes.")
    numbered(doc, "Knowledge graph page supports global/local graph browsing, candidate filtering, and batch review.")
    numbered(doc, "Recommendation page supports route summary, evidence chain, stream generation, and Markdown export.")

    paragraph(doc, "7. Trust and Sustainability Mechanisms", "Heading 1")
    make_table(
        doc,
        ["Mechanism", "Implementation in system", "Paper wording"],
        [
            ["Source attribution", "每个证据文献包含 title、authors、evidence_texts、relation", "Generated recommendations are grounded in retrieved document fragments."],
            ["Explanation", "每个方案包含 evidence_chain：需求命中、图谱路径、推荐依据、文献证据、约束匹配", "The system exposes the reasoning path behind each recommendation."],
            ["Human-in-the-loop review", "候选实体和候选关系需要通过/驳回才能进入正式图谱", "The knowledge base is expandable but not fully automatic."],
            ["Metadata quality control", "高/中/低/正常等级用于识别标题、作者、机构、关键词等风险", "The system treats metadata quality as part of document trust."],
            ["Retrieval-first generation", "先筛选图谱路径和文献片段，再调用 LLM 组织语言", "The LLM is used for document synthesis, not unconstrained decision making."],
            ["Template fallback", "外接模型失败时本地模板仍能生成方案", "The workflow remains usable without depending on continuous LLM availability."],
        ],
        [1.2, 2.3, 1.8],
    )

    paragraph(doc, "8. Current System Evidence", "Heading 1")
    make_table(
        doc,
        ["Metric", "Current value", "Interpretation for paper"],
        [
            ["Documents in repository", "331", "可作为初步课堂/原型知识库规模"],
            ["Parsed documents", "331", "说明全量文献已进入解析和知识抽取流程"],
            ["Formal knowledge entities", "104", "正式图谱目前保持较小、可控"],
            ["Knowledge relations", "45,392", "关系主要来自文献片段和规则抽取，可用于推荐路径"],
            ["Extraction candidates", "50,393 pending", "候选池较大，需要人工审核机制支撑持续扩展"],
            ["Tool entities", "21", "可用于工具推荐，但投稿前应补充工具属性和数据集条目"],
            ["Online DH cases", "24", "支持案例参照和外部实践说明"],
        ],
        [1.7, 1.2, 2.4],
    )
    note_box(
        doc,
        "Important caveat",
        "当前候选池尚未人工大规模审核，因此论文中应区分 formal graph 和 candidate pool。正式图谱用于稳定推荐，候选池用于持续扩展与人工验证。",
    )

    paragraph(doc, "9. Preliminary Evaluation Plan", "Heading 1")
    paragraph(
        doc,
        "Short Paper 需要至少有一个小而完整的评估。建议设计 8–12 个数字人文课程项目题目，对比 direct LLM prompting 与 DH-TechNavigator。评估重点不应只看答案是否好看，而要看路线文档是否完整、可解释、可追溯、易修改。",
    )
    make_table(
        doc,
        ["Evaluation dimension", "Measurement", "Expected evidence"],
        [
            ["Route completeness", "1–5 分：是否包含材料、方法、工具、步骤、风险和成果", "系统输出更完整"],
            ["Tool relevance", "1–5 分：工具是否匹配数据类型和任务", "图谱路径比裸 LLM 更稳定"],
            ["Explainability", "1–5 分：是否说明为什么推荐", "evidence_chain 支撑解释"],
            ["Traceability", "1–5 分：是否能追溯到文献或案例", "文献片段、案例链接、参考文献"],
            ["Revision effort", "学生修改所需时间", "系统文档减少初稿修改成本"],
            ["LLM calls / token usage", "平均调用次数与上下文长度", "检索优先和模板复用降低生成成本"],
        ],
        [1.5, 2.2, 1.6],
    )
    paragraph(doc, "Suggested test prompts", "Heading 2")
    for item in [
        "地方志历史人物知识图谱构建",
        "古籍 OCR 与文本分析",
        "红色文化资源可视化展示",
        "历史地图 GIS 展示",
        "非遗影像资源管理",
        "博物馆藏品元数据整理",
        "口述史资料数字化与主题分析",
        "文学作品人物关系网络分析",
    ]:
        bullet(doc, item)

    paragraph(doc, "10. Suggested Short Paper Logic", "Heading 1")
    make_table(
        doc,
        ["Section", "Core message", "Approx. length"],
        [
            ["Introduction", "学生需要把项目想法转化为技术路线文档；裸 LLM 不稳定且难追溯；提出 DH-TechNavigator", "0.6 page"],
            ["Related Work", "AI-powered document systems, RAG/grounded generation, trustworthy/sustainable AI, DH education", "0.6 page"],
            ["System Design", "文档模型、系统架构、技术路线、功能模块", "1.2 pages"],
            ["Trust and Sustainability", "来源、证据链、审核、模板回退、减少 LLM 调用", "0.5 page"],
            ["Preliminary Evaluation", "8–12 个项目题目；direct LLM vs system；评分与修改时间", "0.8 page"],
            ["Discussion", "知识库规模、中文场景、候选审核、未来扩展", "0.3 page"],
        ],
        [1.1, 3.0, 1.0],
    )

    paragraph(doc, "11. What Should Be Strengthened Before Submission", "Heading 1")
    bullet(doc, "补充工具库字段：功能、输入数据类型、输出形式、开源许可、是否需要编程、学习曲线、适用案例。")
    bullet(doc, "补充数据集/资源库条目：来源、格式、可访问性、适用场景，避免论文中只谈工具而缺少数据。")
    bullet(doc, "完成人工审核样本：至少审核一批高置信候选实体和关系，用于展示 human-in-the-loop 的实际效果。")
    bullet(doc, "保存推荐输出样例：为每个测试题目保存 direct LLM 和系统输出，便于评分。")
    bullet(doc, "记录 token/call 统计：证明 retrieval-first 和模板复用确实有助于可持续生成。")
    bullet(doc, "准备 4 张截图：需求输入、知识图谱/候选审核、推荐证据链、完整方案文档生成。")

    paragraph(doc, "12. Draft Contribution Statements", "Heading 1")
    note_box(
        doc,
        "Contribution 1",
        "We introduce a document-centered knowledge model that represents digital humanities project requirements, literature evidence, tools, methods, and route documents in a unified workflow.",
    )
    note_box(
        doc,
        "Contribution 2",
        "We design a knowledge-augmented generation pipeline that combines metadata quality control, hybrid knowledge extraction, graph reasoning, retrieval, and LLM-based document synthesis.",
    )
    note_box(
        doc,
        "Contribution 3",
        "We present a preliminary evaluation plan for digital humanities education, focusing on route completeness, tool relevance, explainability, traceability, revision effort, and generation cost.",
    )

    paragraph(doc, "13. Source Notes", "Heading 1")
    paragraph(
        doc,
        "The following sources were used to align this system brief with DocEng 2026 requirements and general ACM-style system-paper logic:",
    )
    p = doc.add_paragraph(style="List Bullet")
    p.add_run("DocEng 2026 Call for Papers: ")
    add_hyperlink(p, "https://doceng.org/doceng2026/cfp", "https://doceng.org/doceng2026/cfp")
    p = doc.add_paragraph(style="List Bullet")
    p.add_run("DocEng 2026 Submission Information: ")
    add_hyperlink(p, "https://doceng.org/doceng2026/submission", "https://doceng.org/doceng2026/submission")
    bullet(doc, "Lewis et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. Used as background for retrieval-grounded generation.")
    bullet(doc, "Schwartz et al. Green AI. Used as background for discussing sustainable AI and reduced computation.")

    doc.save(OUT)


if __name__ == "__main__":
    build()
    print(OUT)
