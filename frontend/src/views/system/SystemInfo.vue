<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { Badge, Button, Card, Col, Descriptions, DescriptionsItem, Row, Spin, Tag, Typography } from 'ant-design-vue'
import { ReloadOutlined } from '@ant-design/icons-vue'
import { get } from '@/api/request'

interface HealthData {
  status: string
  app: string
  env: string
  database: string
  minio: string
}

const loading = ref(false)
const health = ref<HealthData | null>(null)
const error = ref('')

const fetchHealth = async () => {
  loading.value = true
  error.value = ''
  try {
    const res = await get<HealthData>('/api/v1/health')
    health.value = res.data
  } catch (e: unknown) {
    error.value = String(e)
  } finally {
    loading.value = false
  }
}

const statusColor = (s: string) => {
  if (s === 'connected' || s === 'ok') return 'success'
  if (s === 'disconnected') return 'error'
  return 'warning'
}

onMounted(fetchHealth)
</script>

<template>
  <div>
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:20px">
      <Typography.Title :level="4" style="margin:0">系统状态</Typography.Title>
      <Button @click="fetchHealth"><ReloadOutlined /> 刷新</Button>
    </div>

    <Spin :spinning="loading">
      <Row :gutter="16">
        <Col :span="12">
          <Card title="服务健康检查" :bordered="false">
            <template v-if="health">
              <Descriptions :column="1" bordered size="small">
                <DescriptionsItem label="整体状态">
                  <Badge
                    :status="health.status === 'ok' ? 'success' : 'warning'"
                    :text="health.status === 'ok' ? '正常' : '部分降级'"
                  />
                </DescriptionsItem>
                <DescriptionsItem label="应用名称">{{ health.app }}</DescriptionsItem>
                <DescriptionsItem label="运行环境">
                  <Tag :color="health.env === 'production' ? 'red' : 'blue'">{{ health.env }}</Tag>
                </DescriptionsItem>
                <DescriptionsItem label="PostgreSQL">
                  <Badge
                    :status="health.database === 'connected' ? 'success' : 'error'"
                    :text="health.database === 'connected' ? '已连接' : '连接失败'"
                  />
                </DescriptionsItem>
                <DescriptionsItem label="MinIO">
                  <Badge
                    :status="health.minio === 'connected' ? 'success' : 'error'"
                    :text="health.minio === 'connected' ? '已连接' : '连接失败'"
                  />
                </DescriptionsItem>
              </Descriptions>
            </template>
            <div v-else-if="error" style="color:red">{{ error }}</div>
          </Card>
        </Col>
        <Col :span="12">
          <Card title="技术栈" :bordered="false">
            <Descriptions :column="1" bordered size="small">
              <DescriptionsItem label="后端框架">FastAPI + Python 3.11</DescriptionsItem>
              <DescriptionsItem label="ORM">SQLAlchemy 2.x + Alembic</DescriptionsItem>
              <DescriptionsItem label="数据库">PostgreSQL 16</DescriptionsItem>
              <DescriptionsItem label="文件存储">MinIO</DescriptionsItem>
              <DescriptionsItem label="AI 框架">LangChain（占位）</DescriptionsItem>
              <DescriptionsItem label="前端框架">Vue3 + TypeScript + Vite</DescriptionsItem>
              <DescriptionsItem label="UI 组件库">Ant Design Vue 4</DescriptionsItem>
            </Descriptions>
          </Card>
        </Col>
      </Row>

      <Card title="后续扩展组件（预留）" :bordered="false" style="margin-top:16px">
        <Row :gutter="16">
          <Col :span="8">
            <Card size="small" style="background:#fffbe6;border-color:#ffe58f">
              <div style="font-weight:600">文档解析</div>
              <div style="font-size:12px;color:#666;margin-top:4px">
                PyMuPDF · pdfplumber · Unstructured · Apache Tika · OCR
              </div>
            </Card>
          </Col>
          <Col :span="8">
            <Card size="small" style="background:#f6ffed;border-color:#b7eb8f">
              <div style="font-weight:600">向量化存储</div>
              <div style="font-size:12px;color:#666;margin-top:4px">
                PGVector · Chroma · LangChain Embeddings
              </div>
            </Card>
          </Col>
          <Col :span="8">
            <Card size="small" style="background:#f9f0ff;border-color:#d3adf7">
              <div style="font-weight:600">知识图谱</div>
              <div style="font-size:12px;color:#666;margin-top:4px">
                Neo4j · GraphRAG · Agent 服务
              </div>
            </Card>
          </Col>
        </Row>
      </Card>
    </Spin>
  </div>
</template>
