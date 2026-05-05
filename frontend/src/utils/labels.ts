export const DOC_TYPE_LABELS: Record<string, string> = {
  paper: '论文',
  project_report: '项目报告',
  course_material: '课程资料',
  tool_doc: '工具文档',
  book_chapter: '图书章节',
  case_study: '案例资料',
  other: '其他',
}

export const LANGUAGE_LABELS: Record<string, string> = {
  zh: '中文',
  en: '英文',
  mixed: '中英混合',
  unknown: '未知',
}

export const TASK_TYPE_LABELS: Record<string, string> = {
  parse_text: '文本提取',
  extract_metadata: '元数据抽取',
  chunking: '文本切片',
  embedding: '向量化',
  knowledge_extraction: '知识抽取',
}

export const ENTITY_TYPE_LABELS: Record<string, string> = {
  problem: '问题',
  scenario: '场景',
  theory: '理论',
  method: '方法',
  technology: '技术',
  tool: '工具',
  data_object: '对象',
  outcome: '成果',
}

export const RELATION_TYPE_LABELS: Record<string, string> = {
  occurs_in_scenario: '发生于场景',
  handles_object: '处理对象',
  solves_problem: '解决问题',
  applies_method: '适用方法',
  supports_method: '支撑方法',
  uses_technology: '使用技术',
  uses_tool: '使用工具',
  implemented_by: '由工具实现',
  analyzed_by: '可被分析',
  produces_outcome: '产出成果',
  supports_outcome: '支撑成果',
  compatible_with: '配套使用',
  related_problem: '相关问题',
  related_method: '相关方法',
  related_technology: '相关技术',
  related_tool: '相关工具',
}
