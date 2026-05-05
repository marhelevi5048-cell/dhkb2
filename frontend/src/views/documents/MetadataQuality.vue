<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  Button,
  Card,
  Col,
  Form,
  FormItem,
  Input,
  InputNumber,
  message,
  Modal,
  Pagination,
  Row,
  Select,
  SelectOption,
  Space,
  Statistic,
  Switch,
  Table,
  Tag,
  Tooltip,
} from 'ant-design-vue'
import {
  EditOutlined,
  EyeOutlined,
  ReloadOutlined,
  SearchOutlined,
} from '@ant-design/icons-vue'
import { documentApi } from '@/api/document'
import type {
  DocumentType,
  DocumentUpdate,
  Language,
  MetadataQualityItem,
  MetadataQualityQuery,
  MetadataQualitySeverity,
  MetadataQualitySummary,
} from '@/types/document'
import { DOC_TYPE_LABELS, LANGUAGE_LABELS } from '@/utils/labels'

const router = useRouter()

const loading = ref(false)
const saving = ref(false)
const dataSource = ref<MetadataQualityItem[]>([])
const total = ref(0)
const summary = ref<MetadataQualitySummary | null>(null)
const selectedItem = ref<MetadataQualityItem | null>(null)
const editVisible = ref(false)

const query = reactive<MetadataQualityQuery>({
  page: 1,
  page_size: 20,
  severity: '',
  field: '',
  keyword: '',
  include_clean: false,
})

const editForm = ref({
  title: '',
  document_type: 'other' as DocumentType,
  language: 'unknown' as Language,
  authors: '',
  institutions: '',
  keywords: '',
  publication_year: undefined as number | undefined,
  source: '',
})

const columns = [
  { title: '文献', key: 'document', width: 360 },
  { title: '等级', key: 'severity', width: 100 },
  { title: '问题字段', key: 'fields', width: 220 },
  { title: '建议', key: 'suggestion', ellipsis: true },
  { title: '操作', key: 'action', width: 150, fixed: 'right' as const },
]

const severityMeta: Record<MetadataQualitySeverity, { label: string; color: string }> = {
  high: { label: '高', color: 'red' },
  medium: { label: '中', color: 'orange' },
  low: { label: '低', color: 'blue' },
  clean: { label: '正常', color: 'green' },
}

const fieldLabels: Record<string, string> = {
  title: '标题',
  authors: '作者',
  institutions: '机构',
  keywords: '关键词',
  publication_year: '年份',
  language: '语言',
  source: '来源',
}

const issueFields = (item: MetadataQualityItem) =>
  Array.from(new Set(item.issues.map(issue => issue.field)))

const asQualityItem = (item: MetadataQualityItem | Record<string, any>) => item as MetadataQualityItem

const severityColor = (severity: string) =>
  severityMeta[(severity in severityMeta ? severity : 'low') as MetadataQualitySeverity].color

const severityLabel = (severity: string) =>
  severityMeta[(severity in severityMeta ? severity : 'low') as MetadataQualitySeverity].label

const safeIssueFields = (item: MetadataQualityItem | Record<string, any>) => issueFields(asQualityItem(item))

const hasAutoFix = (item: MetadataQualityItem | Record<string, any>) =>
  asQualityItem(item).issues.some(issue => issue.can_auto_fix && issue.suggested_value !== null && issue.suggested_value !== undefined)

const firstSuggestion = (item: MetadataQualityItem | Record<string, any>) => {
  const issue = asQualityItem(item).issues.find(i => i.suggested_value !== null && i.suggested_value !== undefined)
  if (!issue) return '需要人工复核'
  return `${fieldLabels[issue.field] || issue.field}：${formatValue(issue.suggested_value)}`
}

const rowKey = (record: MetadataQualityItem) => record.document.id

const hasAutoFixStrict = (item: MetadataQualityItem) =>
  item.issues.some(issue => issue.can_auto_fix && issue.suggested_value !== null && issue.suggested_value !== undefined)

