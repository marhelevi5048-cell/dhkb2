<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import {
  Alert, Button, Card, Col, Form, FormItem, Input, InputNumber, Row, Select, SelectOption,
  message, Space, Table, Tag, Typography,
} from 'ant-design-vue'
import { CheckOutlined, CloseOutlined, SearchOutlined, ReloadOutlined } from '@ant-design/icons-vue'
import * as echarts from 'echarts/core'
import { GraphChart } from 'echarts/charts'
import { LegendComponent, TooltipComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import type { EChartsType } from 'echarts/core'
import { documentApi } from '@/api/document'
import { knowledgeApi } from '@/api/knowledge'
import type { DocumentItem } from '@/types/document'
import type {
  DocumentKnowledge,
  DocumentMention,
  ExtractionCandidate,
  KnowledgeEntity,
  KnowledgeRelation,
} from '@/types/knowledge'
import { ENTITY_TYPE_LABELS, RELATION_TYPE_LABELS } from '@/utils/labels'

echarts.use([GraphChart, TooltipComponent, LegendComponent, CanvasRenderer])

type GraphMode = 'global' | 'document'
type CandidateStatus = 'pending' | 'accepted' | 'rejected' | 'all'

interface GraphNodeData {
  id: string
  name: string
  value: number
  symbolSize: number
  category: number
  entityType: string
  frequency: number
  isCandidate?: boolean
  candidateStatus?: string
  itemStyle: {
    color: string
    borderColor: string
    borderWidth: number
    borderType?: string
    shadowBlur: number
    shadowColor: string
  }
  draggable: boolean
}

interface GraphLinkData {
  source: string
  target: string
  value: number
  relationType: string
  labelText: string
  lineStyle: {
    width: number
    opacity: number
    color: string
    curveness: number
    type?: string
  }
}

const TYPE_META = [
  { key: 'scenario', label: '研究场景', color: '#fa8c16' },
  { key: 'task', label: '研究任务', color: '#faad14' },
  { key: 'problem', label: '研究问题', color: '#f5222d' },
  { key: 'data_object', label: '研究对象', color: '#13c2c2' },
  { key: 'data_source', label: '数据来源', color: '#08979c' },
  { key: 'theory', label: '理论', color: '#722ed1' },
  { key: 'method_family', label: '方法门类', color: '#2f54eb' },
  { key: 'method', label: '具体方法', color: '#1677ff' },
  { key: 'technology', label: '技术', color: '#52c41a' },
  { key: 'tool', label: '工具', color: '#eb2f96' },
  { key: 'process_step', label: '流程步骤', color: '#a0d911' },
  { key: 'outcome', label: '成果', color: '#8c8c8c' },
  { key: 'constraint', label: '约束条件', color: '#d46b08' },
  { key: 'case', label: '案例', color: '#597ef7' },
  { key: 'place', label: '具体地点', color: '#096dd9' },
  { key: 'person', label: '具体人物', color: '#ad6800' },
  { key: 'organization', label: '具体机构', color: '#08979c' },
  { key: 'work', label: '具体作品', color: '#531dab' },
  { key: 'project', label: '具体项目', color: '#c41d7f' },
  { key: 'event', label: '具体事件', color: '#cf1322' },
]

const chartRef = ref<HTMLDivElement | null>(null)
const chart = ref<EChartsType | null>(null)
const loading = ref(false)
const documentLoading = ref(false)
const graphMode = ref<GraphMode>('global')
const candidateStatus = ref<CandidateStatus>('pending')
const candidateReviewLoading = ref<string>()
const candidateBatchLoading = ref<'accepted' | 'rejected'>()
const selectedCandidateRowKeys = ref<string[]>([])
const selectedDocumentId = ref<string>()
const activeNode = ref<GraphNodeData | null>(null)
const entities = ref<KnowledgeEntity[]>([])
const relations = ref<KnowledgeRelation[]>([])
const candidates = ref<ExtractionCandidate[]>([])
const documents = ref<DocumentItem[]>([])
const documentKnowledge = ref<DocumentKnowledge | null>(null)
const query = reactive({
  entity_type: '',
  keyword: '',
})
const candidateFilter = reactive({
  candidate_type: '',
  entity_type: '',
  keyword: '',
  min_confidence: 70,
})

const categoryIndex = computed(() => {
  const map = new Map<string, number>()
  TYPE_META.forEach((item, index) => map.set(item.key, index))
  return map
})

const categoryList = computed(() => TYPE_META.map((item) => ({ name: item.label })))

const selectedDocument = computed(() => (
  documents.value.find((item) => item.id === selectedDocumentId.value)
))

const graphTitle = computed(() => {
  if (graphMode.value === 'document') {
    return selectedDocument.value ? `论文局部图谱：${selectedDocument.value.title}` : '论文局部图谱'
  }
  return '总知识图谱'
})

const graphDescription = computed(() => {
  if (graphMode.value === 'document') {
    return '只显示选中论文中抽取出的实体、关系和证据，适合检查某篇论文贡献了哪些知识。'
  }
  return '汇总所有已解析论文中的实体和关系，节点越大代表在文献库中出现越多，线越粗代表关系越强。'
})

const currentModeLabel = computed(() => (graphMode.value === 'global' ? '全库视图' : '论文视图'))

const localEntityRows = computed<KnowledgeEntity[]>(() => {
  if (graphMode.value === 'global') {
    return entities.value
  }
  const mentionMap = new Map<string, KnowledgeEntity>()
  for (const mention of documentKnowledge.value?.mentions || []) {
    mentionMap.set(mention.entity_id, mentionToEntity(mention))
  }
  return Array.from(mentionMap.values()).sort((a, b) => b.frequency - a.frequency)
})

const relationRows = computed(() => {
  const rows = graphMode.value === 'document'
    ? documentKnowledge.value?.relations || []
    : relations.value
  const selectedId = activeNode.value?.id
  const filtered = selectedId
    ? rows.filter((row) => row.source_entity_id === selectedId || row.target_entity_id === selectedId)
    : rows
  return [...filtered].sort((a, b) => b.weight - a.weight).slice(0, 300)
})

const candidateRows = computed<ExtractionCandidate[]>(() => {
  const rows = graphMode.value === 'document'
    ? documentKnowledge.value?.candidates || []
    : candidates.value
  const filtered = candidateStatus.value === 'all'
    ? rows
    : rows.filter((item) => item.status === candidateStatus.value)
  return uniqueCandidates(filtered.filter(matchesCandidateFilter))
    .sort((a, b) => b.confidence - a.confidence)
    .slice(0, 300)
})

const candidateStats = computed(() => ({
  total: candidateRows.value.length,
  entities: candidateRows.value.filter((item) => item.candidate_type === 'entity').length,
  relations: candidateRows.value.filter((item) => item.candidate_type === 'relation').length,
}))

const graphStats = computed(() => {
  const data = buildGraphData()
  return {
    nodes: data.nodes.length,
    links: data.links.length,
  }
})

const activeRelationCount = computed(() => (activeNode.value ? relationRows.value.length : 0))
const selectedPendingCandidateIds = computed(() => {
  const pendingIds = new Set(
    candidateRows.value
      .filter((item) => item.status === 'pending')
      .map((item) => item.id),
  )
  return selectedCandidateRowKeys.value.filter((id) => pendingIds.has(id))
})

const candidateRowSelection = computed(() => ({
  selectedRowKeys: selectedCandidateRowKeys.value,
  preserveSelectedRowKeys: false,
  onChange: (keys: (string | number)[]) => {
    selectedCandidateRowKeys.value = keys.map(String)
  },
  getCheckboxProps: (record: ExtractionCandidate) => ({
    disabled: record.status !== 'pending',
  }),
}))

const entityColumns = [
  { title: '类型', dataIndex: 'entity_type', key: 'entity_type', width: 100 },
  { title: '名称', dataIndex: 'name', key: 'name', width: 180 },
  { title: '出现次数', dataIndex: 'frequency', key: 'frequency', width: 100 },
  { title: '别名', dataIndex: 'aliases', key: 'aliases' },
]

const relationColumns = [
  { title: '来源', dataIndex: 'source_name', key: 'source_name', width: 180 },
  { title: '关系', dataIndex: 'relation_type', key: 'relation_type', width: 120 },
  { title: '目标', dataIndex: 'target_name', key: 'target_name', width: 180 },
  { title: '权重', dataIndex: 'weight', key: 'weight', width: 80 },
  { title: '证据片段', dataIndex: 'evidence_text', key: 'evidence_text', ellipsis: true },
]

const candidateColumns = [
  { title: '候选类型', dataIndex: 'candidate_type', key: 'candidate_type', width: 90 },
  { title: '审核状态', dataIndex: 'status', key: 'status', width: 95 },
  { title: '候选项', dataIndex: 'name', key: 'name', width: 210 },
  { title: '关系/目标', dataIndex: 'target_name', key: 'target_name', width: 240 },
  { title: '置信度', dataIndex: 'confidence', key: 'confidence', width: 90 },
  { title: '依据', dataIndex: 'reason', key: 'reason', width: 260, ellipsis: true },
  { title: '证据片段', dataIndex: 'evidence_text', key: 'evidence_text', ellipsis: true },
  { title: '审核', dataIndex: 'action', key: 'action', width: 150 },
]

const fetchDocuments = async () => {
  const firstPage = await documentApi.list({
    page: 1,
    page_size: 100,
    status: 'parsed',
    sort_by: 'updated_at',
    sort_order: 'desc',
  })
  const pageCount = Math.ceil(firstPage.data.total / firstPage.data.page_size)
  const restPages = pageCount > 1
    ? await Promise.all(
      Array.from({ length: pageCount - 1 }, (_, index) => documentApi.list({
        page: index + 2,
        page_size: 100,
        status: 'parsed',
        sort_by: 'updated_at',
        sort_order: 'desc',
      })),
    )
    : []
  documents.value = [
    ...firstPage.data.items,
    ...restPages.flatMap((page) => page.data.items),
  ]
  if (!selectedDocumentId.value && documents.value.length) {
    selectedDocumentId.value = documents.value[0].id
  }
}

const fetchGlobalKnowledge = async () => {
  const [entityRes, relationRes, candidateRes] = await Promise.all([
    knowledgeApi.entities({
      entity_type: query.entity_type || undefined,
      keyword: query.keyword || undefined,
    }),
    knowledgeApi.relations(),
    knowledgeApi.extractionCandidates({
      status: candidateStatus.value === 'all' ? undefined : candidateStatus.value,
      candidate_type: candidateFilter.candidate_type || undefined,
      entity_type: candidateFilter.entity_type || undefined,
      keyword: candidateFilter.keyword || undefined,
      min_confidence: candidateFilter.min_confidence || undefined,
      limit: 1000,
    }),
  ])
  entities.value = entityRes.data
  relations.value = relationRes.data
  candidates.value = candidateRes.data
}

const fetchDocumentKnowledge = async (documentId?: string) => {
  if (!documentId) {
    documentKnowledge.value = null
    return
  }
  documentLoading.value = true
  try {
    const res = await knowledgeApi.documentKnowledge(documentId)
    documentKnowledge.value = res.data
  } finally {
    documentLoading.value = false
  }
}

const fetchData = async () => {
  loading.value = true
  activeNode.value = null
  try {
    await Promise.all([fetchGlobalKnowledge(), fetchDocuments()])
    if (graphMode.value === 'document') {
      await fetchDocumentKnowledge(selectedDocumentId.value)
    }
    await renderChart()
  } finally {
    loading.value = false
  }
}

const handleModeChange = async () => {
  activeNode.value = null
  if (graphMode.value === 'document') {
    await fetchDocumentKnowledge(selectedDocumentId.value)
  }
  await renderChart()
}

const handleDocumentChange = async () => {
  activeNode.value = null
  await fetchDocumentKnowledge(selectedDocumentId.value)
  await renderChart()
}

const handleCandidateStatusChange = async () => {
  selectedCandidateRowKeys.value = []
  if (graphMode.value === 'global') {
    await fetchGlobalKnowledge()
  }
  await renderChart()
}

const handleCandidateFilterChange = async () => {
  selectedCandidateRowKeys.value = []
  if (graphMode.value === 'global') {
    await fetchGlobalKnowledge()
  }
  await renderChart()
}

const reviewCandidate = async (
  record: Record<string, any>,
  status: 'accepted' | 'rejected',
) => {
  const candidate = record as ExtractionCandidate
  candidateReviewLoading.value = candidate.id
  try {
    await knowledgeApi.reviewExtractionCandidate(candidate.id, { status })
    message.success(status === 'accepted' ? '已通过：候选项已写入正式图谱' : '已驳回：候选项已标记为不采用')
    if (graphMode.value === 'document') {
      await fetchDocumentKnowledge(selectedDocumentId.value)
      await fetchGlobalKnowledge()
    } else {
      await fetchGlobalKnowledge()
    }
    await renderChart()
  } finally {
    candidateReviewLoading.value = undefined
  }
}

const batchReviewCandidates = async (status: 'accepted' | 'rejected') => {
  const ids = selectedPendingCandidateIds.value
  if (!ids.length) {
    message.warning('请先选择待审核候选项')
    return
  }
  candidateBatchLoading.value = status
  try {
    await knowledgeApi.batchReviewExtractionCandidates({ ids, status })
    message.success(status === 'accepted' ? `已通过 ${ids.length} 个候选项` : `已驳回 ${ids.length} 个候选项`)
    selectedCandidateRowKeys.value = []
    if (graphMode.value === 'document') {
      await fetchDocumentKnowledge(selectedDocumentId.value)
      await fetchGlobalKnowledge()
    } else {
      await fetchGlobalKnowledge()
    }
    await renderChart()
  } finally {
    candidateBatchLoading.value = undefined
  }
}

const initChart = () => {
  if (!chartRef.value) {
    return
  }
  if (!chart.value) {
    chart.value = echarts.init(chartRef.value)
    chart.value.on('click', (params: any) => {
      if (params.dataType === 'node') {
        activeNode.value = params.data as GraphNodeData
      }
    })
  }
}

const renderChart = async () => {
  await nextTick()
  initChart()
  if (!chart.value) {
    return
  }
  const { nodes, links } = buildGraphData()
  chart.value.setOption({
    backgroundColor: '#fbfcff',
    color: TYPE_META.map((item) => item.color),
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(255,255,255,0.96)',
      borderColor: '#d9e4ff',
      borderWidth: 1,
      padding: [10, 12],
      textStyle: { color: '#262626', fontSize: 13 },
      formatter: (params: any) => {
        if (params.dataType === 'edge') {
          const label = RELATION_TYPE_LABELS[params.data.relationType] || params.data.relationType
          const source = nodeName(params.data.source, nodes)
          const target = nodeName(params.data.target, nodes)
          return `${source} -> ${target}<br/>关系：${label}<br/>权重：${params.data.value}`
        }
        const data = params.data as GraphNodeData
        const label = ENTITY_TYPE_LABELS[data.entityType] || data.entityType
        const status = data.isCandidate ? '<br/>状态：候选具体节点' : ''
        return `${data.name}<br/>类型：${label}<br/>出现次数：${data.frequency}${status}`
      },
    },
    legend: {
      top: 14,
      left: 18,
      itemWidth: 10,
      itemHeight: 10,
      textStyle: { color: '#595959', fontSize: 12 },
      data: categoryList.value.map((item) => item.name),
    },
    series: [
      {
        type: 'graph',
        layout: 'force',
        top: 62,
        bottom: 22,
        left: 14,
        right: 14,
        roam: true,
        draggable: true,
        focusNodeAdjacency: true,
        scaleLimit: { min: 0.35, max: 3.5 },
        categories: categoryList.value,
        data: nodes,
        links,
        edgeSymbol: ['none', 'arrow'],
        edgeSymbolSize: [0, 8],
        label: {
          show: true,
          position: 'right',
          formatter: (params: any) => {
            const data = params.data as GraphNodeData
            if (data.isCandidate) {
              return data.name
            }
            return data.frequency >= 30 || data.symbolSize >= 30 ? data.name : ''
          },
          color: '#1f1f1f',
          fontSize: 11,
          overflow: 'truncate',
          width: 120,
        },
        labelLayout: {
          hideOverlap: true,
        },
        edgeLabel: {
          show: false,
          formatter: (params: any) => params.data.labelText,
          color: '#595959',
          fontSize: 10,
        },
        lineStyle: {
          color: 'source',
          opacity: 0.24,
          curveness: 0.18,
        },
        emphasis: {
          focus: 'adjacency',
          label: {
            show: true,
            fontWeight: 600,
          },
          edgeLabel: {
            show: true,
          },
          lineStyle: { opacity: 0.85, width: 3 },
          itemStyle: {
            borderWidth: 3,
            shadowBlur: 16,
          },
        },
        force: {
          repulsion: graphMode.value === 'document' ? 260 : 420,
          edgeLength: graphMode.value === 'document' ? [80, 170] : [90, 240],
          gravity: 0.065,
          friction: 0.28,
        },
        animationDuration: 900,
        animationDurationUpdate: 600,
        animationEasingUpdate: 'quarticInOut',
      },
    ],
  }, true)
  chart.value.resize()
}

