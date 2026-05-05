<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  Alert, Button, Card, Col, Form, FormItem, Input,
  message, Progress, Row, Select, SelectOption, Space, Tag,
} from 'ant-design-vue'
import { InboxOutlined, ThunderboltOutlined } from '@ant-design/icons-vue'
import { documentApi } from '@/api/document'
import type { DocumentType, DocumentUploadParams, Language } from '@/types/document'

const router = useRouter()
const uploading = ref(false)
const uploadProgress = ref(0)
const detectingMetadata = ref(false)
const metadataMessage = ref('')
const duplicateWarning = ref('')
const fileList = ref<{ name: string; size: number } | null>(null)
const uploadInputRef = ref<HTMLInputElement | null>(null)

const form = reactive({
  title: '',
  document_type: 'other' as DocumentType,
  language: 'unknown' as Language,
  authors: '',
  institutions: '',
  keywords: '',
  source: '',
  description: '',
})

const selectedFile = ref<File | null>(null)
const isDragging = ref(false)

const joinList = (items?: string[] | null) => (items || []).filter(Boolean).join(', ')

const applyMetadataPreview = (data: {
  title: string | null
  document_type: DocumentType
  language: Language
  authors: string[]
  institutions: string[]
  keywords: string[]
  source: string | null
  description: string | null
  confidence: string
  warnings: string[]
}) => {
  if (data.title) form.title = data.title
  if (data.document_type) form.document_type = data.document_type
  if (data.language) form.language = data.language
  form.authors = joinList(data.authors)
  form.institutions = joinList(data.institutions)
  form.keywords = joinList(data.keywords)
  form.source = data.source ?? ''
  form.description = data.description ?? ''

  const confidenceLabel = data.confidence === 'high' ? '较高' : data.confidence === 'medium' ? '中等' : '较低'
  metadataMessage.value = `已自动识别元数据，可信度：${confidenceLabel}`
  if (data.warnings.length) {
    metadataMessage.value += `；${data.warnings[0]}`
  }
}

const detectMetadata = async (file: File) => {
  detectingMetadata.value = true
  metadataMessage.value = ''
  try {
    const res = await documentApi.previewMetadata(file)
    applyMetadataPreview(res.data)
  } catch {
    metadataMessage.value = '自动识别失败，可以手动填写元数据后继续提交。'
  } finally {
    detectingMetadata.value = false
  }
}

const triggerFileInput = () => {
  uploadInputRef.value?.click()
}

const acceptFile = (file: File) => {
  const allowedTypes = [
    'application/pdf',
    'application/msword',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'text/plain',
    'text/markdown',
  ]
  const allowedExts = /\.(pdf|doc|docx|txt|md)$/i
  const isAllowed = allowedTypes.includes(file.type) || allowedExts.test(file.name)
  if (!isAllowed) {
    message.error('仅支持 PDF、DOC、DOCX、TXT、MD 格式')
    return false
  }
  if (file.size > 100 * 1024 * 1024) {
    message.error('文件大小不能超过 100MB')
    return false
  }
  return true
}

const setSelectedFile = (file: File) => {
  selectedFile.value = file
  fileList.value = { name: file.name, size: file.size }
  form.title = ''
  form.document_type = 'other'
  form.language = 'unknown'
  form.authors = ''
  form.institutions = ''
  form.keywords = ''
  form.source = ''
  form.description = ''
  detectMetadata(file)
}

const handleFileChange = (e: Event) => {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return

  if (!acceptFile(file)) {
    input.value = ''
    return
  }

  setSelectedFile(file)
  input.value = ''
}

const handleDragEnter = () => {
  isDragging.value = true
}

const handleDragLeave = (e: DragEvent) => {
  const current = e.currentTarget as HTMLElement
  const related = e.relatedTarget as Node | null
  if (!related || !current.contains(related)) {
    isDragging.value = false
  }
}

const handleDrop = (e: DragEvent) => {
  isDragging.value = false
  const file = e.dataTransfer?.files?.[0]
  if (!file) return
  if (!acceptFile(file)) return
  setSelectedFile(file)
}

const removeFile = () => {
  selectedFile.value = null
  fileList.value = null
  metadataMessage.value = ''
}

const handleSubmit = async () => {
  if (!selectedFile.value) {
    message.warning('请先选择文件')
    return
  }
  duplicateWarning.value = ''
  uploading.value = true
  uploadProgress.value = 0

  const params: DocumentUploadParams = {
    file: selectedFile.value,
    ...form,
  }

  try {
    const res = await documentApi.upload(params, (p) => {
      uploadProgress.value = p
    })
    if (res.data.duplicated) {
      duplicateWarning.value = `该文件已存在（标题：${res.data.document.title}），已返回已有记录。`
      setTimeout(() => {
        router.push(`/documents/${res.data.document.id}`)
      }, 1500)
    } else {
      message.success('文献上传成功！')
      setTimeout(() => {
        router.push(`/documents/${res.data.document.id}`)
      }, 800)
    }
  } finally {
    uploading.value = false
  }
}
</script>