const formatValue = (value: unknown) => {
  if (value === null || value === undefined || value === '') return '-'
  if (Array.isArray(value)) return value.length ? value.join('；') : '-'
  return String(value)
}

const splitList = (value: string) =>
  value
    .split(/[,，、;；]/)
    .map(item => item.trim())
    .filter(Boolean)

const fetchSummary = async () => {
  const res = await documentApi.metadataQualitySummary()
  summary.value = res.data
}

const fetchData = async () => {
  loading.value = true
  try {
    const res = await documentApi.metadataQuality(query)
    dataSource.value = res.data.items
    total.value = res.data.total
  } finally {
    loading.value = false
  }
}

const refreshAll = async () => {
  await Promise.all([fetchSummary(), fetchData()])
}

const onSearch = () => {
  query.page = 1
  refreshAll()
}

const onReset = () => {
  query.page = 1
  query.severity = ''
  query.field = ''
  query.keyword = ''
  query.include_clean = false
  refreshAll()
}

const onPageChange = (page: number, size: number) => {
  query.page = page
  query.page_size = size
  fetchData()
}

const fillForm = (item: MetadataQualityItem) => {
  const doc = item.document
  editForm.value = {
    title: doc.title,
    document_type: doc.document_type,
    language: doc.language,
    authors: doc.authors.join(', '),
    institutions: doc.institutions.join(', '),
    keywords: doc.keywords.join(', '),
    publication_year: doc.publication_year ?? undefined,
    source: doc.source ?? '',
  }
}

const openEdit = (item: MetadataQualityItem | Record<string, any>, useSuggestion = false) => {
  const qualityItem = asQualityItem(item)
  selectedItem.value = qualityItem
  fillForm(qualityItem)
  if (useSuggestion) applySuggestions()
  editVisible.value = true
}

const applySuggestions = () => {
  if (!selectedItem.value) return
  for (const issue of selectedItem.value.issues) {
    if (!issue.can_auto_fix || issue.suggested_value === null || issue.suggested_value === undefined) continue
    if (issue.field === 'title') editForm.value.title = formatValue(issue.suggested_value)
    if (issue.field === 'authors') editForm.value.authors = formatValue(issue.suggested_value)
    if (issue.field === 'institutions') editForm.value.institutions = formatValue(issue.suggested_value)
    if (issue.field === 'keywords') editForm.value.keywords = formatValue(issue.suggested_value)
    if (issue.field === 'publication_year') {
      const year = Number(issue.suggested_value)
      editForm.value.publication_year = Number.isFinite(year) ? year : undefined
    }
    if (issue.field === 'language') editForm.value.language = formatValue(issue.suggested_value) as Language
    if (issue.field === 'source') editForm.value.source = formatValue(issue.suggested_value)
  }
}

const submitEdit = async () => {
  if (!selectedItem.value) return
  saving.value = true
  try {
    const payload: DocumentUpdate = {
      title: editForm.value.title.trim(),
      document_type: editForm.value.document_type,
      language: editForm.value.language,
      authors: splitList(editForm.value.authors),
      institutions: splitList(editForm.value.institutions).slice(0, 2),
      keywords: splitList(editForm.value.keywords),
      publication_year: editForm.value.publication_year,
      source: editForm.value.source.trim() || null,
    }
    await documentApi.update(selectedItem.value.document.id, payload)
    message.success('元数据已更新')
    editVisible.value = false
    await refreshAll()
  } finally {
    saving.value = false
  }
}

const summaryCards = computed(() => [
  { title: '文献总数', value: summary.value?.total_documents ?? 0, color: '#1677ff' },
  { title: '待复核', value: summary.value?.issue_documents ?? 0, color: '#fa8c16' },
  { title: '高风险', value: summary.value?.high ?? 0, color: '#ff4d4f' },
  { title: '已通过', value: summary.value?.clean_documents ?? 0, color: '#52c41a' },
])