const buildGraphData = () => {
  return graphMode.value === 'document' ? buildDocumentGraph() : buildGlobalGraph()
}

const buildGlobalGraph = () => {
  const nodeMap = new Map<string, GraphNodeData>()
  for (const entity of entities.value.slice(0, 90)) {
    nodeMap.set(entity.id, entityToNode(entity))
  }

  const links = aggregateRelations(relations.value, nodeMap, 260)
  keepLinkedOrImportantNodes(nodeMap, links)
  attachCandidateGraph(nodeMap, links, candidateRows.value, 80)
  return {
    nodes: Array.from(nodeMap.values()),
    links,
  }
}

const buildDocumentGraph = () => {
  const nodeMap = new Map<string, GraphNodeData>()
  for (const mention of documentKnowledge.value?.mentions || []) {
    const existing = nodeMap.get(mention.entity_id)
    if (existing) {
      existing.frequency += mention.frequency
      existing.value = existing.frequency
      existing.symbolSize = symbolSize(existing.frequency)
    } else {
      nodeMap.set(mention.entity_id, mentionToNode(mention))
    }
  }

  for (const relation of documentKnowledge.value?.relations || []) {
    if (!nodeMap.has(relation.source_entity_id)) {
      nodeMap.set(relation.source_entity_id, relationEndpointToNode(
        relation.source_entity_id,
        relation.source_name,
        relation.source_type,
        relation.weight,
      ))
    }
    if (!nodeMap.has(relation.target_entity_id)) {
      nodeMap.set(relation.target_entity_id, relationEndpointToNode(
        relation.target_entity_id,
        relation.target_name,
        relation.target_type,
        relation.weight,
      ))
    }
  }

  const links = aggregateRelations(documentKnowledge.value?.relations || [], nodeMap, 180)
  keepLinkedOrImportantNodes(nodeMap, links, 55)
  attachCandidateGraph(nodeMap, links, candidateRows.value, 70)
  return {
    nodes: Array.from(nodeMap.values()),
    links,
  }
}

