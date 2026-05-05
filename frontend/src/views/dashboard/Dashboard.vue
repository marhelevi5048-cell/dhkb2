<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Button, Card, Col, Row, Statistic, Spin, Typography } from 'ant-design-vue'
import {
  BookOutlined, CloudServerOutlined, FileTextOutlined,
  ProjectOutlined, SyncOutlined, CheckCircleOutlined, UploadOutlined,
} from '@ant-design/icons-vue'
import { documentApi } from '@/api/document'
import type { DocumentStats } from '@/types/document'

const router = useRouter()
const loading = ref(false)
const stats = ref<DocumentStats>({
  total: 0, paper: 0, project_report: 0,
  pending_parse: 0, parsed: 0, file_count: 0,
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

onMounted(fetchStats)
</script>

<template>
  <div>
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:24px">
      <div>
        <Typography.Title :level="3" style="margin:0">平台总览</Typography.Title>
        <Typography.Text type="secondary">数字人文技术与工具知识库 · 文献资源库</Typography.Text>
      </div>
      <Button type="primary" @click="router.push('/documents/upload')">
        <UploadOutlined /> 上传文献
      </Button>
    </div>

    <Spin :spinning="loading">
      <Row :gutter="[16, 16]">
        <Col :xs="24" :sm="12" :md="8" :lg="4">
          <Card :bordered="false" style="border-radius:8px;background:linear-gradient(135deg,#667eea,#764ba2)">
            <Statistic
              title="文献总数"
              :value="stats.total"
              :value-style="{ color: '#fff', fontSize: '32px', fontWeight: 700 }"
              :title-style="{ color: 'rgba(255,255,255,.85)', fontSize: '14px' }"
            >
              <template #prefix><BookOutlined style="color:#fff;margin-right:4px" /></template>
            </Statistic>
          </Card>
        </Col>
        <Col :xs="24" :sm="12" :md="8" :lg="4">
          <Card :bordered="false" style="border-radius:8px;background:linear-gradient(135deg,#f093fb,#f5576c)">
            <Statistic
              title="论文数量"
              :value="stats.paper"
              :value-style="{ color: '#fff', fontSize: '32px', fontWeight: 700 }"
              :title-style="{ color: 'rgba(255,255,255,.85)', fontSize: '14px' }"
            >
              <template #prefix><FileTextOutlined style="color:#fff;margin-right:4px" /></template>
            </Statistic>
          </Card>
        </Col>
        <Col :xs="24" :sm="12" :md="8" :lg="4">
          <Card :bordered="false" style="border-radius:8px;background:linear-gradient(135deg,#4facfe,#00f2fe)">
            <Statistic
              title="项目报告"
              :value="stats.project_report"
              :value-style="{ color: '#fff', fontSize: '32px', fontWeight: 700 }"
              :title-style="{ color: 'rgba(255,255,255,.85)', fontSize: '14px' }"
            >
              <template #prefix><ProjectOutlined style="color:#fff;margin-right:4px" /></template>
            </Statistic>
          </Card>
        </Col>
        <Col :xs="24" :sm="12" :md="8" :lg="4">
          <Card :bordered="false" style="border-radius:8px;background:linear-gradient(135deg,#fa709a,#fee140)">
            <Statistic
              title="待解析"
              :value="stats.pending_parse"
              :value-style="{ color: '#fff', fontSize: '32px', fontWeight: 700 }"
              :title-style="{ color: 'rgba(255,255,255,.85)', fontSize: '14px' }"
            >
              <template #prefix><SyncOutlined style="color:#fff;margin-right:4px" /></template>
            </Statistic>
          </Card>
        </Col>
        <Col :xs="24" :sm="12" :md="8" :lg="4">
          <Card :bordered="false" style="border-radius:8px;background:linear-gradient(135deg,#43e97b,#38f9d7)">
            <Statistic
              title="已解析"
              :value="stats.parsed"
              :value-style="{ color: '#fff', fontSize: '32px', fontWeight: 700 }"
              :title-style="{ color: 'rgba(255,255,255,.85)', fontSize: '14px' }"
            >
              <template #prefix><CheckCircleOutlined style="color:#fff;margin-right:4px" /></template>
            </Statistic>
          </Card>
        </Col>
        <Col :xs="24" :sm="12" :md="8" :lg="4">
          <Card :bordered="false" style="border-radius:8px;background:linear-gradient(135deg,#30cfd0,#330867)">
            <Statistic
              title="存储文件数"
              :value="stats.file_count"
              :value-style="{ color: '#fff', fontSize: '32px', fontWeight: 700 }"
              :title-style="{ color: 'rgba(255,255,255,.85)', fontSize: '14px' }"
            >
              <template #prefix><CloudServerOutlined style="color:#fff;margin-right:4px" /></template>
            </Statistic>
          </Card>
        </Col>
      </Row>
    </Spin>

    <Row :gutter="[16, 16]" style="margin-top:24px">
      <Col :span="24">
        <Card title="快速入口" :bordered="false">
          <Row :gutter="16">
            <Col :span="6">
              <Card hoverable style="text-align:center;cursor:pointer" @click="router.push('/documents/upload')">
                <UploadOutlined style="font-size:32px;color:#1890ff" />
                <div style="margin-top:8px;font-weight:600">上传文献</div>
                <div style="color:#999;font-size:12px">支持 PDF、DOCX 等格式</div>
              </Card>
            </Col>
            <Col :span="6">
              <Card hoverable style="text-align:center;cursor:pointer" @click="router.push('/documents')">
                <BookOutlined style="font-size:32px;color:#52c41a" />
                <div style="margin-top:8px;font-weight:600">文献列表</div>
                <div style="color:#999;font-size:12px">管理所有文献资源</div>
              </Card>
            </Col>
            <Col :span="6">
              <Card hoverable style="text-align:center;cursor:pointer" @click="router.push('/parsing/tasks')">
                <SyncOutlined style="font-size:32px;color:#fa8c16" />
                <div style="margin-top:8px;font-weight:600">解析任务</div>
                <div style="color:#999;font-size:12px">查看文档解析进度</div>
              </Card>
            </Col>
            <Col :span="6">
              <Card hoverable style="text-align:center;cursor:pointer" @click="router.push('/system')">
                <CloudServerOutlined style="font-size:32px;color:#722ed1" />
                <div style="margin-top:8px;font-weight:600">系统状态</div>
                <div style="color:#999;font-size:12px">数据库与存储健康</div>
              </Card>
            </Col>
          </Row>
        </Card>
      </Col>
    </Row>

    <Card
      title="后续扩展规划"
      :bordered="false"
      style="margin-top:16px"
    >
      <Row :gutter="16">
        <Col :span="6">
          <Card size="small" style="background:#f6f8fa;border:none">
            <div style="font-weight:600;color:#1890ff;margin-bottom:4px">📄 第二阶段</div>
            <div style="font-size:12px;color:#555">文档解析与切片</div>
            <div style="font-size:11px;color:#999;margin-top:4px">PyMuPDF · Unstructured · LangChain Splitter</div>
          </Card>
        </Col>
        <Col :span="6">
          <Card size="small" style="background:#f6f8fa;border:none">
            <div style="font-weight:600;color:#52c41a;margin-bottom:4px">🔬 第三阶段</div>
            <div style="font-size:12px;color:#555">知识实体抽取</div>
            <div style="font-size:11px;color:#999;margin-top:4px">方法·技术·工具·理论·研究问题</div>
          </Card>
        </Col>
        <Col :span="6">
          <Card size="small" style="background:#f6f8fa;border:none">
            <div style="font-weight:600;color:#fa8c16;margin-bottom:4px">🕸 第四阶段</div>
            <div style="font-size:12px;color:#555">知识图谱构建</div>
            <div style="font-size:11px;color:#999;margin-top:4px">Neo4j · 文献图谱 · 方法-工具图谱</div>
          </Card>
        </Col>
        <Col :span="6">
          <Card size="small" style="background:#f6f8fa;border:none">
            <div style="font-weight:600;color:#722ed1;margin-bottom:4px">🤖 第五阶段</div>
            <div style="font-size:12px;color:#555">GraphRAG + Agent</div>
            <div style="font-size:11px;color:#999;margin-top:4px">课程问答·课题方案·工具推荐</div>
          </Card>
        </Col>
      </Row>
    </Card>
  </div>
</template>
