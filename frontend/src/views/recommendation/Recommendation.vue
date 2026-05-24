<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import {
  Alert, Button, Card, Collapse, CollapsePanel, Col, Form, FormItem, Input, InputNumber,
  List, ListItem, message, Row, Space, Spin, Tag, Typography,
} from 'ant-design-vue'
import { CopyOutlined, DownloadOutlined, SearchOutlined } from '@ant-design/icons-vue'
import { documentApi } from '@/api/document'
import { knowledgeApi } from '@/api/knowledge'
import type { DocumentStats } from '@/types/document'
import type {
  EvidenceCard,
  RecommendationEvidence,
  RecommendationResponse,
  SolutionReportResponse,
} from '@/types/knowledge'
import { ENTITY_TYPE_LABELS } from '@/utils/labels'

const loading = ref(false)
const reportLoading = ref(false)
const statsLoading = ref(false)
const result = ref<RecommendationResponse | null>(null)
const report = ref<SolutionReportResponse | null>(null)
const stats = ref<DocumentStats | null>(null)
const errorMessage = ref('')
const streamStatus = ref('')
const streamingMarkdown = ref('')
const supportActiveKey = ref<string[]>([])
const form = reactive({
  question: '',
  constraints: '',
  top_k: 3,
})

const CHINESE_PLAN_LABELS = ['一', '二', '三', '四', '五', '六', '七', '八', '九', '十']
const planLabel = (index: number, name: string) => `方案${CHINESE_PLAN_LABELS[index] || index + 1}：${name}`