const aggregateRelations = (
  sourceRelations: KnowledgeRelation[],
  nodeMap: Map<string, GraphNodeData>,
  maxLinks: number,
) => {
  const edgeMap = new Map<string, GraphLinkData>()
  for (const relation of sourceRelations) {
    if (!nodeMap.has(relation.source_entity_id) || !nodeMap.has(relation.target_entity_id)) {
      continue
    }
    const key = `${relation.source_entity_id}::${relation.target_entity_id}::${relation.relation_type}`
    const existing = edgeMap.get(key)
    const labelText = RELATION_TYPE_LABELS[relation.relation_type] || relation.relation_type
    if (existing) {
      existing.value += relation.weight
      existing.lineStyle.width = linkWidth(existing.value)
      continue
    }
    edgeMap.set(key, {
      source: relation.source_entity_id,
      target: relation.target_entity_id,
      value: relation.weight,
      relationType: relation.relation_type,
      labelText,
      lineStyle: {
        width: linkWidth(relation.weight),
        opacity: 0.26,
        color: 'source',
        curveness: 0.18,
      },
    })
  }
  return Array.from(edgeMap.values())
    .sort((a, b) => b.value - a.value)
    .slice(0, maxLinks)
}

const attachCandidateGraph = (
  nodeMap: Map<string, GraphNodeData>,
  links: GraphLinkData[],
  sourceCandidates: ExtractionCandidate[],
  maxCandidates: number,
) => {
  const formalIndex = formalNodeIndex(nodeMap)
  const candidateNodeIndex = new Map<string, string>()
  const candidatesToDraw = diverseCandidatesForGraph(sourceCandidates, maxCandidates)

  for (const candidate of candidatesToDraw) {
    if (candidate.candidate_type !== 'entity' || !candidate.name || !candidate.entity_type) {
      continue
    }
    getOrCreateCandidateNode(nodeMap, formalIndex, candidateNodeIndex, {
      id: candidate.id,
      name: candidate.name,
      entityType: candidate.entity_type,
      confidence: candidate.confidence,
      status: candidate.status,
    })
  }

  const seenLinks = new Set(links.map((link) => `${link.source}::${link.target}::${link.relationType}`))
  for (const candidate of candidatesToDraw) {
    if (
      candidate.candidate_type !== 'relation'
      || !candidate.source_name
      || !candidate.source_type
      || !candidate.target_name
      || !candidate.target_type
      || !candidate.relation_type
    ) {
      continue
    }
    const sourceId = getOrCreateCandidateNode(nodeMap, formalIndex, candidateNodeIndex, {
      id: `${candidate.id}:source`,
      name: candidate.source_name,
      entityType: candidate.source_type,
      confidence: candidate.confidence,
      status: candidate.status,
    })
    const targetId = getOrCreateCandidateNode(nodeMap, formalIndex, candidateNodeIndex, {
      id: `${candidate.id}:target`,
      name: candidate.target_name,
      entityType: candidate.target_type,
      confidence: candidate.confidence,
      status: candidate.status,
    })
    const linkKey = `${sourceId}::${targetId}::${candidate.relation_type}`
    if (seenLinks.has(linkKey)) {
      continue
    }
    seenLinks.add(linkKey)
    links.push({
      source: sourceId,
      target: targetId,
      value: Math.max(1, candidate.confidence || 1),
      relationType: candidate.relation_type,
      labelText: `${RELATION_TYPE_LABELS[candidate.relation_type] || candidate.relation_type}（候选）`,
      lineStyle: {
        width: 1.6,
        opacity: 0.58,
        color: '#faad14',
        curveness: 0.24,
        type: 'dashed',
      },
    })
  }
}

