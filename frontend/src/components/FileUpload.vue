<script setup lang="ts">
import { computed, ref } from 'vue'
import { Alert, Progress } from 'ant-design-vue'
import { InboxOutlined } from '@ant-design/icons-vue'

const props = withDefaults(defineProps<{
  accept?: string
  maxSize?: number // MB
  disabled?: boolean
}>(), {
  accept: '.pdf,.doc,.docx,.txt,.md',
  maxSize: 100,
  disabled: false,
})

const emit = defineEmits<{
  change: [file: File]
}>()

const inputRef = ref<HTMLInputElement | null>(null)
const selectedFile = ref<File | null>(null)
const error = ref('')

const fileSize = computed(() =>
  selectedFile.value ? (selectedFile.value.size / 1024 / 1024).toFixed(2) : '0',
)

const triggerInput = () => {
  if (!props.disabled) inputRef.value?.click()
}

const handleChange = (e: Event) => {
  error.value = ''
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return

  const [type, ext] = [file.type, file.name.split('.').pop()?.toLowerCase()]
  const allowedExts = props.accept.split(',').map((s) => s.trim().replace(/^\./, ''))
  const isAllowed =
    allowedExts.includes(ext!) ||
    props.accept.split(',').some((t) => t.includes(type))

  if (!isAllowed) {
    error.value = `不支持此文件类型，请上传 ${props.accept} 格式`
    input.value = ''
    return
  }

  if (file.size > props.maxSize * 1024 * 1024) {
    error.value = `文件大小不能超过 ${props.maxSize}MB`
    input.value = ''
    return
  }

  selectedFile.value = file
  emit('change', file)
  input.value = ''
}

const removeFile = () => {
  selectedFile.value = null
  error.value = ''
}

defineExpose({ file: selectedFile })
</script>

<template>
  <div class="file-upload-wrapper">
    <div
      class="upload-dragger"
      :class="{ disabled }"
      @click="triggerInput"
    >
      <input
        ref="inputRef"
        type="file"
        :accept="accept"
        style="display: none"
        @change="handleChange"
      />
      <div style="text-align: center; padding: 20px 0">
        <p style="font-size: 48px; color: #1890ff; margin: 0">
          <InboxOutlined />
        </p>
        <p style="font-size: 16px; color: #262626; margin: '16px 0 8px'">
          点击或拖拽文件到此处上传
        </p>
        <p style="font-size: 13px; color: #8c8c8c; margin: 0">
          支持 {{ accept }}，单个文件不超过 {{ maxSize }}MB
        </p>
      </div>

      <div v-if="selectedFile" style="margin-top: 16px; padding: 0 20px 20px">
        <Alert
          type="success"
          :message="`已选择: ${selectedFile.name} (${fileSize} MB)`"
          show-icon
          closable
          @close="removeFile"
        />
      </div>
    </div>

    <div v-if="error" style="margin-top: 8px">
      <Alert type="error" :message="error" show-icon />
    </div>
  </div>
</template>

<style scoped>
.upload-dragger {
  border: 1px dashed #d9d9d9;
  border-radius: 8px;
  background: #fafafa;
  cursor: pointer;
  transition: border-color 0.3s;
}
.upload-dragger:hover {
  border-color: #1890ff;
}
.upload-dragger.disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
</style>
