<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Button, Card, Col, Row, Spin } from 'ant-design-vue'
import {
  BookOutlined,
  CheckCircleOutlined,
  CloudServerOutlined,
  DatabaseOutlined,
  FileTextOutlined,
  ProjectOutlined,
  ShareAltOutlined,
  SyncOutlined,
  ToolOutlined,
  UploadOutlined,
} from '@ant-design/icons-vue'
import { documentApi } from '@/api/document'
import type { DocumentStats } from '@/types/document'

const router = useRouter()
const loading = ref(false)
const stats = ref<DocumentStats>({
  total: 0,
  paper: 0,
  project_report: 0,
  pending_parse: 0,
  parsed: 0,
  file_count: 0,
})

const fetchStats = async () => {
  loading.value = true
  try {
    const res = await documentApi.stats()
    stats.value = res.data
  } finally {
    loading.value = false
  }
}

const statCards = computed(() => [
  { label: '文献总数', value: stats.value.total, icon: BookOutlined, color: 'blue' },
  { label: '论文数量', value: stats.value.paper, icon: FileTextOutlined, color: 'cyan' },
  { label: '项目报告', value: stats.value.project_report, icon: ProjectOutlined, color: 'indigo' },
  { label: '待解析', value: stats.value.pending_parse, icon: SyncOutlined, color: 'orange' },
  { label: '已解析', value: stats.value.parsed, icon: CheckCircleOutlined, color: 'green' },
  { label: '存储文件', value: stats.value.file_count, icon: CloudServerOutlined, color: 'violet' },
])

const quickLinks = [
  {
    title: '上传文献',
    detail: '导入 PDF、DOCX、TXT 等研究材料',
    icon: UploadOutlined,
    path: '/documents/upload',
  },
  {
    title: '管理文献',
    detail: '查看元数据、解析状态和详情',
    icon: BookOutlined,
    path: '/documents',
  },
  {
    title: '解析任务',
    detail: '跟踪文本抽取与知识抽取进度',
    icon: ToolOutlined,
    path: '/parsing/tasks',
  },
  {
    title: '知识图谱',
    detail: '浏览实体、关系与证据片段',
    icon: ShareAltOutlined,
    path: '/knowledge',
  },
]

const workflowSteps = [
  { number: '1', title: '文献入库', detail: '保存原始文件与基础元数据' },
  { number: '2', title: '正文解析', detail: '提取文本、切片并进入知识抽取' },
  { number: '3', title: '图谱与推荐', detail: '沉淀实体关系，支持选型问答' },
]

const roadmapItems = [
  { title: '文档解析与切片', detail: 'PyMuPDF / Unstructured / TextSplitter' },
  { title: '知识实体抽取', detail: '方法、技术、工具、理论与场景' },
  { title: '知识图谱构建', detail: 'GraphRAG / 证据链 / 关系推理' },
  { title: '智能 Agent', detail: '课程问答、课题设计、工具推荐' },
]

onMounted(fetchStats)
</script>

<template>
  <div class="dashboard-page">
    <Spin :spinning="loading">
      <section class="hero-panel">
        <div>
          <div class="eyebrow">DIGITAL HUMANITIES KNOWLEDGE BASE</div>
          <h2>数字人文技术与工具知识库</h2>
          <p>汇聚文献资源、知识抽取、图谱浏览与工具选型推荐，形成可持续扩展的研究辅助工作台。</p>
        </div>
        <Button type="primary" size="large" class="hero-action" @click="router.push('/documents/upload')">
          <UploadOutlined /> 上传文献
        </Button>
      </section>

      <Row :gutter="[16, 16]" class="stats-row">
        <Col v-for="card in statCards" :key="card.label" :xs="24" :sm="12" :md="8" :lg="4">
          <Card :bordered="false" class="stat-card" :class="`stat-${card.color}`">
            <div class="stat-icon"><component :is="card.icon" /></div>
            <div class="stat-label">{{ card.label }}</div>
            <div class="stat-value">{{ card.value }}</div>
            <div class="stat-watermark" />
          </Card>
        </Col>
      </Row>

      <Row :gutter="[16, 16]" class="workspace-row">
        <Col :xs="24" :lg="16">
          <Card title="快捷入口" :bordered="false" class="panel-card">
            <Row :gutter="[14, 14]">
              <Col v-for="item in quickLinks" :key="item.title" :xs="24" :md="12">
                <button class="quick-card" type="button" @click="router.push(item.path)">
                  <span class="quick-icon"><component :is="item.icon" /></span>
                  <span>
                    <strong>{{ item.title }}</strong>
                    <small>{{ item.detail }}</small>
                  </span>
                </button>
              </Col>
            </Row>
          </Card>
        </Col>

        <Col :xs="24" :lg="8">
          <Card title="工作流状态" :bordered="false" class="panel-card workflow-card">
            <div v-for="step in workflowSteps" :key="step.number" class="workflow-step">
              <div class="workflow-number">{{ step.number }}</div>
              <div>
                <strong>{{ step.title }}</strong>
                <p>{{ step.detail }}</p>
              </div>
            </div>
          </Card>
        </Col>
      </Row>

      <Card title="后续扩展规划" :bordered="false" class="panel-card roadmap-card">
        <Row :gutter="[14, 14]">
          <Col v-for="item in roadmapItems" :key="item.title" :xs="24" :md="12" :lg="6">
            <div class="roadmap-item">
              <strong>{{ item.title }}</strong>
              <span>{{ item.detail }}</span>
            </div>
          </Col>
        </Row>
      </Card>
    </Spin>
  </div>