onMounted(refreshAll)
</script>

<template>
  <div>
    <Row :gutter="16" style="margin-bottom: 16px">
      <Col v-for="item in summaryCards" :key="item.title" :span="6">
        <Card :bordered="false">
          <Statistic :title="item.title" :value="item.value" :value-style="{ color: item.color }" />
        </Card>
      </Col>
    </Row>

    <Card class="search-card" :bordered="false">
      <Form layout="inline" :model="query" @finish="onSearch">
        <Row :gutter="[16, 12]" style="width: 100%">
          <Col :span="5">
            <FormItem label="关键词">
              <Input v-model:value="query.keyword" allow-clear placeholder="标题、文件名、作者" />
            </FormItem>
          </Col>
          <Col :span="4">
            <FormItem label="等级">
              <Select v-model:value="query.severity" allow-clear placeholder="全部">
                <SelectOption value="">全部</SelectOption>
                <SelectOption value="high">高</SelectOption>
                <SelectOption value="medium">中</SelectOption>
                <SelectOption value="low">低</SelectOption>
                <SelectOption value="clean">正常</SelectOption>
              </Select>
            </FormItem>
          </Col>
          <Col :span="4">
            <FormItem label="字段">
              <Select v-model:value="query.field" allow-clear placeholder="全部">
                <SelectOption value="">全部</SelectOption>
                <SelectOption v-for="(label, key) in fieldLabels" :key="key" :value="key">{{ label }}</SelectOption>
              </Select>
            </FormItem>
          </Col>
          <Col :span="4">
            <FormItem label="显示正常">
              <Switch v-model:checked="query.include_clean" @change="onSearch" />
            </FormItem>
          </Col>
          <Col :span="7" style="display: flex; align-items: flex-end; gap: 8px; padding-bottom: 4px">
            <Button type="primary" html-type="submit"><SearchOutlined />搜索</Button>
            <Button @click="onReset">重置</Button>
            <Button @click="refreshAll"><ReloadOutlined />刷新</Button>
          </Col>
        </Row>
      </Form>
    </Card>

    <Card :bordered="false" style="margin-top: 16px">
      <Table
        :data-source="dataSource"
        :columns="columns"
        :loading="loading"
        :row-key="rowKey"
        :pagination="false"
        :scroll="{ x: 1100 }"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'document'">
            <div class="doc-title">{{ record.document.title }}</div>
            <div class="doc-file">{{ record.document.original_filename }}</div>
          </template>
          <template v-else-if="column.key === 'severity'">
            <Tag :color="severityColor(record.max_severity)">
              {{ severityLabel(record.max_severity) }}
            </Tag>
          </template>
          <template v-else-if="column.key === 'fields'">
            <Space wrap size="small">
              <Tag v-for="field in safeIssueFields(record)" :key="field" color="geekblue">
                {{ fieldLabels[field] || field }}
              </Tag>
            </Space>
          </template>
          <template v-else-if="column.key === 'suggestion'">
            <span class="suggestion">{{ firstSuggestion(record) }}</span>
          </template>
          <template v-else-if="column.key === 'action'">
            <Space size="small">
              <Tooltip title="查看文献">
                <Button type="link" size="small" @click="router.push(`/documents/${record.document.id}`)">
                  <EyeOutlined />
                </Button>
              </Tooltip>
              <Tooltip title="编辑元数据">
                <Button type="link" size="small" @click="openEdit(record)">
                  <EditOutlined />
                </Button>
              </Tooltip>
              <Button
                type="link"
                size="small"
                :disabled="!hasAutoFix(record)"
                @click="openEdit(record, true)"
              >
                采用建议
              </Button>
            </Space>
          </template>
        </template>

        <template #expandedRowRender="{ record }">
          <div class="issue-list">
            <div v-for="issue in record.issues" :key="`${issue.field}-${issue.message}`" class="issue-row">
              <Tag :color="severityColor(issue.severity)">{{ severityLabel(issue.severity) }}</Tag>
              <strong>{{ fieldLabels[issue.field] || issue.field }}</strong>
              <span>{{ issue.message }}</span>
              <div class="issue-values">
                <span>当前：{{ formatValue(issue.current_value) }}</span>
                <span v-if="issue.suggested_value !== null && issue.suggested_value !== undefined">
                  建议：{{ formatValue(issue.suggested_value) }}
                </span>
              </div>
            </div>
          </div>
        </template>
      </Table>

      <div style="display: flex; justify-content: flex-end; margin-top: 16px">
        <Pagination
          v-model:current="query.page"
          v-model:page-size="query.page_size"
          :total="total"
          show-size-changer
          show-quick-jumper
          :show-total="(t: number) => `共 ${t} 条`"
          @change="onPageChange"
        />
      </div>
    </Card>

    <Modal
      v-model:open="editVisible"
      title="修正元数据"
      width="760px"
      :confirm-loading="saving"
      @ok="submitEdit"
    >
      <Form :model="editForm" layout="vertical">
        <Row :gutter="16">
          <Col :span="24">
            <FormItem label="标题"><Input v-model:value="editForm.title" /></FormItem>
          </Col>
          <Col :span="12">
            <FormItem label="文献类型">
              <Select v-model:value="editForm.document_type">
                <SelectOption v-for="(label, key) in DOC_TYPE_LABELS" :key="key" :value="key">{{ label }}</SelectOption>
              </Select>
            </FormItem>
          </Col>
          <Col :span="12">
            <FormItem label="语言">
              <Select v-model:value="editForm.language">
                <SelectOption v-for="(label, key) in LANGUAGE_LABELS" :key="key" :value="key">{{ label }}</SelectOption>
              </Select>
            </FormItem>
          </Col>
          <Col :span="12">
            <FormItem label="作者"><Input v-model:value="editForm.authors" /></FormItem>
          </Col>
          <Col :span="12">
            <FormItem label="机构"><Input v-model:value="editForm.institutions" /></FormItem>
          </Col>
          <Col :span="12">
            <FormItem label="年份">
              <InputNumber v-model:value="editForm.publication_year" style="width: 100%" :min="1900" :max="2030" />
            </FormItem>
          </Col>
          <Col :span="12">
            <FormItem label="来源"><Input v-model:value="editForm.source" /></FormItem>
          </Col>
          <Col :span="24">
            <FormItem label="关键词"><Input v-model:value="editForm.keywords" /></FormItem>
          </Col>
        </Row>
      </Form>
      <template #footer>
        <Button @click="editVisible = false">取消</Button>
        <Button :disabled="!selectedItem || !hasAutoFixStrict(selectedItem)" @click="applySuggestions">采用全部建议</Button>
        <Button type="primary" :loading="saving" @click="submitEdit">保存</Button>
      </template>
    </Modal>
  </div>
</template>

<style scoped>
.search-card :deep(.ant-form-item) {
  margin-bottom: 0;
}
.doc-title {
  font-weight: 600;
  color: #1f2329;
  line-height: 1.45;
}
.doc-file {
  margin-top: 4px;
  color: #7a7f8c;
  font-size: 12px;
  line-height: 1.35;
  word-break: break-all;
}
.suggestion {
  color: #3f4a5a;
}
.issue-list {
  display: grid;
  gap: 10px;
  padding: 4px 0;
}
.issue-row {
  display: grid;
  grid-template-columns: auto 72px 1fr;
  gap: 8px;
  align-items: start;
  color: #2f3542;
}
.issue-values {
  grid-column: 3;
  display: grid;
  gap: 4px;
  color: #666f7d;
  font-size: 12px;
  word-break: break-word;
}
</style>