const diverseCandidatesForGraph = (
  sourceCandidates: ExtractionCandidate[],
  maxCandidates: number,
) => {
  const byKey = new Map<string, ExtractionCandidate>()
  for (const candidate of sourceCandidates) {
    if (candidate.status === 'rejected') {
      continue
    }
    const key = candidateKey(candidate)
    const existing = byKey.get(key)
    if (!existing || candidate.confidence > existing.confidence) {
      byKey.set(key, candidate)
    }
  }
  return Array.from(byKey.values())
    .sort((a, b) => b.confidence - a.confidence)
    .slice(0, maxCandidates)
}

const uniqueCandidates = (sourceCandidates: ExtractionCandidate[]) => {
  const byKey = new Map<string, ExtractionCandidate>()
  for (const candidate of sourceCandidates) {
    const key = candidateKey(candidate)
    const existing = byKey.get(key)
    if (!existing || candidate.confidence > existing.confidence) {
      byKey.set(key, candidate)
    }
  }
  return Array.from(byKey.values())
}

const candidateKey = (candidate: ExtractionCandidate) => (
  candidate.candidate_type === 'entity'
    ? `entity::${candidate.entity_type || ''}::${candidate.name || ''}`
    : [
      'relation',
      candidate.source_type || '',
      candidate.source_name || '',
      candidate.relation_type || '',
      candidate.target_type || '',
      candidate.target_name || '',
    ].join('::')
)