</template>

<style scoped>
.dashboard-page {
  color: #102033;
}

.hero-panel {
  align-items: center;
  background: #eaf7fc;
  border: 1px solid #cfe2ec;
  border-radius: 8px;
  display: flex;
  gap: 24px;
  justify-content: space-between;
  margin-bottom: 18px;
  min-height: 170px;
  padding: 30px 34px;
}

.eyebrow {
  color: #087bb8;
  font-size: 13px;
  font-weight: 800;
  letter-spacing: 0;
  margin-bottom: 12px;
}

.hero-panel h2 {
  color: #102033;
  font-size: 34px;
  font-weight: 800;
  line-height: 1.2;
  margin: 0 0 12px;
}

.hero-panel p {
  color: #5d7188;
  font-size: 15px;
  line-height: 1.8;
  margin: 0;
  max-width: 720px;
}

.hero-action {
  background: #0d97d5;
  border-color: #0d97d5;
  border-radius: 7px;
  font-weight: 700;
  min-width: 128px;
}

.stats-row {
  margin-bottom: 18px;
}

.stat-card {
  border: 1px solid #d9e7f1;
  border-radius: 8px;
  box-shadow: 0 8px 18px rgba(31, 60, 84, 0.05);
  height: 186px;
  overflow: hidden;
  position: relative;
}

.stat-card :deep(.ant-card-body) {
  padding: 26px;
}

.stat-icon {
  align-items: center;
  border-radius: 7px;
  color: #fff;
  display: flex;
  font-size: 22px;
  height: 42px;
  justify-content: center;
  margin-bottom: 18px;
  width: 42px;
}

.stat-label {
  color: #6b7b8e;
  font-size: 14px;
  margin-bottom: 12px;
}

.stat-value {
  color: #102033;
  font-size: 32px;
  font-weight: 800;
  line-height: 1;
  position: relative;
  z-index: 1;
}

.stat-watermark {
  background: #e7f4fb;
  border-radius: 50%;
  bottom: -42px;
  height: 110px;
  position: absolute;
  right: -22px;
  width: 110px;
}

.stat-blue .stat-icon,
.stat-cyan .stat-icon {
  background: #1097d6;
}

.stat-indigo .stat-icon,
.stat-violet .stat-icon {
  background: #2f63ee;
}

.stat-orange .stat-icon {
  background: #e68100;
}

.stat-green .stat-icon {
  background: #10a579;
}

.workspace-row {
  margin-bottom: 18px;
}

.panel-card {
  border: 1px solid #d9e7f1;
  border-radius: 8px;
  box-shadow: 0 8px 18px rgba(31, 60, 84, 0.05);
}

.panel-card :deep(.ant-card-head) {
  border-bottom: 1px solid #d9e7f1;
  min-height: 50px;
}

.panel-card :deep(.ant-card-head-title) {
  color: #102033;
  font-size: 18px;
  font-weight: 800;
}

.quick-card {
  align-items: center;
  background: #fff;
  border: 1px solid #d9e7f1;
  border-radius: 8px;
  cursor: pointer;
  display: flex;
  gap: 16px;
  min-height: 126px;
  padding: 22px 26px;
  text-align: left;
  transition: border-color 0.2s, box-shadow 0.2s, transform 0.2s;
  width: 100%;
}

.quick-card:hover {
  border-color: #79c7ee;
  box-shadow: 0 10px 20px rgba(16, 151, 214, 0.1);
  transform: translateY(-1px);
}

.quick-icon {
  align-items: center;
  background: #dff4ff;
  border: 1px solid #b9e4fa;
  border-radius: 8px;
  color: #087bb8;
  display: flex;
  flex: 0 0 auto;
  font-size: 23px;
  height: 46px;
  justify-content: center;
  width: 46px;
}

.quick-card strong,
.workflow-step strong,
.roadmap-item strong {
  color: #102033;
  display: block;
  font-size: 16px;
  font-weight: 800;
  margin-bottom: 6px;
}

.quick-card small,
.workflow-step p,
.roadmap-item span {
  color: #64778d;
  display: block;
  font-size: 14px;
  line-height: 1.7;
  margin: 0;
}

.workflow-card {
  min-height: 346px;
}

.workflow-step {
  border-bottom: 1px solid #dce8f0;
  display: grid;
  gap: 14px;
  grid-template-columns: 32px 1fr;
  padding: 18px 0;
}

.workflow-step:first-child {
  padding-top: 6px;
}

.workflow-step:last-child {
  border-bottom: 0;
  padding-bottom: 0;
}

.workflow-number {
  align-items: center;
  background: #1097d6;
  border-radius: 8px;
  color: #fff;
  display: flex;
  font-weight: 800;
  height: 30px;
  justify-content: center;
  width: 30px;
}

.roadmap-card {
  margin-bottom: 12px;
}

.roadmap-item {
  background: #f7fbfe;
  border: 1px solid #d9e7f1;
  border-radius: 8px;
  min-height: 102px;
  padding: 18px 20px;
}

@media (max-width: 900px) {
  .hero-panel {
    align-items: flex-start;
    flex-direction: column;
    padding: 24px;
  }

  .hero-panel h2 {
    font-size: 28px;
  }
}
</style>
