<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  Button, Card, Col, Descriptions, DescriptionsItem, Drawer,
  Form, FormItem, Input, message, Modal, Progress,
  Row, Select, SelectOption, Space, Spin, Table, Tag,
} from 'ant-design-vue'
import {
  ArrowLeftOutlined, DeleteOutlined, EditOutlined,
  EyeOutlined, PlayCircleOutlined, ReloadOutlined,
} from '@ant-design/icons-vue'
import StatusTag from '@/components/StatusTag.vue'
import PdfPreview from '@/components/PdfPreview.vue'
import { documentApi } from '@/api/document'
import { knowledgeApi } from '@/api/knowledge'
import type { DocumentDetail, DocumentType, Language } from '@/types/document'
import type { DocumentKnowledge } from '@/types/knowledge'
import { DOC_TYPE_LABELS, ENTITY_TYPE_LABELS, LANGUAGE_LABELS, RELATION_TYPE_LABELS, TASK_TYPE_LABELS } from '@/utils/labels'

const route = useRoute()
const router = useRouter()
const docId = route.params.id as string

const loading = ref(false)
const detail = ref<DocumentDetail | null>(null)
const knowledge = ref<DocumentKnowledge | null>(null)
const previewVisible = ref(false)
const previewUrl = ref('')
const previewLoading = ref(false)
const editVisible = ref(false)
const editLoading = ref(false)

const editForm = ref({
  title: '', document_type: '', language: '',
  authors: '', institutions: '', keywords: '',
  source: '', abstract: '', description: '',
})

const fetchDetail = async () => {
  loading.value = true
  try {
    const res = await documentApi.detail(docId)
    detail.value = res.data
    await fetchKnowledge()
  } finally {
    loading.value = false
  }
}

const fetchKnowledge = async () => {
  const res = await knowledgeApi.documentKnowledge(docId)
  knowledge.value = res.data
}

const openPreview = async () => {
  previewLoading.value = true
  try {
    const res = await documentApi.previewUrl(docId)
    previewUrl.value = res.data.url
    previewVisible.value = true
  } finally {
    previewLoading.value = false
  }
}

const openEdit = () => {
  if (!detail.value) return
  const d = detail.value
  editForm.value = {
    title: d.title, document_type: d.document_type, language: d.language,
    authors: d.authors.join(', '), institutions: d.institutions.join(', '),
    keywords: d.keywords.join(', '),
    source: d.source ?? '', abstract: d.abstract ?? '', description: d.description ?? '',
  }
  editVisible.value = true
}

const submitEdit = async () => {
  editLoading.value = true
  try {
    const parseList = (s: string) => s.split(',').map(x => x.trim()).filter(Boolean)
    await documentApi.update(docId, {
      title: editForm.value.title,
      document_type: editForm.value.document_type as DocumentType,
      language: editForm.value.language as Language,
      authors: parseList(editForm.value.authors),
      institutions: parseList(editForm.value.institutions),
      keywords: parseList(editForm.value.keywords),
      source: editForm.value.source || null,
      abstract: editForm.value.abstract || null,
      description: editForm.value.description || null,
    })
    message.success('更新成功')
    editVisible.value = false
    fetchDetail()
  } finally {
    editLoading.value = false
  }
}

const handleParse = async () => {
  try {
    await documentApi.parse(docId)
    message.success('解析已完成')
    fetchDetail()
  } catch { /* interceptor handles */ }
}

const handleDelete = () => {
  Modal.confirm({
    title: '确认删除', content: '确定要删除此文献吗？', okType: 'danger',
    onOk: async () => {
      await documentApi.remove(docId)
      message.success('删除成功')
      router.push('/documents')
    },
  })
}

const fmt = (d: string | null) => d ? new Date(d).toLocaleString('zh-CN', { hour12: false }) : '-'
const fmtSize = (b: number | null) => {
  if (b == null) return '-'
  if (b < 1024) return `${b} B`
  if (b < 1024 * 1024) return `${(b / 1024).toFixed(1)} KB`
  return `${(b / 1024 / 1024).toFixed(2)} MB`
}