<template>
  <div style="max-width: 900px; margin: 0 auto">
    <Card title="上传文献" :bordered="false">
      <Alert
        v-if="duplicateWarning"
        type="warning"
        :message="duplicateWarning"
        show-icon
        style="margin-bottom: 20px"
      />

      <Form :model="form" layout="vertical" @finish="handleSubmit">
        <!-- 拖拽上传区 -->
        <Card
          :bordered="true"
          :class="{ 'upload-drop-active': isDragging }"
          style="margin-bottom: 24px; background: #fafafa; cursor: pointer"
          title="选择文件"
          @click="triggerFileInput"
          @dragenter.prevent="handleDragEnter"
          @dragover.prevent="isDragging = true"
          @dragleave.prevent="handleDragLeave"
          @drop.prevent.stop="handleDrop"
        >
          <!-- 隐藏的原生文件输入 -->
          <input
            ref="uploadInputRef"
            type="file"
            name="file"
            accept=".pdf,.doc,.docx,.txt,.md,application/pdf,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain,text/markdown"
            style="display: none"
            @change="handleFileChange"
          />

          <div style="text-align: center; padding: 20px 0">
            <p style="font-size: 48px; color: #1890ff; margin: 0">
              <InboxOutlined />
            </p>
            <p style="font-size: 16px; color: #262626; margin: '16px 0 8px'">
              点击或拖拽文件到此区域上传
            </p>
            <p style="font-size: 13px; color: #8c8c8c; margin: 0">
              支持 PDF、DOC、DOCX、TXT、MD，单文件不超过 100MB
            </p>
          </div>

          <div v-if="fileList" style="margin-top: 16px">
            <Alert
              type="success"
              :message="`已选择: ${fileList.name} (${(fileList.size / 1024 / 1024).toFixed(2)} MB)`"
              show-icon
              closable
              @close="removeFile"
            />
          </div>
        </Card>

        <Alert
          v-if="detectingMetadata || metadataMessage"
          :type="metadataMessage.includes('失败') ? 'warning' : 'info'"
          show-icon
          style="margin-bottom: 20px"
        >
          <template #message>
            <Space>
              <ThunderboltOutlined />
              <span>{{ detectingMetadata ? '正在自动识别标题、作者、关键词等元数据...' : metadataMessage }}</span>
            </Space>
          </template>
        </Alert>

        <!-- 元数据表单 -->
        <Card :bordered="true" title="文献元数据" style="margin-bottom: 24px">
          <Row :gutter="24">
            <Col :span="24">
              <FormItem label="文献标题">
                <Input v-model:value="form.title" placeholder="留空则使用文件名" />
              </FormItem>
            </Col>
            <Col :span="12">
              <FormItem label="文献类型">
                <Select v-model:value="form.document_type" style="width: 100%">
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
                <Select v-model:value="form.language" style="width: 100%">
                  <SelectOption value="zh">中文</SelectOption>
                  <SelectOption value="en">英文</SelectOption>
                  <SelectOption value="mixed">中英混合</SelectOption>
                  <SelectOption value="unknown">未知</SelectOption>
                </Select>
              </FormItem>
            </Col>
            <Col :span="12">
              <FormItem label="作者（多个用逗号分隔）">
                <Input v-model:value="form.authors" placeholder="如：张三, 李四" />
              </FormItem>
            </Col>
            <Col :span="12">
              <FormItem label="机构（多个用逗号分隔）">
                <Input v-model:value="form.institutions" placeholder="如：北京大学, 清华大学" />
              </FormItem>
            </Col>
            <Col :span="12">
              <FormItem label="来源">
                <Input v-model:value="form.source" placeholder="如：期刊、项目名称、课程名称" />
              </FormItem>
            </Col>
            <Col :span="24">
              <FormItem label="关键词（多个用逗号分隔）">
                <Input v-model:value="form.keywords" placeholder="如：数字人文, 知识图谱, NLP" />
              </FormItem>
            </Col>
            <Col :span="24">
              <FormItem label="简介描述">
                <Input.TextArea
                  v-model:value="form.description"
                  :rows="3"
                  placeholder="可填写文献的简要描述（非摘要）"
                />
              </FormItem>
            </Col>
          </Row>
        </Card>

        <!-- 上传进度 -->
        <div v-if="uploading" style="margin-bottom: 16px">
          <div style="display: flex; align-items: center; gap: 12px">
            <span style="font-size: 13px; color: #595959">上传进度</span>
            <Progress
              :percent="uploadProgress"
              :status="uploadProgress === 100 ? 'success' : 'active'"
              style="flex: 1"
            />
          </div>
        </div>

        <div style="display: flex; gap: 12px">
          <Button
            type="primary"
            html-type="button"
            :loading="uploading"
            :disabled="detectingMetadata"
            size="large"
            @click="handleSubmit"
          >
            {{ uploading ? `上传中 ${uploadProgress}%` : '提交上传' }}
          </Button>
          <Button size="large" @click="router.back()">取消</Button>
        </div>
      </Form>
    </Card>
  </div>
</template>

<style scoped>
.upload-drop-active {
  border-color: #1677ff !important;
  background: #e6f4ff !important;
  box-shadow: 0 0 0 2px rgba(22, 119, 255, 0.12);
}
</style>