const matchesCandidateFilter = (candidate: ExtractionCandidate) => {
  if (candidateFilter.candidate_type && candidate.candidate_type !== candidateFilter.candidate_type) {
    return false
  }
  if (candidateFilter.entity_type) {
    const types = [candidate.entity_type, candidate.source_type, candidate.target_type]
    if (!types.includes(candidateFilter.entity_type)) {
      return false
    }
  }
  if (candidateFilter.min_confidence && candidate.confidence < candidateFilter.min_confidence) {
    return false
  }
  const keyword = candidateFilter.keyword.trim().toLowerCase()
  if (keyword) {
    const haystack = [
      candidate.name,
      candidate.source_name,
      candidate.target_name,
      candidate.reason,
      candidate.evidence_text,
    ].filter(Boolean).join('\n').toLowerCase()
    if (!haystack.includes(keyword)) {
      return false
    }
  }
  return true
}

const formalNodeIndex = (nodeMap: Map<string, GraphNodeData>) => {
  const index = new Map<string, string>()
  for (const node of nodeMap.values()) {
    index.set(entityKey(node.entityType, node.name), node.id)
  }
  return index
}

const getOrCreateCandidateNode = (
  nodeMap: Map<string, GraphNodeData>,
  formalIndex: Map<string, string>,
  candidateIndex: Map<string, string>,
  item: {
    id: string
    name: string
    entityType: string
    confidence: number
    status: string
  },
) => {
  const key = entityKey(item.entityType, item.name)
  const formalId = formalIndex.get(key)
  if (formalId) {
    return formalId
  }
  const existingCandidateId = candidateIndex.get(key)
  if (existingCandidateId) {
    return existingCandidateId
  }
  const id = `candidate:${item.id}`
  candidateIndex.set(key, id)
  nodeMap.set(id, {
    id,
    name: item.name,
    value: item.confidence,
    symbolSize: Math.max(20, Math.min(34, 16 + item.confidence / 8)),
    category: categoryIndex.value.get(item.entityType) ?? TYPE_META.length - 1,
    entityType: item.entityType,
    frequency: 1,
    isCandidate: true,
    candidateStatus: item.status,
    itemStyle: candidateNodeStyle(item.entityType, item.status),
    draggable: true,
  })
  return id
}

const keepLinkedOrImportantNodes = (
  nodeMap: Map<string, GraphNodeData>,
  links: GraphLinkData[],
  maxOrphanNodes = 18,
) => {
  const linkedIds = new Set<string>()
  for (const link of links) {
    linkedIds.add(link.source)
    linkedIds.add(link.target)
  }
  const orphans = Array.from(nodeMap.values())
    .filter((node) => !linkedIds.has(node.id))
    .sort((a, b) => b.frequency - a.frequency)
    .slice(maxOrphanNodes)
  for (const node of orphans) {
    nodeMap.delete(node.id)
  }
}

const entityToNode = (entity: KnowledgeEntity): GraphNodeData => ({
  id: entity.id,
  name: entity.name,
  value: entity.frequency,
  symbolSize: symbolSize(entity.frequency),
  category: categoryIndex.value.get(entity.entity_type) ?? TYPE_META.length - 1,
  entityType: entity.entity_type,
  frequency: entity.frequency,
  itemStyle: nodeStyle(entity.entity_type),
  draggable: true,
})

const mentionToEntity = (mention: DocumentMention): KnowledgeEntity => ({
  id: mention.entity_id,
  entity_type: mention.entity_type,
  name: mention.entity_name,
  description: null,
  aliases: [],
  metadata: {},
  frequency: mention.frequency,
})

const mentionToNode = (mention: DocumentMention): GraphNodeData => ({
  id: mention.entity_id,
  name: mention.entity_name,
  value: mention.frequency,
  symbolSize: symbolSize(mention.frequency),
  category: categoryIndex.value.get(mention.entity_type) ?? TYPE_META.length - 1,
  entityType: mention.entity_type,
  frequency: mention.frequency,
  itemStyle: nodeStyle(mention.entity_type),
  draggable: true,
})

const relationEndpointToNode = (
  id: string,
  name: string,
  entityType: string,
  frequency: number,
): GraphNodeData => ({
  id,
  name,
  value: frequency,
  symbolSize: symbolSize(frequency),
  category: categoryIndex.value.get(entityType) ?? TYPE_META.length - 1,
  entityType,
  frequency,
  itemStyle: nodeStyle(entityType),
  draggable: true,
})

const symbolSize = (frequency: number) => Math.max(18, Math.min(58, 16 + Math.sqrt(frequency || 1) * 2.2))

const linkWidth = (weight: number) => Math.max(1, Math.min(8, 1 + Math.log(weight + 1)))

const typeColor = (entityType: string) => (
  TYPE_META.find((item) => item.key === entityType)?.color || '#8c8c8c'
)

const nodeStyle = (entityType: string) => {
  const color = typeColor(entityType)
  return {
    color,
    borderColor: '#fff',
    borderWidth: 2,
    shadowBlur: 9,
    shadowColor: `${color}55`,
  }
}

const candidateNodeStyle = (entityType: string, status: string) => {
  const color = typeColor(entityType)
  return {
    color: status === 'accepted' ? '#f6ffed' : '#fffbe6',
    borderColor: color,
    borderWidth: 2,
    borderType: 'dashed',
    shadowBlur: 10,
    shadowColor: `${color}44`,
  }
}

const entityKey = (entityType: string, name: string) => `${entityType}::${name.trim().toLowerCase()}`

const nodeName = (id: string, nodes: GraphNodeData[]) => (
  nodes.find((node) => node.id === id)?.name || id
)

const handleResize = () => {
  chart.value?.resize()
}

onMounted(async () => {
  window.addEventListener('resize', handleResize)
  await fetchData()
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  chart.value?.dispose()
})
</script>

