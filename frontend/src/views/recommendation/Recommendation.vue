<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import {
  Alert, Button, Card, Col, Form, FormItem, Input, InputNumber,
  List, ListItem, Row, Space, Spin, Tag, Typography,
} from 'ant-design-vue'
import { SearchOutlined } from '@ant-design/icons-vue'
import { documentApi } from '@/api/document'
import { knowledgeApi } from '@/api/knowledge'
import type { DocumentStats } from '@/types/document'
import type { RecommendationEvidence, RecommendationResponse, SolutionReportResponse } from '@/types/knowledge'
import { ENTITY_TYPE_LABELS } from '@/utils/labels'

const loading = ref(false)
const reportLoading = ref(false)
const statsLoading = ref(false)
const result = ref<RecommendationResponse | null>(null)
const report = ref<SolutionReportResponse | null>(null)
const stats = ref<DocumentStats | null>(null)
const errorMessage = ref('')
const form = reactive({
  question: '我想做历史人物关系研究，并把人物关系可视化',
  constraints: '优先开源，不希望写太多代码，学习曲线低',
  top_k: 5,
})

const parsedCount = computed(() => stats.value?.parsed || 0)
const hasParsedDocuments = computed(() => parsedCount.value > 0)
const reportBlocks = computed(() => {
  if (!report.value?.markdown) {
    return []
  }
  return report.value.markdown
    .split(/\n{2,}/)
    .map((block) => block.trim())
    .filter(Boolean)
    .map((block) => {
      if (block.startsWith('# ')) {
        return { type: 'title', text: block.replace(/^#\s+/, '') }
      }
      if (block.startsWith('## ')) {
        return { type: 'section', text: block.replace(/^##\s+/, '') }
      }
      return { type: 'paragraph', text: block }
    })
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

const renderInlineLinks = (text: string) => {
  const pattern = /\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g
  let html = ''
  let lastIndex = 0
  let match: RegExpExecArray | null

  while ((match = pattern.exec(text)) !== null) {
    html += escapeHtml(text.slice(lastIndex, match.index))
    html += `<a href="${escapeHtml(match[2])}" target="_blank" rel="noopener noreferrer">${escapeHtml(match[1])}</a>`
    lastIndex = match.index + match[0].length
  }

  html += escapeHtml(text.slice(lastIndex))
  return html
}

const hasEvidenceTexts = (docs: RecommendationEvidence[]) => (
  docs.some((doc) => Boolean(doc.evidence_texts?.length))
)

const docsWithEvidenceTexts = (docs: RecommendationEvidence[]) => (
  docs.filter((doc) => Boolean(doc.evidence_texts?.length))
)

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
  result.value = null
  reportLoading.value = true
  try {
    const res = await knowledgeApi.solutionReport({
      question: form.question,
      constraints: form.constraints,
      top_k: form.top_k,
      max_plans: Math.min(form.top_k, 3),
      audience: '数字人文课程或项目实践',
    })
    report.value = res.data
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
    <Row :gutter="16">
      <Col :span="9">
        <Card title="选型需求" :bordered="false">
          <Form layout="vertical">
            <FormItem label="研究任务">
              <Input.TextArea v-model:value="form.question" :rows="5" />
            </FormItem>
            <FormItem label="限制条件">
              <Input.TextArea v-model:value="form.constraints" :rows="4" />
            </FormItem>
            <FormItem label="推荐数量">
              <InputNumber v-model:value="form.top_k" :min="1" :max="20" style="width:100%" />
            </FormItem>
            <Button
              type="primary"
              html-type="button"
              :loading="reportLoading"
              block
              @click="generateReport"
            >
              <SearchOutlined /> 生成完整方案
            </Button>
            <Button
              style="margin-top:10px"
              html-type="button"
              :loading="loading"
              block
              @click="submit"
            >
              仅查看路径摘要
            </Button>
          </Form>
        </Card>
      </Col>

      <Col :span="15">
        <Spin :spinning="loading || reportLoading">
          <Alert
            v-if="errorMessage"
            type="error"
            show-icon
            :message="errorMessage"
            style="margin-bottom:16px"
          />

          <Alert
            v-if="!result && hasParsedDocuments"
            type="info"
            show-icon
            :message="`已解析 ${parsedCount} 篇文献，可直接生成完整选型方案。`"
            description="方案会综合本地文献证据、知识图谱路径和线上数字人文案例参照。"
            style="margin-bottom:16px"
          />

          <Alert
            v-else-if="!result && !statsLoading"
            type="warning"
            show-icon
            message="当前还没有已解析文献"
            description="请先上传并解析文献，系统抽取出实体和关系后，才能根据知识图谱生成推荐。"
            style="margin-bottom:16px"
          />

          <Card v-if="report" :title="report.title" :bordered="false" style="margin-bottom:16px">
            <Alert type="success" show-icon :message="report.summary" style="margin-bottom:16px" />
            <div v-if="report.online_cases.length" style="margin-bottom:12px">
              <span style="color:#8c8c8c;margin-right:8px">可参考案例</span>
              <Space wrap>
                <Tag v-for="caseItem in report.online_cases" :key="caseItem.id" color="blue">
                  <a :href="caseItem.url" target="_blank" rel="noopener noreferrer">{{ caseItem.title }}</a>
                </Tag>
              </Space>
            </div>
            <div v-if="report.graph_reasoning?.length" class="graph-reasoning">
              <div class="graph-reasoning-title">基于图谱的推理过程</div>
              <div
                v-for="(step, index) in report.graph_reasoning"
                :key="step.title"
                class="graph-reasoning-step"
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
            <div class="solution-report-text">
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
                  v-html="renderInlineLinks(block.text)"
                />
              </template>
            </div>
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
                      {{ index + 1 }}. {{ item.method.name }}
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
.solution-report-text {
  background: #fff;
  border: 1px solid #f0f0f0;
  border-radius: 6px;
  padding: 18px 20px;
}

.graph-reasoning {
  background: #fbfcff;
  border: 1px solid #e8eefc;
  border-radius: 6px;
  margin-bottom: 16px;
  padding: 16px 18px;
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
</style>
