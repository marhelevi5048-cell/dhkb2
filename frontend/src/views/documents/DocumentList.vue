<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  Button, Card, Col, Form, FormItem, Input, message, Modal,
  Pagination, Row, Select, SelectOption, Space, Table, Tooltip,
} from 'ant-design-vue'
import {
  DeleteOutlined, EditOutlined, EyeOutlined,
  PlayCircleOutlined, ReloadOutlined, UploadOutlined,
} from '@ant-design/icons-vue'
import StatusTag from '@/components/StatusTag.vue'
import { documentApi } from '@/api/document'
import type { DocumentItem, DocumentListQuery } from '@/types/document'
import { DOC_TYPE_LABELS, LANGUAGE_LABELS } from '@/utils/labels'

const router = useRouter()

const loading = ref(false)
const dataSource = ref<DocumentItem[]>([])
const total = ref(0)
const query = reactive<DocumentListQuery>({
  page: 1,
  page_size: 20,
  keyword: '',
  document_type: '',
  language: '',
  status: '',
  sort_by: 'created_at',
  sort_order: 'desc',
})

const columns = [
  { title: '标题', dataIndex: 'title', key: 'title', ellipsis: true, width: 220 },
  { title: '原始文件名', dataIndex: 'original_filename', key: 'original_filename', ellipsis: true, width: 180 },
  { title: '类型', dataIndex: 'document_type', key: 'document_type', width: 110 },
  { title: '语言', dataIndex: 'language', key: 'language', width: 80 },
  { title: '状态', dataIndex: 'status', key: 'status', width: 110 },
  { title: '上传时间', dataIndex: 'created_at', key: 'created_at', width: 160 },
  { title: '操作', key: 'action', width: 200, fixed: 'right' as const },
]

const fetchData = async () => {
  loading.value = true
  try {
    const res = await documentApi.list(query)
    dataSource.value = res.data.items
    total.value = res.data.total
  } finally {
    loading.value = false
  }
}

const onSearch = () => {
  query.page = 1
  fetchData()
}

const onReset = () => {
  query.keyword = ''
  query.document_type = ''
  query.language = ''
  query.status = ''
  query.page = 1
  fetchData()
}

const onPageChange = (page: number, size: number) => {
  query.page = page
  query.page_size = size
  fetchData()
}

const handleDelete = (record: DocumentItem | Record<string, any>) => {
  Modal.confirm({
    title: '确认删除',
    content: `确定要删除文献《${record.title}》吗？`,
    okType: 'danger',
    onOk: async () => {
      await documentApi.remove(record.id)
      message.success('删除成功')
      fetchData()
    },
  })
}

const handleParse = async (record: DocumentItem | Record<string, any>) => {
  try {
    await documentApi.parse(record.id)
    message.success('解析任务已触发')
    fetchData()
  } catch {
    // error already shown by interceptor
  }
}

const formatDate = (dateStr: string) => {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN', { hour12: false })
}

onMounted(fetchData)
</script>

<template>
  <div>
    <Card class="search-card" :bordered="false">
      <Form layout="inline" :model="query" @finish="onSearch">
        <Row :gutter="[16, 12]" style="width: 100%">
          <Col :span="6">
            <FormItem label="关键词">
              <Input v-model:value="query.keyword" placeholder="搜索标题" allow-clear />
            </FormItem>
          </Col>
          <Col :span="4">
            <FormItem label="类型">
              <Select v-model:value="query.document_type" style="width: 130px" allow-clear placeholder="全部">
                <SelectOption value="">全部</SelectOption>
                <SelectOption v-for="(label, val) in DOC_TYPE_LABELS" :key="val" :value="val">{{ label }}</SelectOption>
              </Select>
            </FormItem>
          </Col>
          <Col :span="4">
            <FormItem label="语言">
              <Select v-model:value="query.language" style="width: 110px" allow-clear placeholder="全部">
                <SelectOption value="">全部</SelectOption>
                <SelectOption v-for="(label, val) in LANGUAGE_LABELS" :key="val" :value="val">{{ label }}</SelectOption>
              </Select>
            </FormItem>
          </Col>
          <Col :span="4">
            <FormItem label="状态">
              <Select v-model:value="query.status" style="width: 120px" allow-clear placeholder="全部">
                <SelectOption value="">全部</SelectOption>
                <SelectOption value="uploaded">已上传</SelectOption>
                <SelectOption value="parsing">解析中</SelectOption>
                <SelectOption value="parsed">已解析</SelectOption>
                <SelectOption value="parse_failed">解析失败</SelectOption>
              </Select>
            </FormItem>
          </Col>
          <Col :span="6" style="display: flex; align-items: flex-end; gap: 8px; padding-bottom: 4px">
            <Button type="primary" html-type="submit">搜索</Button>
            <Button @click="onReset">重置</Button>
            <Button @click="fetchData"><ReloadOutlined />刷新</Button>
            <Button type="primary" @click="router.push('/documents/upload')">
              <UploadOutlined />上传文献
            </Button>
          </Col>
        </Row>
      </Form>
    </Card>

    <Card :bordered="false" style="margin-top: 16px">
      <Table
        :data-source="dataSource"
        :columns="columns"
        :loading="loading"
        row-key="id"
        :pagination="false"
        :scroll="{ x: 1200 }"
      >
        <template #bodyCell="{ column, record }">
          <template v-if="column.key === 'document_type'">
            {{ DOC_TYPE_LABELS[record.document_type] || record.document_type }}
          </template>
          <template v-else-if="column.key === 'language'">
            {{ LANGUAGE_LABELS[record.language] || record.language }}
          </template>
          <template v-else-if="column.key === 'status'">
            <StatusTag :status="record.status" />
          </template>
          <template v-else-if="column.key === 'created_at'">
            {{ formatDate(record.created_at) }}
          </template>
          <template v-else-if="column.key === 'action'">
            <Space size="small">
              <Tooltip title="查看详情">
                <Button type="link" size="small" @click="router.push(`/documents/${record.id}`)">
                  <EyeOutlined />
                </Button>
              </Tooltip>
              <Tooltip title="编辑">
                <Button type="link" size="small" @click="router.push(`/documents/${record.id}`)">
                  <EditOutlined />
                </Button>
              </Tooltip>
              <Tooltip title="启动解析">
                <Button
                  type="link"
                  size="small"
                  :disabled="!['uploaded', 'parse_failed'].includes(record.status)"
                  @click="handleParse(record)"
                >
                  <PlayCircleOutlined />
                </Button>
              </Tooltip>
              <Tooltip title="删除">
                <Button type="link" danger size="small" @click="handleDelete(record)">
                  <DeleteOutlined />
                </Button>
              </Tooltip>
            </Space>
          </template>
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
  </div>
</template>

<style scoped>
.search-card :deep(.ant-form-item) {
  margin-bottom: 0;
}
</style>