const taskColumns = [
  { title: '任务类型', dataIndex: 'task_type', key: 'task_type', width: 130 },
  { title: '状态', dataIndex: 'status', key: 'status', width: 100 },
  { title: '进度', dataIndex: 'progress', key: 'progress', width: 130 },
  { title: '说明', dataIndex: 'message', key: 'message', ellipsis: true },
  { title: '开始时间', dataIndex: 'started_at', key: 'started_at', width: 160 },
  { title: '完成时间', dataIndex: 'finished_at', key: 'finished_at', width: 160 },
]

const chunkColumns = [
  { title: '序号', dataIndex: 'chunk_index', key: 'chunk_index', width: 80 },
  { title: '页码', dataIndex: 'page_number', key: 'page_number', width: 80 },
  { title: '字数', dataIndex: 'token_count', key: 'token_count', width: 90 },
  { title: '正文片段', dataIndex: 'content', key: 'content', ellipsis: true },
]

const mentionColumns = [
  { title: '类型', dataIndex: 'entity_type', key: 'entity_type', width: 100 },
  { title: '实体', dataIndex: 'entity_name', key: 'entity_name', width: 180 },
  { title: '次数', dataIndex: 'frequency', key: 'frequency', width: 80 },
  { title: '证据', dataIndex: 'evidence_text', key: 'evidence_text', ellipsis: true },
]

const relationColumns = [
  { title: '来源', dataIndex: 'source_name', key: 'source_name', width: 160 },
  { title: '关系', dataIndex: 'relation_type', key: 'relation_type', width: 120 },
  { title: '目标', dataIndex: 'target_name', key: 'target_name', width: 160 },
  { title: '权重', dataIndex: 'weight', key: 'weight', width: 80 },
]

const candidateColumns = [
  { title: '类型', dataIndex: 'candidate_type', key: 'candidate_type', width: 90 },
  { title: '候选项', dataIndex: 'name', key: 'name', width: 180 },
  { title: '关系/目标', dataIndex: 'target_name', key: 'target_name', width: 220 },
  { title: '置信度', dataIndex: 'confidence', key: 'confidence', width: 90 },
  { title: '依据', dataIndex: 'reason', key: 'reason', width: 220, ellipsis: true },
  { title: '证据', dataIndex: 'evidence_text', key: 'evidence_text', ellipsis: true },
]

onMounted(fetchDetail)
</script>