<template>
  <div class="knowledge-page">
    <Card :bordered="false" class="toolbar-card">
      <Form layout="inline" @finish="fetchData">
        <FormItem label="图谱范围">
          <Select v-model:value="graphMode" style="width:160px" @change="handleModeChange">
            <SelectOption value="global">总知识图谱</SelectOption>
            <SelectOption value="document">论文局部图谱</SelectOption>
          </Select>
        </FormItem>

        <FormItem v-if="graphMode === 'document'" label="选择论文">
          <Select
            v-model:value="selectedDocumentId"
            show-search
            option-filter-prop="label"
            style="width:360px"
            :loading="documentLoading"
            @change="handleDocumentChange"
          >
            <SelectOption
              v-for="doc in documents"
              :key="doc.id"
              :value="doc.id"
              :label="doc.title"
            >
              {{ doc.title }}
            </SelectOption>
          </Select>
        </FormItem>

        <FormItem v-if="graphMode === 'global'" label="实体类型">
          <Select v-model:value="query.entity_type" style="width:160px" allow-clear>
            <SelectOption value="">全部</SelectOption>
            <SelectOption value="scenario">研究场景</SelectOption>
            <SelectOption value="task">研究任务</SelectOption>
            <SelectOption value="problem">研究问题</SelectOption>
            <SelectOption value="theory">理论</SelectOption>
            <SelectOption value="method_family">方法门类</SelectOption>
            <SelectOption value="method">具体方法</SelectOption>
            <SelectOption value="technology">技术</SelectOption>
            <SelectOption value="tool">工具</SelectOption>
            <SelectOption value="data_object">研究对象</SelectOption>
            <SelectOption value="data_source">数据来源</SelectOption>
            <SelectOption value="process_step">流程步骤</SelectOption>
            <SelectOption value="outcome">成果</SelectOption>
            <SelectOption value="constraint">约束条件</SelectOption>
            <SelectOption value="place">具体地点</SelectOption>
            <SelectOption value="person">具体人物</SelectOption>
            <SelectOption value="organization">具体机构</SelectOption>
            <SelectOption value="work">具体作品</SelectOption>
            <SelectOption value="project">具体项目</SelectOption>
            <SelectOption value="event">具体事件</SelectOption>
          </Select>
        </FormItem>

        <FormItem v-if="graphMode === 'global'" label="关键词">
          <Input v-model:value="query.keyword" placeholder="搜索实体名称" allow-clear style="width:220px" />
        </FormItem>

        <FormItem>
          <Space>
            <Button type="primary" html-type="submit" :loading="loading">
              <SearchOutlined /> 更新图谱
            </Button>
            <Button html-type="button" @click="fetchData">
              <ReloadOutlined /> 刷新
            </Button>
          </Space>
        </FormItem>
      </Form>
    </Card>

    <Row :gutter="16" style="margin-bottom:16px">
      <Col :span="17">
        <Card :bordered="false" class="graph-card">
          <template #title>
            <div class="graph-title-block">
              <div class="graph-title">{{ graphTitle }}</div>
              <div class="graph-subtitle">{{ graphDescription }}</div>
            </div>
          </template>
          <template #extra>
            <Space>
              <Tag color="blue">{{ graphStats.nodes }} 个节点</Tag>
              <Tag color="green">{{ graphStats.links }} 条关系</Tag>
            </Space>
          </template>
          <div class="graph-summary">
            <div class="summary-item">
              <span class="summary-label">当前范围</span>
              <strong>{{ currentModeLabel }}</strong>
            </div>
            <div class="summary-item">
              <span class="summary-label">图谱节点</span>
              <strong>{{ graphStats.nodes }}</strong>
            </div>
            <div class="summary-item">
              <span class="summary-label">关系边</span>
              <strong>{{ graphStats.links }}</strong>
            </div>
            <div class="summary-item">
              <span class="summary-label">已解析论文</span>
              <strong>{{ documents.length }}</strong>
            </div>
            <div class="summary-item candidate-summary">
              <span class="summary-label">候选项</span>
              <strong>{{ candidateStats.total }}</strong>
            </div>
          </div>
          <div class="graph-frame">
            <div ref="chartRef" class="graph-canvas" />
          </div>
        </Card>
      </Col>

      <Col :span="7">
        <Card title="图谱说明" :bordered="false" class="side-panel">
          <div v-if="activeNode" class="node-detail">
            <div class="node-header" :style="{ borderColor: typeColor(activeNode.entityType) }">
              <span class="node-color" :style="{ background: typeColor(activeNode.entityType) }" />
              <div>
                <Typography.Title :level="5" style="margin:0">{{ activeNode.name }}</Typography.Title>
                <span class="node-caption">当前选中节点</span>
              </div>
            </div>
            <p class="node-tags">
              <Tag :color="typeColor(activeNode.entityType)">
                {{ ENTITY_TYPE_LABELS[activeNode.entityType] || activeNode.entityType }}
              </Tag>
            </p>
            <div class="node-metrics">
              <div>
                <span>出现次数</span>
                <strong>{{ activeNode.frequency }}</strong>
              </div>
              <div>
                <span>相关关系</span>
                <strong>{{ activeRelationCount }}</strong>
              </div>
            </div>
            <p class="muted-text">下方关系表已自动筛选与该节点相关的关系。</p>
            <Button size="small" @click="activeNode = null">清除选择</Button>
          </div>
          <div v-else class="node-detail">
            <Typography.Title :level="5" style="margin-top:0">点击节点查看详情</Typography.Title>
            <p class="muted-text">
              可以拖拽节点、滚轮缩放图谱。节点大小表示出现频次，连线粗细表示关系权重。
            </p>
          </div>

          <div class="reading-hints">
            <div>
              <span class="hint-line thick" />
              <span>粗线表示关系更强</span>
            </div>
            <div>
              <span class="hint-line dashed" />
              <span>虚线表示待审候选关系</span>
            </div>
            <div>
              <span class="hint-node big" />
              <span>大节点表示出现更多</span>
            </div>
            <div>
              <span class="hint-node candidate" />
              <span>浅色虚线节点表示候选具体节点</span>
            </div>
          </div>

          <div class="legend-list">
            <div v-for="item in TYPE_META" :key="item.key" class="legend-item">
              <span class="legend-dot" :style="{ background: item.color }" />
              <span>{{ item.label }}</span>
            </div>
          </div>
        </Card>
      </Col>
    </Row>

    <Card :bordered="false" class="candidate-card">
      <template #title>
        <div class="graph-title-block">
          <div class="graph-title">候选抽取结果</div>
          <div class="graph-subtitle">
            这些是系统从文献中发现、但尚未写入正式知识图谱的实体和关系，用来审查本体扩展方向。
          </div>
        </div>
      </template>
      <template #extra>
        <Space>
          <Tag color="orange">候选实体 {{ candidateStats.entities }}</Tag>
          <Tag color="purple">候选关系 {{ candidateStats.relations }}</Tag>
          <Button
            size="small"
            type="primary"
            :disabled="!selectedPendingCandidateIds.length"
            :loading="candidateBatchLoading === 'accepted'"
            @click="batchReviewCandidates('accepted')"
          >
            批量通过
          </Button>
          <Button
            size="small"
            danger
            :disabled="!selectedPendingCandidateIds.length"
            :loading="candidateBatchLoading === 'rejected'"
            @click="batchReviewCandidates('rejected')"
          >
            批量驳回
          </Button>
          <Select
            v-model:value="candidateStatus"
            style="width:128px"
            size="small"
            @change="handleCandidateStatusChange"
          >
            <SelectOption value="pending">待审核</SelectOption>
            <SelectOption value="accepted">已通过</SelectOption>
            <SelectOption value="rejected">已驳回</SelectOption>
            <SelectOption value="all">全部</SelectOption>
          </Select>
        </Space>
      </template>
      <div class="candidate-filter-bar">
        <Space wrap>
          <Select
            v-model:value="candidateFilter.candidate_type"
            allow-clear
            placeholder="候选类型"
            style="width:126px"
            @change="handleCandidateFilterChange"
          >
            <SelectOption value="entity">实体</SelectOption>
            <SelectOption value="relation">关系</SelectOption>
          </Select>
          <Select
            v-model:value="candidateFilter.entity_type"
            allow-clear
            placeholder="实体类型"
            style="width:150px"
            @change="handleCandidateFilterChange"
          >
            <SelectOption v-for="item in TYPE_META" :key="item.key" :value="item.key">
              {{ item.label }}
            </SelectOption>
          </Select>
          <InputNumber
            v-model:value="candidateFilter.min_confidence"
            :min="0"
            :max="100"
            style="width:132px"
            addon-before="最低置信"
            @change="handleCandidateFilterChange"
          />
          <Input
            v-model:value="candidateFilter.keyword"
            placeholder="搜索候选名称、依据或证据"
            allow-clear
            style="width:260px"
            @pressEnter="handleCandidateFilterChange"
            @change="handleCandidateFilterChange"
          />
          <Tag v-if="selectedPendingCandidateIds.length" color="blue">
            已选 {{ selectedPendingCandidateIds.length }} 个待审核项
          </Tag>
        </Space>
      </div>
      <Alert
        v-if="!candidateRows.length"
        type="info"
        show-icon
        message="当前范围暂无候选项"
        description="如果是论文局部图谱，可以换一篇论文；如果是总知识图谱，请确认已运行解析或候选抽取脚本。"
        style="margin-bottom:12px"
      />
      <Table
        :data-source="candidateRows"
        :columns="candidateColumns"
        :loading="loading || documentLoading"
        :row-selection="candidateRowSelection"
        row-key="id"
        size="small"
        :pagination="{ pageSize: 8 }"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'candidate_type'">
            <Tag :color="record.candidate_type === 'entity' ? 'blue' : 'orange'">
              {{ record.candidate_type === 'entity' ? '实体' : '关系' }}
            </Tag>
          </template>
          <template v-else-if="column.key === 'status'">
            <Tag
              :color="record.status === 'accepted' ? 'green' : record.status === 'rejected' ? 'red' : 'gold'"
            >
              {{ record.status === 'accepted' ? '已通过' : record.status === 'rejected' ? '已驳回' : '待审核' }}
            </Tag>
          </template>
          <template v-else-if="column.key === 'name'">
            <span v-if="record.candidate_type === 'entity'">
              {{ record.name }}
              <Tag v-if="record.entity_type" color="blue" style="margin-left:6px">
                {{ ENTITY_TYPE_LABELS[record.entity_type] || record.entity_type }}
              </Tag>
            </span>
            <span v-else>
              {{ record.source_name }}
              <Tag v-if="record.relation_type" color="green" style="margin-left:6px">
                {{ RELATION_TYPE_LABELS[record.relation_type] || record.relation_type }}
              </Tag>
            </span>
          </template>
          <template v-else-if="column.key === 'target_name'">
            <span v-if="record.candidate_type === 'relation'">
              {{ record.target_name }}
              <Tag v-if="record.target_type" color="blue" style="margin-left:6px">
                {{ ENTITY_TYPE_LABELS[record.target_type] || record.target_type }}
              </Tag>
            </span>
            <span v-else>-</span>
          </template>
          <template v-else-if="column.key === 'confidence'">
            <Tag :color="record.confidence >= 75 ? 'green' : record.confidence >= 60 ? 'orange' : 'default'">
              {{ record.confidence }}
            </Tag>
          </template>
          <template v-else-if="column.key === 'evidence_text'">
            <span>{{ record.evidence_text || '-' }}</span>
          </template>
          <template v-else-if="column.key === 'action'">
            <Space v-if="record.status === 'pending'" size="small">
              <Button
                type="primary"
                size="small"
                :loading="candidateReviewLoading === record.id"
                @click="reviewCandidate(record, 'accepted')"
              >
                <CheckOutlined /> 通过
              </Button>
              <Button
                danger
                size="small"
                :disabled="candidateReviewLoading === record.id"
                @click="reviewCandidate(record, 'rejected')"
              >
                <CloseOutlined /> 驳回
              </Button>
            </Space>
            <span v-else class="muted-text">审核完成</span>
          </template>
        </template>
      </Table>
    </Card>

    <Row :gutter="16">
      <Col :span="10">
        <Card :title="graphMode === 'document' ? '论文内实体' : '知识实体'" :bordered="false" class="data-card">
          <Table
            :data-source="localEntityRows"
            :columns="entityColumns"
            :loading="loading || documentLoading"
            row-key="id"
            size="small"
            :pagination="{ pageSize: 10 }"
          >
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'entity_type'">
                <Tag :color="typeColor(record.entity_type)">
                  {{ ENTITY_TYPE_LABELS[record.entity_type] || record.entity_type }}
                </Tag>
              </template>
              <template v-else-if="column.key === 'aliases'">
                <Space wrap>
                  <Tag v-for="alias in record.aliases" :key="alias">{{ alias }}</Tag>
                  <span v-if="!record.aliases?.length">-</span>
                </Space>
              </template>
            </template>
          </Table>
        </Card>
      </Col>

      <Col :span="14">
        <Card :title="activeNode ? `相关关系：${activeNode.name}` : '实体关系'" :bordered="false" class="data-card">
          <Table
            :data-source="relationRows"
            :columns="relationColumns"
            :loading="loading || documentLoading"
            row-key="id"
            size="small"
            :pagination="{ pageSize: 10 }"
          >
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'relation_type'">
                <Tag color="green">{{ RELATION_TYPE_LABELS[record.relation_type] || record.relation_type }}</Tag>
              </template>
              <template v-else-if="column.key === 'evidence_text'">
                <span>{{ record.evidence_text || '-' }}</span>
              </template>
            </template>
          </Table>
        </Card>
      </Col>
    </Row>
  </div>