const parsedCount = computed(() => stats.value?.parsed || 0)
const hasParsedDocuments = computed(() => parsedCount.value > 0)
const hasResultView = computed(() => Boolean(report.value || result.value))
const hasExportableContent = computed(() => Boolean(report.value?.markdown || result.value?.plans.length))
const formReady = computed(() => Boolean(form.question.trim()))
const questionLength = computed(() => form.question.trim().length)
const sideGraphSteps = computed(() => {
  if (report.value?.graph_reasoning?.length) {
    return report.value.graph_reasoning
  }
  const evidenceChain = result.value?.plans?.[0]?.evidence_chain || []
  return evidenceChain.map((step) => ({
    title: step.stage,
    detail: step.detail,
    items: step.items,
  }))
})
const sideGraphState = computed(() => {
  if (reportLoading.value && !sideGraphSteps.value.length) return 'loading'
  if (reportLoading.value) return 'streaming'
  if (sideGraphSteps.value.length) return 'done'
  if (form.question.trim()) return 'ready'
  return 'idle'
})
const sideGraphStatus = computed(() => {
  if (sideGraphState.value === 'loading') {
    return streamStatus.value || '正在解析需求并检索知识图谱...'
  }
  if (sideGraphState.value === 'streaming') {
    return streamStatus.value || '图谱推理已生成，正文正在流式输出...'
  }
  if (sideGraphState.value === 'done') {
    return '已形成图谱推理链，可对照右侧正文检查推荐依据。'
  }
  if (sideGraphState.value === 'ready') {
    return '点击生成后，这里会同步显示需求命中、图谱路径和证据链。'
  }
  return '先填写研究任务，这里会一直显示图谱推理状态。'
})
const reportBlocks = computed(() => {
  if (!report.value?.markdown) {
    return []
  }
  return report.value.markdown
    .replace(/\s+(\d+\.\s)/g, '\n$1')
    .split(/\n{2,}/)
    .map((block) => block.trim())
    .filter(Boolean)
    .map((block) => {
      if (block.startsWith('# ')) {
        return { type: 'title', text: block.replace(/^#\s+/, '') }
      }
      if (block.startsWith('## ')) {
        const sectionTitle = block.replace(/^##\s+/, '')
        return {
          type: 'section',
          text: sectionTitle === '实施步骤' ? '通用实施步骤' : sectionTitle,
        }
      }
      return { type: 'paragraph', text: block }
    })
})

const generationStep = computed(() => (
  report.value?.agent_steps?.find((step) => step.name === '方案生成')
))

const usesExternalModel = computed(() => (
  Boolean(generationStep.value?.detail.includes('外接模型'))
  && !generationStep.value?.detail.includes('调用失败')
  && !generationStep.value?.detail.includes('未配置')
))

const qualityColor = (status: string) => {
  if (status === 'pass') return 'green'
  if (status === 'warn') return 'orange'
  if (status === 'fail') return 'red'
  if (status === 'running') return 'blue'
  return 'default'
}

const qualityText = (status: string) => {
  if (status === 'pass') return '通过'
  if (status === 'warn') return '需注意'
  if (status === 'fail') return '不足'
  if (status === 'running') return '生成中'
  return status
}

const evidenceRoleColor = (role: EvidenceCard['role']) => {
  const colors: Record<string, string> = {
    method: 'purple',
    tool: 'geekblue',
    data: 'cyan',
    risk: 'orange',
    case: 'blue',
    evidence: 'green',
  }
  return colors[role] || 'default'
}

const evidenceOverview = computed(() => {
  if (!report.value) {
    return []
  }
  const docs = report.value.evidence_documents || []
  const cards = report.value.evidence_cards || []
  const checks = report.value.quality_checks || []
  return [
    { label: '本地文献', value: docs.length, color: 'blue' },
    { label: '证据卡片', value: cards.length, color: 'green' },
    { label: '线上案例', value: report.value.online_cases?.length || 0, color: 'geekblue' },
    { label: '可信通过', value: checks.filter((item) => item.status === 'pass').length, color: 'green' },
  ]
})

const compactEvidenceCards = computed(() => (
  (report.value?.evidence_cards || []).slice(0, 4)
))

const reportEvidenceDocs = computed(() => (
  docsWithEvidenceTexts(report.value?.evidence_documents || []).slice(0, 4)
))

const trustCounts = computed(() => {
  const docs = report.value?.evidence_documents || []
  const checks = report.value?.quality_checks || []
  return {
    documents: docs.length,
    snippets: docs.reduce((count, doc) => count + (doc.evidence_texts?.length || 0), 0),
    evidenceCards: report.value?.evidence_cards?.length || 0,
    cases: report.value?.online_cases?.length || 0,
    reasoningSteps: report.value?.graph_reasoning?.length || 0,
    passedChecks: checks.filter((item) => item.status === 'pass').length,
    warnedChecks: checks.filter((item) => item.status === 'warn').length,
    failedChecks: checks.filter((item) => item.status === 'fail').length,
  }
})

const trustVerdict = computed(() => {
  const counts = trustCounts.value
  if (counts.failedChecks > 0 || (!counts.documents && !counts.cases)) {
    return {
      title: '证据偏弱，需要补充材料',
      detail: '当前方案可以作为思路参考，但不建议直接写入论文或课程报告，需要继续补充本地文献、案例或原文片段。',
      color: 'orange',
    }
  }
  if ((counts.evidenceCards >= 2 || counts.snippets >= 2) && counts.reasoningSteps >= 3) {
    return {
      title: '依据较充分，可以作为方案初稿',
      detail: '推荐结果同时使用了压缩证据卡片、知识图谱路径和案例参照，适合先用于课程方案或论文实验样例，再由人工审核。',
      color: 'green',
    }
  }
  return {
    title: '有依据，但还要人工确认',
    detail: '系统找到了文献或案例支撑，但直接原文片段还不够多，建议重点检查工具是否可用、关系解释是否成立。',
    color: 'blue',
  }
})

const trustItems = computed(() => {
  const counts = trustCounts.value
  return [
    {
      label: '直接文献',
      value: `${counts.documents} 篇`,
      detail: '来自已入库并解析的本地文献。',
      color: 'blue',
      target: 'local-evidence',
    },
    {
      label: '证据卡片',
      value: `${counts.evidenceCards} 张`,
      detail: 'RAG 片段压缩后的关键依据摘要。',
      color: 'green',
      target: 'evidence-cards',
    },
    {
      label: '图谱推理',
      value: `${counts.reasoningSteps} 步`,
      detail: '展示需求如何连接到方法、技术和工具。',
      color: 'purple',
      target: 'graph-reasoning',
    },
    {
      label: '案例参照',
      value: `${counts.cases} 个`,
      detail: '用于补充真实数字人文项目做法。',
      color: 'geekblue',
      target: 'online-cases',
    },
    {
      label: '可信度检查',
      value: `${counts.passedChecks} 项通过`,
      detail: counts.warnedChecks ? `${counts.warnedChecks} 项需要注意。` : '未发现明显风险项。',
      color: counts.failedChecks ? 'red' : counts.warnedChecks ? 'orange' : 'green',
      target: 'trust-checks',
    },
  ]
})

const showTrustSummary = computed(() => {
  const counts = trustCounts.value
  return Boolean(
    counts.documents
    || counts.snippets
    || counts.evidenceCards
    || counts.cases
    || counts.reasoningSteps
    || counts.passedChecks
    || counts.warnedChecks
    || counts.failedChecks
  )
})

const answerLead = computed(() => {
  if (!report.value) {
    return ''
  }
  const route = report.value.structured_route
  if (route?.tool_combinations?.length) {
    return '系统已经生成完整方案。你可以先阅读下方正文中的方案一、方案二等工具链建议，再按需展开依据和图谱推理。'
  }
  if (route?.recommended_tools?.length) {
    return '系统已经匹配到一组方法和工具。你可以先阅读完整方案正文，再根据项目难度、学习成本和证据来源选择实施路线。'
  }
  return report.value.summary
})

const currentMarkdown = computed(() => {
  if (report.value?.markdown) {
    return report.value.markdown.trim()
  }
  if (!result.value) {
    return ''
  }

  const lines = [
    '# 数字人文工具选型推荐路径摘要',
    '',
    `## 研究任务`,
    '',
    form.question.trim() || '未填写',
    '',
    `## 限制条件`,
    '',
    form.constraints.trim() || '未填写',
    '',
    `## 命中的需求实体`,
    '',
  ]

  if (result.value.parsed_entities.length) {
    result.value.parsed_entities.forEach((entity) => {
      lines.push(`- ${ENTITY_TYPE_LABELS[entity.entity_type] || entity.entity_type}：${entity.name}`)
    })
  } else {
    lines.push('- 未命中词表实体，系统按知识库高频方法推荐。')
  }

  lines.push('', `## 推荐路径`, '')
  if (!result.value.plans.length) {
    lines.push('暂无可用方案。')
  }

  result.value.plans.forEach((plan, index) => {
    lines.push(`### ${planLabel(index, plan.method.name)}`)
    lines.push('')
    lines.push(`- 得分：${plan.score}`)
    lines.push(`- 完整度：${Math.round((plan.completeness || 0) * 100)}%`)
    lines.push(`- 路径链条：${plan.path?.length ? plan.path.join(' -> ') : '暂无'}`)
    lines.push(`- 推荐技术：${plan.technologies.length ? plan.technologies.map((item) => item.name).join('、') : '暂无'}`)
    lines.push(`- 推荐工具：${plan.tools.length ? plan.tools.map((item) => item.name).join('、') : '暂无'}`)
    lines.push(`- 推荐理由：${plan.reasons.length ? plan.reasons.join('；') : '暂无'}`)
    lines.push(`- 约束匹配：${plan.constraint_matches?.length ? plan.constraint_matches.join('；') : '暂无'}`)
    if (plan.evidence_chain?.length) {
      lines.push('- 证据链：')
      plan.evidence_chain.forEach((step) => {
        lines.push(`  - ${step.stage}：${step.detail}`)
        step.items.slice(0, 3).forEach((item) => lines.push(`    - ${item}`))
      })
    }
    lines.push('')
    if (plan.evidence_documents.length) {
      lines.push('参考文献：')
      plan.evidence_documents.forEach((doc) => {
        const authors = doc.authors?.length ? `${doc.authors.join('，')}. ` : ''
        const year = doc.publication_year ? `, ${doc.publication_year}` : ''
        lines.push(`- ${authors}${doc.title}${year}`)
      })
      lines.push('')
    }
  })

  return lines.join('\n').trim()
})

const exportFilename = computed(() => {
  const title = report.value?.title || '数字人文工具选型推荐'
  const safeTitle = title.replace(/[\\/:*?"<>|]/g, '').replace(/\s+/g, '-').slice(0, 40)
  const date = new Date().toISOString().slice(0, 10)
  return `${safeTitle || 'recommendation'}-${date}.md`
})

const escapeHtml = (text: string) => text.replace(/[&<>"']/g, (char) => {
  const map: Record<string, string> = {
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;',
  }
  return map[char]
})

const renderInlineMarkdown = (text: string) => {
  const pattern = /\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g
  let html = ''
  let lastIndex = 0
  let match: RegExpExecArray | null
  const renderText = (value: string) => (
    escapeHtml(value)
      .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
      .replace(/__([^_]+)__/g, '<strong>$1</strong>')
  )

  while ((match = pattern.exec(text)) !== null) {
    html += renderText(text.slice(lastIndex, match.index))
    html += `<a href="${escapeHtml(match[2])}" target="_blank" rel="noopener noreferrer">${renderText(match[1])}</a>`
    lastIndex = match.index + match[0].length
  }

  html += renderText(text.slice(lastIndex))
  return html
}

const hasEvidenceTexts = (docs: RecommendationEvidence[]) => (
  docs.some((doc) => Boolean(doc.evidence_texts?.length))
)

const docsWithEvidenceTexts = (docs: RecommendationEvidence[]) => (
  docs.filter((doc) => Boolean(doc.evidence_texts?.length))
)

const openSupportPanel = (target?: string) => {
  supportActiveKey.value = ['support']
  if (!target) return
  window.requestAnimationFrame(() => {
    document.getElementById(target)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  })
}

const copyMarkdown = async () => {
  if (!currentMarkdown.value) {
    message.warning('还没有可复制的推荐内容')
    return
  }
  try {
    await navigator.clipboard.writeText(currentMarkdown.value)
    message.success('已复制完整方案')
  } catch {
    message.error('复制失败，可以改用下载 Markdown')
  }
}

const downloadMarkdown = () => {
  if (!currentMarkdown.value) {
    message.warning('还没有可下载的推荐内容')
    return
  }
  const blob = new Blob([currentMarkdown.value], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = exportFilename.value
  anchor.click()
  URL.revokeObjectURL(url)
  message.success('Markdown 已下载')
}

const fetchStats = async () => {
  statsLoading.value = true
  try {
    const res = await documentApi.stats()
    stats.value = res.data
  } finally {
    statsLoading.value = false
  }
}

const submit = async () => {
  errorMessage.value = ''
  if (!form.question.trim()) {
    message.warning('请先填写研究任务')
    return
  }
  report.value = null
  loading.value = true
  try {
    const res = await knowledgeApi.recommend({
      question: form.question,
      constraints: form.constraints,
      top_k: form.top_k,
    })
    result.value = res.data
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '生成推荐失败，请稍后重试。'
  } finally {
    loading.value = false
  }
}

const generateReport = async () => {
  errorMessage.value = ''
  if (!form.question.trim()) {
    message.warning('请先填写研究任务')
    return
  }
  result.value = null
  report.value = null
  streamStatus.value = '正在准备流式生成...'
  streamingMarkdown.value = ''
  reportLoading.value = true
  try {
    await knowledgeApi.solutionReportStream(
      {
        question: form.question,
        constraints: form.constraints,
        top_k: form.top_k,
        max_plans: Math.min(form.top_k, 10),
        audience: '数字人文课程或项目实践',
      },
      {
        onStatus: (event) => {
          streamStatus.value = event.detail || event.step
        },
        onMeta: (event) => {
          streamingMarkdown.value = ''
          report.value = event.report
        },
        onChunk: (event) => {
          streamingMarkdown.value += event.text
          if (report.value) {
            report.value = { ...report.value, markdown: streamingMarkdown.value }
          }
        },
        onDone: (event) => {
          streamingMarkdown.value = event.report.markdown
          report.value = event.report
          streamStatus.value = '完整方案已生成'
        },
      },
    )
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '生成完整方案失败，请稍后重试。'
  } finally {
    reportLoading.value = false
  }
}

onMounted(fetchStats)
</script>

<template>
  <div>
    <Row :gutter="[16, 16]">
      <Col :xs="24" :lg="8">
        <Card title="生成技术路线" :bordered="false">
          <Form layout="vertical">
            <FormItem label="研究任务" required>
              <Input.TextArea
                v-model:value="form.question"
                :rows="5"
                placeholder="请描述你想完成的数字人文项目，例如：我想分析地方志中的人物关系，并生成关系网络图"
              />
              <div class="field-hint">
                写清楚研究对象、材料类型和想要的成果形式，推荐会更稳。
                <span>{{ questionLength }}/1000</span>
              </div>
            </FormItem>
            <FormItem label="限制条件">
              <Input.TextArea
                v-model:value="form.constraints"
                :rows="4"
                placeholder="可选，例如：优先开源、少代码、适合课程项目、需要保留文献依据"
              />
            </FormItem>
            <FormItem label="候选方案数量">
              <InputNumber v-model:value="form.top_k" :min="1" :max="5" style="width:100%" />
            </FormItem>
            <Button
              type="primary"
              html-type="button"
              :loading="reportLoading"
              :disabled="!formReady"
              block
              @click="generateReport"
            >
              <SearchOutlined /> 生成选型方案
            </Button>
            <Button
              style="margin-top:10px"
              html-type="button"
              :loading="loading"
              :disabled="!formReady"
              block
              @click="submit"
            >
              只看图谱路径
            </Button>
          </Form>
        </Card>
        <Card
          id="graph-reasoning"
          title="基于图谱的推理过程"
          :bordered="false"
          class="side-graph-card"
        >
          <div class="side-graph-status" :class="`side-graph-status--${sideGraphState}`">
            <span class="side-graph-dot" />
            <span>{{ sideGraphStatus }}</span>
          </div>
          <div v-if="sideGraphSteps.length" class="graph-reasoning side-graph-reasoning">
            <div
              v-for="(step, index) in sideGraphSteps"
              :key="step.title"
              class="graph-reasoning-step"
              :class="{ 'graph-reasoning-step--streaming': reportLoading && index === sideGraphSteps.length - 1 }"
            >
              <div class="graph-reasoning-index">{{ index + 1 }}</div>
              <div class="graph-reasoning-content">
                <div class="graph-reasoning-step-title">{{ step.title.replace(/^\d+\.\s*/, '') }}</div>
                <div class="graph-reasoning-detail">{{ step.detail }}</div>
                <ul v-if="step.items.length" class="graph-reasoning-items">
                  <li v-for="item in step.items" :key="item">{{ item }}</li>
                </ul>
              </div>
            </div>
          </div>
          <div v-else class="side-graph-empty">
            <div class="side-graph-empty-line" />
            <div class="side-graph-empty-line side-graph-empty-line--short" />
            <div class="side-graph-empty-line" />
            <p>生成开始后，系统会先显示图谱检索路径，再同步更新右侧方案正文。</p>
          </div>
        </Card>
      </Col>

      <Col :xs="24" :lg="16">
        <Spin :spinning="loading || (reportLoading && !report)">
          <Alert
            v-if="errorMessage"
            type="error"
            show-icon
            :message="errorMessage"
            style="margin-bottom:16px"
          />

          <Alert
            v-if="reportLoading && streamStatus"
            type="info"
            show-icon
            :message="streamStatus"
            description="系统正在组合需求解析、图谱路径、RAG 证据和案例资料。"
            style="margin-bottom:16px"
          />

          <Card
            v-if="!hasResultView && !loading && !reportLoading"
            :bordered="false"
            class="start-card"
          >
            <div class="start-card-kicker">开始生成前</div>
            <h2>先描述你的项目，系统会生成可比较的工具链方案</h2>
            <p>
              结果会优先展示候选方案。文献证据、图谱推理和可信度检查会放在下方折叠区，避免一开始信息过载。
            </p>
            <div class="start-status-row">
              <div class="start-status-item">
                <span>本地文献</span>
                <strong>{{ statsLoading ? '读取中' : `${parsedCount} 篇已解析` }}</strong>
              </div>
              <div class="start-status-item">
                <span>生成方式</span>
                <strong>图谱 / RAG / 模型</strong>
              </div>
              <div class="start-status-item">
                <span>输出内容</span>
                <strong>方案 + 依据</strong>
              </div>
            </div>
            <Alert
              v-if="!hasParsedDocuments && !statsLoading"
              type="warning"
              show-icon
              message="当前缺少已解析文献"
              description="仍可生成通用路线，但推荐可信度会下降。建议先上传并解析文献。"
              style="margin-top:14px"
            />
          </Card>

          <Card v-if="hasExportableContent" :bordered="false" style="margin-bottom:16px">
            <div class="export-bar">
              <div>
                <div class="export-title">推荐结果导出</div>
                <div class="export-subtitle">复制或下载后，可以直接放进论文、汇报材料或项目方案里继续修改。</div>
              </div>
              <Space>
                <Button @click="copyMarkdown"><CopyOutlined />复制完整方案</Button>
                <Button type="primary" @click="downloadMarkdown"><DownloadOutlined />下载 Markdown</Button>
              </Space>
            </div>
          </Card>

          <Card v-if="report" :title="report.title" :bordered="false" style="margin-bottom:16px">
            <div class="generation-mode">
              <Tag :color="usesExternalModel ? 'green' : 'default'">
                {{ usesExternalModel ? '外接模型 + 图谱/RAG 生成' : '本地图谱/RAG 模板生成' }}
              </Tag>
              <span>{{ generationStep?.detail }}</span>
            </div>
            <div class="answer-first">
              <div class="answer-first-label">结果概览</div>
              <p>{{ answerLead }}</p>
              <div v-if="showTrustSummary" class="trust-summary">
                <div class="trust-verdict">
                  <div>
                    <Tag :color="trustVerdict.color">依据与可信度</Tag>
                    <strong>{{ trustVerdict.title }}</strong>
                  </div>
                  <Button size="small" type="link" @click="openSupportPanel()">查看完整依据</Button>
                </div>
                <p class="trust-verdict-text">{{ trustVerdict.detail }}</p>
                <div class="trust-pill-row">
                  <button
                    v-for="item in trustItems"
                    :key="item.label"
                    class="trust-pill"
                    type="button"
                    @click="openSupportPanel(item.target)"
                  >
                    <span>{{ item.label }}</span>
                    <strong>{{ item.value }}</strong>
                  </button>
                </div>
              </div>
            </div>
            <div v-if="compactEvidenceCards.length" id="evidence-cards" class="evidence-card-panel">
              <div class="evidence-card-panel-head">
                <span>推荐依据</span>
                <small>先展示压缩后的关键依据，完整原文可在下方依据区核查</small>
              </div>
              <div class="evidence-card-grid">
                <div
                  v-for="card in compactEvidenceCards"
                  :key="`${card.source_label}-${card.source_title}-${card.role}`"
                  class="evidence-card-item"
                >
                  <div class="evidence-card-top">
                    <Tag :color="evidenceRoleColor(card.role)">{{ card.role_label }}</Tag>
                    <span>{{ card.source_label }}</span>
                  </div>
                  <p>{{ card.summary }}</p>
                  <div class="evidence-card-source">
                    <a v-if="card.url" :href="card.url" target="_blank" rel="noopener noreferrer">
                      {{ card.source_title }}
                    </a>
                    <span v-else>{{ card.source_title }}</span>
                  </div>
                </div>
              </div>
            </div>
            <div class="solution-report-text">
              <div class="solution-report-text-head">
                <span>完整方案正文</span>
                <small>可复制或下载为 Markdown 后继续修改</small>
              </div>
              <div
                v-if="reportLoading && !report.markdown"
                class="stream-placeholder"
              >
                正在等待第一段方案正文...
              </div>
              <template v-for="(block, index) in reportBlocks" :key="index">
                <Typography.Title
                  v-if="block.type === 'title'"
                  :level="4"
                  class="solution-report-main-title"
                >
                  {{ block.text }}
                </Typography.Title>
                <Typography.Title
                  v-else-if="block.type === 'section'"
                  :level="5"
                  class="solution-report-section"
                >
                  {{ block.text }}
                </Typography.Title>
                <p
                  v-else
                  class="solution-report-paragraph"
                  v-html="renderInlineMarkdown(block.text)"
                />
              </template>
            </div>
            <Collapse v-model:activeKey="supportActiveKey" class="support-collapse" ghost>
              <CollapsePanel key="support" header="查看依据和可信度检查">
                <div v-if="evidenceOverview.length" class="evidence-overview">
                  <div
                    v-for="item in evidenceOverview"
                    :key="item.label"
                    class="evidence-overview-item"
                  >
                    <Tag :color="item.color">{{ item.label }}</Tag>
                    <strong>{{ item.value }}</strong>
                  </div>
                </div>
                <div class="support-detail-layout support-detail-layout--single">
                  <div class="support-detail-main">
                    <div v-if="report.quality_checks?.length" id="trust-checks" class="quality-checks">
                      <div class="quality-checks-title">可信度检查</div>
                      <div class="quality-check-grid">
                        <div
                          v-for="check in report.quality_checks"
                          :key="check.name"
                          class="quality-check-item"
                        >
                          <div class="quality-check-head">
                            <span>{{ check.name }}</span>
                            <Tag :color="qualityColor(check.status)">{{ qualityText(check.status) }}</Tag>
                          </div>
                          <p>{{ check.detail }}</p>
                        </div>
                      </div>
                    </div>
                    <div v-if="report.structured_route" id="structured-route" class="structured-route">
                      <div class="structured-route-title">结构化技术路线</div>
                      <p class="structured-route-goal">{{ report.structured_route.project_goal }}</p>
                      <Row :gutter="[12, 12]">
                        <Col :xs="24" :md="12">
                          <div class="route-block">
                            <div class="route-block-title">数据与任务</div>
                            <div class="route-tags">
                              <Tag v-for="item in report.structured_route.data_materials" :key="`data-${item}`" color="blue">{{ item }}</Tag>
                              <Tag v-for="item in report.structured_route.core_tasks" :key="`task-${item}`" color="cyan">{{ item }}</Tag>
                            </div>
                          </div>
                        </Col>
                        <Col :xs="24" :md="12">
                          <div class="route-block">
                            <div class="route-block-title">方法与工具</div>
                            <div class="route-tags">
                              <Tag v-for="item in report.structured_route.recommended_methods" :key="`method-${item}`" color="purple">{{ item }}</Tag>
                              <Tag v-for="item in report.structured_route.recommended_tools" :key="`tool-${item}`" color="geekblue">{{ item }}</Tag>
                            </div>
                          </div>
                        </Col>
                      </Row>
                      <div v-if="report.structured_route.tool_combinations?.length" class="route-block route-toolchains">
                        <div class="route-block-title">工具链组合</div>
                        <ol>
                          <li
                            v-for="chain in report.structured_route.tool_combinations"
                            :key="chain"
                          >
                            {{ chain }}
                          </li>
                        </ol>
                      </div>
                      <div class="route-block route-workflow">
                        <div class="route-block-title">通用执行步骤</div>
                        <p class="route-block-note">这些步骤适用于所有候选方案，真正执行时把工具替换为你选中的方案工具链。</p>
                        <ol>
                          <li v-for="step in report.structured_route.workflow_steps" :key="step">{{ step }}</li>
                        </ol>
                      </div>
                      <Row :gutter="[12, 12]">
                        <Col :xs="24" :md="12">
                          <div class="route-block">
                            <div class="route-block-title">预期成果</div>
                            <ul>
                              <li v-for="item in report.structured_route.expected_outputs" :key="item">{{ item }}</li>
                            </ul>
                          </div>
                        </Col>
                        <Col :xs="24" :md="12">
                          <div class="route-block">
                            <div class="route-block-title">风险与替代</div>
                            <ul>
                              <li v-for="item in report.structured_route.risks" :key="`risk-${item}`">{{ item }}</li>
                              <li v-for="item in report.structured_route.alternatives" :key="`alt-${item}`">{{ item }}</li>
                            </ul>
                          </div>
                        </Col>
                      </Row>
                      <div v-if="report.structured_route.evidence_links.length" class="route-evidence-links">
                        <span>依据来源</span>
                        <Space wrap>
                          <Tag
                            v-for="link in report.structured_route.evidence_links"
                            :key="`${link.label}-${link.title}`"
                            color="green"
                            class="route-source-tag"
                          >
                            <a v-if="link.url" :href="link.url" target="_blank" rel="noopener noreferrer">
                              <span>{{ link.label }}</span>{{ link.title }}
                            </a>
                            <template v-else><span>{{ link.label }}</span>{{ link.title }}</template>
                          </Tag>
                        </Space>
                      </div>
                    </div>
                    <div v-if="reportEvidenceDocs.length" id="local-evidence" class="report-evidence">
                      <div class="report-evidence-title">本地文献证据</div>
                      <div class="report-evidence-list">
                        <div
                          v-for="doc in reportEvidenceDocs"
                          :key="doc.document_id"
                          class="report-evidence-item"
                        >
                          <strong>{{ doc.title }}</strong>
                          <p>{{ doc.evidence_texts[0] }}</p>
                        </div>
                      </div>
                    </div>
                    <div v-if="report.online_cases.length" id="online-cases" style="margin-bottom:12px">
                      <span style="color:#8c8c8c;margin-right:8px">可参考案例</span>
                      <Space wrap>
                        <Tag v-for="caseItem in report.online_cases" :key="caseItem.id" color="blue">
                          <a :href="caseItem.url" target="_blank" rel="noopener noreferrer">{{ caseItem.title }}</a>
                        </Tag>
                      </Space>
                    </div>
                  </div>
                </div>
              </CollapsePanel>
            </Collapse>
          </Card>

          <template v-if="result">
            <Card :title="`方案路径摘要（${result.plans.length} 个方案）`" :bordered="false" style="margin-bottom:16px">
              <div style="margin-bottom:10px;color:#8c8c8c">识别到的需求实体</div>
              <Space wrap>
                <Tag v-for="entity in result.parsed_entities" :key="entity.id" color="blue">
                  {{ ENTITY_TYPE_LABELS[entity.entity_type] || entity.entity_type }}：{{ entity.name }}
                </Tag>
                <span v-if="!result.parsed_entities.length" style="color:#8c8c8c">未命中词表实体，将按知识库高频方法推荐。</span>
              </Space>
            </Card>

            <Alert
              v-if="!result.plans.length"
              type="warning"
              show-icon
              message="没有生成可用方案"
              description="可以换一种研究任务描述，或检查知识图谱里是否已有对应的方法、技术和工具实体。"
              style="margin-bottom:16px"
            />
          </template>

          <List v-if="result" :data-source="result.plans" item-layout="vertical">
            <template #renderItem="{ item, index }">
              <ListItem>
                <Card :bordered="false">
                  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
                    <Typography.Title :level="5" style="margin:0">
                      {{ planLabel(index, item.method.name) }}
                    </Typography.Title>
                    <Space>
                      <Tag color="purple">得分 {{ item.score }}</Tag>
                      <Tag color="cyan">完整度 {{ Math.round((item.completeness || 0) * 100) }}%</Tag>
                      <Tag color="orange">中心性 {{ item.centrality || 0 }}</Tag>
                    </Space>
                  </div>

                  <div style="margin-bottom:10px">
                    <span style="color:#8c8c8c;margin-right:8px">路径链条</span>
                    <Space wrap>
                      <Tag v-for="node in item.path" :key="node" color="purple">{{ node }}</Tag>
                      <span v-if="!item.path?.length">-</span>
                    </Space>
                  </div>

                  <div style="margin-bottom:10px">
                    <span style="color:#8c8c8c;margin-right:8px">推荐技术</span>
                    <Space wrap>
                      <Tag v-for="tech in item.technologies" :key="tech.id" color="green">{{ tech.name }}</Tag>
                      <span v-if="!item.technologies.length">-</span>
                    </Space>
                  </div>

                  <div style="margin-bottom:10px">
                    <span style="color:#8c8c8c;margin-right:8px">推荐工具</span>
                    <Space wrap>
                      <Tag v-for="tool in item.tools" :key="tool.id" color="geekblue">{{ tool.name }}</Tag>
                      <span v-if="!item.tools.length">-</span>
                    </Space>
                  </div>

                  <div style="margin-bottom:10px">
                    <span style="color:#8c8c8c;margin-right:8px">推荐理由</span>
                    <Space wrap>
                      <Tag v-for="reason in item.reasons" :key="reason">{{ reason }}</Tag>
                    </Space>
                  </div>

                  <div style="margin-bottom:10px">
                    <span style="color:#8c8c8c;margin-right:8px">约束匹配</span>
                    <Space wrap>
                      <Tag v-for="match in item.constraint_matches" :key="match" color="gold">{{ match }}</Tag>
                      <span v-if="!item.constraint_matches?.length">-</span>
                    </Space>
                  </div>

                  <div style="margin-bottom:10px">
                    <span style="color:#8c8c8c;margin-right:8px">工具链</span>
                    <Space direction="vertical" size="small">
                      <Tag v-for="chain in item.toolchain" :key="chain" color="volcano">{{ chain }}</Tag>
                      <span v-if="!item.toolchain?.length">-</span>
                    </Space>
                  </div>

                  <div v-if="item.evidence_chain?.length" class="plan-evidence-chain">
                    <div class="plan-evidence-chain-title">推荐证据链</div>
                    <div
                      v-for="step in item.evidence_chain"
                      :key="step.stage"
                      class="plan-evidence-step"
                    >
                      <Tag color="blue">{{ step.stage }}</Tag>
                      <div class="plan-evidence-detail">{{ step.detail }}</div>
                      <ul v-if="step.items.length">
                        <li v-for="entry in step.items.slice(0, 4)" :key="entry">{{ entry }}</li>
                      </ul>
                    </div>
                  </div>

                  <div>
                    <span style="color:#8c8c8c;margin-right:8px">参考文献</span>
                    <Space wrap>
                      <Tag v-for="doc in item.evidence_documents" :key="doc.document_id">{{ doc.title }}</Tag>
                      <span v-if="!item.evidence_documents.length">暂无直接文献</span>
                    </Space>
                  </div>

                  <div v-if="hasEvidenceTexts(item.evidence_documents)" style="margin-top:10px">
                    <span style="color:#8c8c8c;margin-right:8px">证据片段</span>
                    <div class="evidence-snippets">
                      <div
                        v-for="doc in docsWithEvidenceTexts(item.evidence_documents)"
                        :key="doc.document_id"
                        class="evidence-snippet"
                      >
                        <strong>{{ doc.title }}</strong>
                        <p>{{ doc.evidence_texts[0] }}</p>
                      </div>
                    </div>
                  </div>
                </Card>
              </ListItem>
            </template>
          </List>
        </Spin>
      </Col>
    </Row>
  </div>
</template>

<style scoped>
.side-graph-card {
  margin-top: 16px;
  position: sticky;
  top: 16px;
}

.side-graph-status {
  align-items: flex-start;
  background: #f8fbff;
  border: 1px solid #e4edf8;
  border-radius: 6px;
  color: #607184;
  display: flex;
  font-size: 13px;
  gap: 8px;
  line-height: 1.7;
  margin: -2px 0 12px;
  padding: 9px 10px;
}

.side-graph-dot {
  background: #94a3b8;
  border-radius: 50%;
  flex: 0 0 auto;
  height: 8px;
  margin-top: 7px;
  width: 8px;
}

.side-graph-status--loading .side-graph-dot,
.side-graph-status--streaming .side-graph-dot {
  animation: graphPulse 1.2s ease-in-out infinite;
  background: #1677ff;
  box-shadow: 0 0 0 4px rgba(22, 119, 255, 0.12);
}

.side-graph-status--done .side-graph-dot {
  background: #16a34a;
}

.side-graph-empty {
  background: #fbfcff;
  border: 1px dashed #d9e8f7;
  border-radius: 6px;
  padding: 14px;
}

.side-graph-empty-line {
  background: linear-gradient(90deg, #eef4fb 0%, #f8fbff 48%, #eef4fb 100%);
  background-size: 200% 100%;
  border-radius: 999px;
  height: 9px;
  margin-bottom: 10px;
}

.side-graph-status--loading ~ .side-graph-empty .side-graph-empty-line {
  animation: graphShimmer 1.3s linear infinite;
}

.side-graph-empty-line--short {
  width: 68%;
}

.side-graph-empty p {
  color: #607184;
  font-size: 13px;
  line-height: 1.7;
  margin: 8px 0 0;
}

.side-graph-reasoning {
  margin-bottom: 0;
}

.field-hint {
  align-items: center;
  color: #7b8da1;
  display: flex;
  font-size: 12px;
  justify-content: space-between;
  line-height: 1.6;
  margin-top: 6px;
}

.field-hint span {
  color: #9aa8b7;
  flex: 0 0 auto;
  margin-left: 10px;
}

.solution-report-text {
  background: #fff;
  border: 1px solid #f0f0f0;
  border-radius: 6px;
  min-height: 160px;
  padding: 18px 20px;
}

.solution-report-text-head {
  align-items: baseline;
  border-bottom: 1px solid #edf2f7;
  display: flex;
  gap: 10px;
  justify-content: space-between;
  margin: -2px 0 14px;
  padding-bottom: 10px;
}

.solution-report-text-head span {
  color: #111827;
  font-weight: 700;
}

.solution-report-text-head small {
  color: #7b8da1;
}

.start-card {
  border: 1px solid #e4edf8;
}

.start-card-kicker {
  color: #1677ff;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0;
  margin-bottom: 8px;
}

.start-card h2 {
  color: #111827;
  font-size: 22px;
  line-height: 1.4;
  margin: 0 0 8px;
}

.start-card p {
  color: #4b5f73;
  line-height: 1.8;
  margin: 0;
}

.start-status-row {
  display: grid;
  gap: 10px;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin-top: 16px;
}

.start-status-item {
  background: #f8fbff;
  border: 1px solid #e4edf8;
  border-radius: 6px;
  padding: 12px 14px;
}

.start-status-item span {
  color: #607184;
  display: block;
  font-size: 12px;
  margin-bottom: 6px;
}

.start-status-item strong {
  color: #111827;
  font-size: 16px;
}

.answer-first {
  background: #f8fbff;
  border: 1px solid #dbeafe;
  border-radius: 6px;
  margin-bottom: 14px;
  padding: 16px 18px;
}

.answer-first-label {
  color: #1677ff;
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 6px;
}

.answer-first p {
  color: #1f2937;
  font-size: 16px;
  line-height: 1.8;
  margin: 0 0 10px;
}

.answer-first ol {
  color: #4b5f73;
  line-height: 1.8;
  margin: 0;
  padding-left: 20px;
}

.evidence-card-panel {
  background: #fff;
  border: 1px solid #e4edf8;
  border-radius: 6px;
  margin-bottom: 14px;
  padding: 14px 16px 16px;
}

.evidence-card-panel-head {
  align-items: baseline;
  border-bottom: 1px solid #edf2f7;
  display: flex;
  gap: 12px;
  justify-content: space-between;
  margin-bottom: 12px;
  padding-bottom: 10px;
}

.evidence-card-panel-head span {
  color: #111827;
  font-weight: 700;
}

.evidence-card-panel-head small {
  color: #7b8da1;
  line-height: 1.6;
}

.evidence-card-grid {
  display: grid;
  gap: 10px;
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.evidence-card-item {
  background: #f8fbff;
  border: 1px solid #e4edf8;
  border-radius: 6px;
  min-width: 0;
  padding: 12px;
}

.evidence-card-top {
  align-items: center;
  display: flex;
  gap: 8px;
  justify-content: space-between;
  margin-bottom: 8px;
}

.evidence-card-top span {
  color: #7b8da1;
  font-size: 12px;
}

.evidence-card-item p {
  color: #334155;
  font-size: 13px;
  line-height: 1.75;
  margin: 0 0 8px;
}

.evidence-card-source {
  color: #607184;
  font-size: 12px;
  line-height: 1.6;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.trust-summary {
  background: linear-gradient(180deg, #ffffff 0%, #f8fbff 100%);
  border: 1px solid #e4edf8;
  border-radius: 6px;
  margin: 12px 0 16px;
  padding: 12px 14px 14px;
}

.trust-verdict {
  align-items: center;
  display: flex;
  gap: 12px;
  justify-content: space-between;
}

.trust-verdict strong {
  color: #111827;
  display: inline-block;
  font-size: 14px;
  margin-left: 4px;
}

.trust-verdict-text {
  color: #4b5f73;
  font-size: 13px;
  line-height: 1.7;
  margin: 8px 0 10px;
}

.trust-pill-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.trust-pill {
  align-items: center;
  background: #fff;
  border: 1px solid #e4edf8;
  border-radius: 999px;
  cursor: pointer;
  display: inline-flex;
  gap: 6px;
  min-height: 32px;
  padding: 5px 10px;
  transition: border-color 0.2s, background 0.2s, color 0.2s;
}

.trust-pill:hover {
  background: #eef7ff;
  border-color: #1677ff;
}

.trust-pill span {
  color: #5f7185;
  font-size: 12px;
}

.trust-pill strong {
  color: #111827;
  font-size: 12px;
  font-weight: 600;
}

.support-collapse {
  background: #fff;
  border: 1px solid #edf2f7;
  border-radius: 6px;
  margin-top: 14px;
}

:deep(.support-collapse .ant-collapse-header) {
  color: #334155 !important;
  font-weight: 600;
  padding: 12px 16px !important;
}

:deep(.support-collapse .ant-collapse-content-box) {
  padding: 0 16px 16px !important;
}

.stream-placeholder {
  align-items: center;
  color: #8c8c8c;
  display: flex;
  font-size: 14px;
  min-height: 110px;
}

.export-bar {
  align-items: center;
  display: flex;
  gap: 16px;
  justify-content: space-between;
}

.export-title {
  color: #1f1f1f;
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 4px;
}

.export-subtitle {
  color: #8c8c8c;
  font-size: 13px;
  line-height: 1.6;
}

.support-detail-layout {
  align-items: start;
  display: grid;
  gap: 16px;
  grid-template-columns: minmax(260px, 0.85fr) minmax(0, 1.65fr);
}

.support-detail-layout--single {
  grid-template-columns: 1fr;
}

.support-detail-main {
  min-width: 0;
}

.graph-reasoning {
  background: #fbfcff;
  border: 1px solid #e8eefc;
  border-radius: 6px;
  margin-bottom: 16px;
  padding: 16px 18px;
}

.generation-mode {
  align-items: center;
  color: #607184;
  display: flex;
  font-size: 13px;
  gap: 8px;
  line-height: 1.6;
  margin-bottom: 14px;
}

.evidence-overview {
  display: grid;
  gap: 10px;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  margin-bottom: 16px;
}

.evidence-overview-item {
  align-items: center;
  background: #fbfcff;
  border: 1px solid #edf2f7;
  border-radius: 6px;
  display: flex;
  justify-content: space-between;
  min-height: 54px;
  padding: 10px 12px;
}

.evidence-overview-item strong {
  color: #111827;
  font-size: 22px;
  line-height: 1;
}

.quality-checks {
  background: #fff;
  border: 1px solid #edf2f7;
  border-radius: 6px;
  margin-bottom: 16px;
  padding: 14px 16px;
}

.quality-checks-title,
.structured-route-title {
  color: #1f1f1f;
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 12px;
}

.quality-check-grid {
  display: grid;
  gap: 10px;
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.quality-check-item {
  background: #fbfcff;
  border: 1px solid #eef3ff;
  border-radius: 6px;
  padding: 10px 12px;
}

.quality-check-head {
  align-items: center;
  display: flex;
  font-weight: 600;
  gap: 8px;
  justify-content: space-between;
  margin-bottom: 6px;
}

.quality-check-item p {
  color: #596b7c;
  font-size: 13px;
  line-height: 1.7;
  margin: 0;
}

.structured-route {
  background: #f8fbff;
  border: 1px solid #dbeafe;
  border-radius: 6px;
  margin-bottom: 16px;
  padding: 16px 18px;
}

.structured-route-goal {
  color: #334155;
  line-height: 1.8;
  margin: 0 0 12px;
}

.route-block {
  background: #fff;
  border: 1px solid #e7eef8;
  border-radius: 6px;
  min-height: 100%;
  padding: 12px 14px;
}

.route-block-title {
  color: #1f2937;
  font-weight: 600;
  margin-bottom: 8px;
}

.route-block-note {
  color: #607184;
  font-size: 13px;
  line-height: 1.7;
  margin: 0 0 8px;
}

.route-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.route-workflow {
  margin: 12px 0;
}

.route-toolchains {
  margin-top: 12px;
}

.route-block ol,
.route-block ul {
  color: #4b5f73;
  line-height: 1.8;
  margin: 0;
  padding-left: 20px;
}

.route-evidence-links {
  align-items: flex-start;
  color: #607184;
  display: flex;
  gap: 10px;
  line-height: 1.8;
  margin-top: 12px;
}

.route-source-tag {
  max-width: 100%;
  white-space: normal;
}

.route-source-tag span {
  color: #237804;
  font-weight: 600;
  margin-right: 4px;
}

.report-evidence {
  background: #fff;
  border: 1px solid #edf2f7;
  border-radius: 6px;
  margin-bottom: 16px;
  padding: 14px 16px;
}

.report-evidence-title {
  color: #1f1f1f;
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 12px;
}

.report-evidence-list {
  display: grid;
  gap: 10px;
}

.report-evidence-item {
  background: #fafcff;
  border-left: 3px solid #1677ff;
  padding: 10px 12px;
}

.report-evidence-item strong {
  color: #1f2937;
  display: block;
  margin-bottom: 5px;
}

.report-evidence-item p {
  color: #4b5f73;
  line-height: 1.7;
  margin: 0;
}

.graph-reasoning-title {
  color: #1f1f1f;
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 14px;
}

.graph-reasoning-step {
  display: grid;
  grid-template-columns: 28px 1fr;
  gap: 10px;
  margin-bottom: 14px;
}

.graph-reasoning-step--streaming .graph-reasoning-index {
  animation: graphPulse 1.2s ease-in-out infinite;
}

.graph-reasoning-step--streaming .graph-reasoning-content {
  background: linear-gradient(90deg, rgba(22, 119, 255, 0.06), rgba(22, 119, 255, 0));
  border-radius: 6px;
  padding: 6px 8px;
}

.graph-reasoning-step:last-child {
  margin-bottom: 0;
}

.graph-reasoning-index {
  align-items: center;
  background: #1677ff;
  border-radius: 50%;
  color: #fff;
  display: flex;
  font-size: 13px;
  font-weight: 600;
  height: 26px;
  justify-content: center;
  line-height: 26px;
  width: 26px;
}

.graph-reasoning-step-title {
  color: #262626;
  font-weight: 600;
  margin-bottom: 4px;
}

.graph-reasoning-detail {
  color: #595959;
  line-height: 1.7;
}

.graph-reasoning-items {
  color: #262626;
  line-height: 1.7;
  margin: 6px 0 0;
  padding-left: 18px;
}

@keyframes graphPulse {
  0%,
  100% {
    opacity: 0.55;
    transform: scale(1);
  }
  50% {
    opacity: 1;
    transform: scale(1.08);
  }
}

@keyframes graphShimmer {
  0% {
    background-position: 200% 0;
  }
  100% {
    background-position: -200% 0;
  }
}

.solution-report-main-title {
  margin: 0 0 16px !important;
}

.solution-report-section {
  margin: 20px 0 8px !important;
}

.solution-report-paragraph {
  color: #262626;
  font-size: 15px;
  line-height: 1.9;
  margin: 0 0 12px;
  white-space: pre-line;
}

.solution-report-paragraph :deep(strong) {
  color: #111827;
  font-weight: 600;
}

.evidence-snippets {
  display: grid;
  gap: 8px;
  margin-top: 8px;
}

.evidence-snippet {
  background: #fafafa;
  border: 1px solid #f0f0f0;
  border-radius: 6px;
  padding: 10px 12px;
}

.evidence-snippet strong {
  color: #262626;
  display: block;
  margin-bottom: 4px;
}

.evidence-snippet p {
  color: #595959;
  line-height: 1.7;
  margin: 0;
}

.plan-evidence-chain {
  background: #fbfcff;
  border: 1px solid #e8eefc;
  border-radius: 6px;
  margin: 12px 0;
  padding: 12px 14px;
}

.plan-evidence-chain-title {
  color: #262626;
  font-weight: 600;
  margin-bottom: 10px;
}

.plan-evidence-step {
  border-top: 1px solid #eef3ff;
  padding: 10px 0;
}

.plan-evidence-step:first-of-type {
  border-top: 0;
  padding-top: 0;
}

.plan-evidence-step ul {
  color: #595959;
  line-height: 1.7;
  margin: 8px 0 0;
  padding-left: 20px;
}

.plan-evidence-detail {
  color: #595959;
  line-height: 1.7;
  margin-top: 6px;
}

@media (max-width: 900px) {
	  .evidence-overview,
	  .evidence-card-grid,
	  .quality-check-grid,
	  .support-detail-layout,
	  .start-status-row {
    grid-template-columns: 1fr;
  }

  .side-graph-card {
    position: static;
  }

  .trust-verdict {
    align-items: flex-start;
    flex-direction: column;
  }

  .solution-report-text-head {
    align-items: flex-start;
    flex-direction: column;
  }

  .export-bar,
  .route-evidence-links {
    align-items: flex-start;
    flex-direction: column;
  }
}
</style>