<template>
  <div>
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:20px">
      <Button @click="router.push('/documents')"><ArrowLeftOutlined /> 返回列表</Button>
      <Space>
        <Button :loading="previewLoading" @click="openPreview"><EyeOutlined /> 预览 PDF</Button>
        <Button @click="openEdit"><EditOutlined /> 编辑</Button>
        <Button
          type="primary"
          :disabled="!detail || !['uploaded','parse_failed'].includes(detail.status)"
          @click="handleParse"
        ><PlayCircleOutlined /> 启动解析</Button>
        <Button danger @click="handleDelete"><DeleteOutlined /> 删除</Button>
        <Button @click="fetchDetail"><ReloadOutlined /></Button>
      </Space>
    </div>

    <Spin :spinning="loading">
      <template v-if="detail">
        <Card title="基本信息" :bordered="false" style="margin-bottom:16px">
          <Descriptions bordered :column="2" size="small">
            <DescriptionsItem label="标题">{{ detail.title }}</DescriptionsItem>
            <DescriptionsItem label="状态"><StatusTag :status="detail.status" /></DescriptionsItem>
            <DescriptionsItem label="文献类型">{{ DOC_TYPE_LABELS[detail.document_type] }}</DescriptionsItem>
            <DescriptionsItem label="语言">{{ LANGUAGE_LABELS[detail.language] }}</DescriptionsItem>
            <DescriptionsItem label="原始文件名">{{ detail.original_filename }}</DescriptionsItem>
            <DescriptionsItem label="来源">{{ detail.source ?? '-' }}</DescriptionsItem>
            <DescriptionsItem label="上传时间">{{ fmt(detail.created_at) }}</DescriptionsItem>
            <DescriptionsItem label="作者" :span="2">
              <Space wrap>
                <Tag v-for="a in detail.authors" :key="a" color="blue">{{ a }}</Tag>
                <span v-if="!detail.authors.length">-</span>
              </Space>
            </DescriptionsItem>
            <DescriptionsItem label="机构" :span="2">
              <Space wrap>
                <Tag v-for="i in detail.institutions" :key="i" color="green">{{ i }}</Tag>
                <span v-if="!detail.institutions.length">-</span>
              </Space>
            </DescriptionsItem>
            <DescriptionsItem label="关键词" :span="2">
              <Space wrap>
                <Tag v-for="k in detail.keywords" :key="k" color="geekblue">{{ k }}</Tag>
                <span v-if="!detail.keywords.length">-</span>
              </Space>
            </DescriptionsItem>
            <DescriptionsItem v-if="detail.abstract" label="摘要" :span="2">
              <div style="white-space:pre-wrap;max-height:120px;overflow-y:auto">{{ detail.abstract }}</div>
            </DescriptionsItem>
            <DescriptionsItem v-if="detail.description" label="描述" :span="2">{{ detail.description }}</DescriptionsItem>
          </Descriptions>
        </Card>

        <Card v-if="detail.file_object" title="文件信息" :bordered="false" style="margin-bottom:16px">
          <Descriptions bordered :column="2" size="small">
            <DescriptionsItem label="文件大小">{{ fmtSize(detail.file_object.file_size) }}</DescriptionsItem>
            <DescriptionsItem label="文件类型">{{ detail.file_object.content_type ?? '-' }}</DescriptionsItem>
            <DescriptionsItem label="扩展名">{{ detail.file_object.extension ?? '-' }}</DescriptionsItem>
            <DescriptionsItem label="存储状态">
              <Tag :color="detail.file_object.storage_status === 'uploaded' ? 'success' : 'error'">
                {{ detail.file_object.storage_status === 'uploaded' ? '已存储' : '已删除' }}
              </Tag>
            </DescriptionsItem>
            <DescriptionsItem label="MinIO Bucket">{{ detail.file_object.bucket }}</DescriptionsItem>
            <DescriptionsItem label="Object Key">
              <span style="font-family:monospace;font-size:12px;word-break:break-all">
                {{ detail.file_object.object_name }}
              </span>
            </DescriptionsItem>
            <DescriptionsItem label="SHA256" :span="2">
              <span style="font-family:monospace;font-size:12px">{{ detail.file_object.content_hash ?? '-' }}</span>
            </DescriptionsItem>
          </Descriptions>
        </Card>

        <Card title="解析任务" :bordered="false" style="margin-bottom:16px">
          <Table :data-source="detail.parsing_tasks" :columns="taskColumns" row-key="id" size="small" :pagination="false">
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'task_type'">{{ TASK_TYPE_LABELS[record.task_type] || record.task_type }}</template>
              <template v-else-if="column.key === 'status'"><StatusTag :status="record.status" type="task" /></template>
              <template v-else-if="column.key === 'progress'"><Progress :percent="record.progress" size="small" /></template>
              <template v-else-if="column.key === 'started_at'">{{ fmt(record.started_at) }}</template>
              <template v-else-if="column.key === 'finished_at'">{{ fmt(record.finished_at) }}</template>
            </template>
          </Table>
        </Card>

        <Card title="解析结果" :bordered="false" style="margin-bottom:16px">
          <Row :gutter="16" style="margin-bottom:16px">
            <Col :span="6"><Tag color="blue">切片 {{ knowledge?.chunks.length || 0 }}</Tag></Col>
            <Col :span="6"><Tag color="green">实体 {{ knowledge?.mentions.length || 0 }}</Tag></Col>
            <Col :span="6"><Tag color="purple">关系 {{ knowledge?.relations.length || 0 }}</Tag></Col>
            <Col :span="6"><Tag color="orange">候选 {{ knowledge?.candidates?.length || 0 }}</Tag></Col>
          </Row>

          <Table
            :data-source="knowledge?.mentions || []"
            :columns="mentionColumns"
            row-key="id"
            size="small"
            :pagination="{ pageSize: 6 }"
            style="margin-bottom:16px"
          >
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'entity_type'">
                <Tag color="blue">{{ ENTITY_TYPE_LABELS[record.entity_type] || record.entity_type }}</Tag>
              </template>
            </template>
          </Table>

          <Table
            :data-source="knowledge?.relations || []"
            :columns="relationColumns"
            row-key="id"
            size="small"
            :pagination="{ pageSize: 6 }"
            style="margin-bottom:16px"
          >
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'relation_type'">
                <Tag color="green">{{ RELATION_TYPE_LABELS[record.relation_type] || record.relation_type }}</Tag>
              </template>
            </template>
          </Table>

          <Table
            :data-source="knowledge?.candidates || []"
            :columns="candidateColumns"
            row-key="id"
            size="small"
            :pagination="{ pageSize: 6 }"
            style="margin-bottom:16px"
          >
            <template #title>候选抽取结果（未入正式图谱）</template>
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'candidate_type'">
                <Tag :color="record.candidate_type === 'entity' ? 'blue' : 'orange'">
                  {{ record.candidate_type === 'entity' ? '实体' : '关系' }}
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
                  <Tag color="green" style="margin-left:6px">
                    {{ RELATION_TYPE_LABELS[record.relation_type] || record.relation_type }}
                  </Tag>
                </span>
              </template>
              <template v-else-if="column.key === 'target_name'">
                <span v-if="record.candidate_type === 'relation'">{{ record.target_name }}</span>
                <span v-else>-</span>
              </template>
              <template v-else-if="column.key === 'confidence'">
                <Tag :color="record.confidence >= 75 ? 'green' : record.confidence >= 60 ? 'orange' : 'default'">
                  {{ record.confidence }}
                </Tag>
              </template>
            </template>
          </Table>

          <Table
            :data-source="knowledge?.chunks || []"
            :columns="chunkColumns"
            row-key="id"
            size="small"
            :pagination="{ pageSize: 5 }"
          />
        </Card>
      </template>
    </Spin>

    <!-- PDF 预览 Drawer -->
    <Drawer v-model:open="previewVisible" title="PDF 预览" placement="right" :width="820" destroy-on-close>
      <PdfPreview v-if="previewUrl" :url="previewUrl" />
    </Drawer>

    <!-- 编辑 Modal -->
    <Modal v-model:open="editVisible" title="编辑元数据" width="700px" :confirm-loading="editLoading" @ok="submitEdit">
      <Form :model="editForm" layout="vertical">
        <Row :gutter="16">
          <Col :span="24"><FormItem label="标题"><Input v-model:value="editForm.title" /></FormItem></Col>
          <Col :span="12">
            <FormItem label="文献类型">
              <Select v-model:value="editForm.document_type" style="width:100%">
                <SelectOption value="paper">论文</SelectOption>
                <SelectOption value="project_report">项目报告</SelectOption>
                <SelectOption value="course_material">课程资料</SelectOption>
                <SelectOption value="tool_doc">工具文档</SelectOption>
                <SelectOption value="book_chapter">图书章节</SelectOption>
                <SelectOption value="case_study">案例资料</SelectOption>
                <SelectOption value="other">其他</SelectOption>
              </Select>
            </FormItem>
          </Col>
          <Col :span="12">
            <FormItem label="语言">
              <Select v-model:value="editForm.language" style="width:100%">
                <SelectOption value="zh">中文</SelectOption>
                <SelectOption value="en">英文</SelectOption>
                <SelectOption value="mixed">中英混合</SelectOption>
                <SelectOption value="unknown">未知</SelectOption>
              </Select>
            </FormItem>
          </Col>
          <Col :span="12"><FormItem label="作者（逗号分隔）"><Input v-model:value="editForm.authors" /></FormItem></Col>
          <Col :span="12"><FormItem label="机构（逗号分隔）"><Input v-model:value="editForm.institutions" /></FormItem></Col>
          <Col :span="12"><FormItem label="来源"><Input v-model:value="editForm.source" /></FormItem></Col>
          <Col :span="24"><FormItem label="关键词（逗号分隔）"><Input v-model:value="editForm.keywords" /></FormItem></Col>
          <Col :span="24"><FormItem label="摘要"><Input.TextArea v-model:value="editForm.abstract" :rows="4" /></FormItem></Col>
          <Col :span="24"><FormItem label="描述"><Input.TextArea v-model:value="editForm.description" :rows="2" /></FormItem></Col>
        </Row>
      </Form>
    </Modal>
  </div>
</template>