</template>

<style scoped>
.knowledge-page {
  color: #262626;
}

.toolbar-card {
  margin-bottom: 16px;
}

.toolbar-card :deep(.ant-card-body) {
  padding-bottom: 14px;
}

.graph-card {
  overflow: hidden;
}

.graph-title-block {
  display: grid;
  gap: 3px;
}

.graph-title {
  color: #1f1f1f;
  font-size: 17px;
  font-weight: 600;
}

.graph-subtitle {
  color: #8c8c8c;
  font-size: 13px;
  font-weight: 400;
  max-width: 760px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.graph-summary {
  display: grid;
  gap: 10px;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  margin-bottom: 12px;
}

.summary-item {
  background: #f7faff;
  border: 1px solid #e8eefc;
  border-radius: 6px;
  display: grid;
  gap: 4px;
  min-height: 58px;
  padding: 10px 12px;
}

.summary-label {
  color: #8c8c8c;
  font-size: 12px;
}

.summary-item strong {
  color: #1f1f1f;
  font-size: 18px;
  line-height: 1.2;
}

.candidate-summary {
  background: #fff7e6;
  border-color: #ffe7ba;
}

.candidate-card {
  margin-bottom: 16px;
}

.candidate-filter-bar {
  background: #fbfcff;
  border: 1px solid #e8eefc;
  border-radius: 6px;
  margin-bottom: 12px;
  padding: 10px 12px;
}

.graph-frame {
  background:
    linear-gradient(#eef3ff 1px, transparent 1px),
    linear-gradient(90deg, #eef3ff 1px, transparent 1px),
    #fbfcff;
  background-size: 28px 28px;
  border: 1px solid #e8eefc;
  border-radius: 8px;
  overflow: hidden;
}

.graph-canvas {
  height: 620px;
  min-height: 520px;
  width: 100%;
}

.side-panel {
  min-height: 734px;
}

.side-panel :deep(.ant-card-body) {
  padding-top: 16px;
}

.node-detail {
  border-bottom: 1px solid #f0f0f0;
  margin-bottom: 14px;
  padding-bottom: 12px;
}

.node-header {
  align-items: center;
  border-left: 4px solid;
  display: flex;
  gap: 10px;
  margin-bottom: 10px;
  padding-left: 10px;
}

.node-color {
  border: 2px solid #fff;
  border-radius: 50%;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.14);
  height: 18px;
  width: 18px;
}

.node-caption {
  color: #8c8c8c;
  font-size: 12px;
}

.node-tags {
  margin: 0 0 10px;
}

.node-metrics {
  display: grid;
  gap: 8px;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  margin-bottom: 10px;
}

.node-metrics div {
  background: #fafafa;
  border: 1px solid #f0f0f0;
  border-radius: 6px;
  display: grid;
  gap: 2px;
  padding: 8px 10px;
}

.node-metrics span {
  color: #8c8c8c;
  font-size: 12px;
}

.node-metrics strong {
  color: #1f1f1f;
  font-size: 18px;
}

.muted-text {
  color: #595959;
  line-height: 1.7;
  margin: 0 0 8px;
}

.reading-hints {
  border-bottom: 1px solid #f0f0f0;
  display: grid;
  gap: 10px;
  margin-bottom: 14px;
  padding-bottom: 14px;
}

.reading-hints div {
  align-items: center;
  color: #595959;
  display: flex;
  gap: 8px;
}

.hint-line {
  background: #1677ff;
  border-radius: 999px;
  display: inline-block;
  height: 4px;
  width: 38px;
}

.hint-line.dashed {
  background: repeating-linear-gradient(
    90deg,
    #faad14 0,
    #faad14 8px,
    transparent 8px,
    transparent 13px
  );
}

.hint-node {
  background: #13c2c2;
  border: 2px solid #fff;
  border-radius: 50%;
  box-shadow: 0 2px 9px rgba(19, 194, 194, 0.35);
  display: inline-block;
  height: 18px;
  width: 18px;
}

.hint-node.candidate {
  background: #fffbe6;
  border: 2px dashed #faad14;
  box-shadow: 0 2px 9px rgba(250, 173, 20, 0.26);
}

.legend-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.legend-item {
  align-items: center;
  background: #fafafa;
  border: 1px solid #f0f0f0;
  border-radius: 999px;
  color: #595959;
  display: flex;
  gap: 8px;
  padding: 5px 9px;
}

.legend-dot {
  border-radius: 50%;
  display: inline-block;
  height: 10px;
  width: 10px;
}

.data-card :deep(.ant-card-head) {
  border-bottom-color: #f0f3fa;
}

.data-card :deep(.ant-table-thead > tr > th) {
  background: #f8faff;
}
</style>
