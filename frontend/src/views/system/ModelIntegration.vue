<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import {
  Alert,
  Badge,
  Button,
  Card,
  Col,
  Descriptions,
  DescriptionsItem,
  Form,
  FormItem,
  Input,
  InputNumber,
  Row,
  Select,
  SelectOption,
  Space,
  Spin,
  Tag,
  Typography,
  message,
} from 'ant-design-vue'
import { CheckCircleOutlined, CloudServerOutlined, ReloadOutlined, SaveOutlined } from '@ant-design/icons-vue'
import { systemApi, type LlmConfig, type LlmConfigPayload } from '@/api/system'

const loading = ref(false)
const saving = ref(false)
const testing = ref(false)
const config = ref<LlmConfig | null>(null)
const testMessage = ref('')
const testOk = ref<boolean | null>(null)

const form = reactive<LlmConfigPayload>({
  provider: 'deepseek',
  api_key: '',
  base_url: 'https://api.deepseek.com',
  model: 'deepseek-v4-flash',
  temperature: 0.2,
  max_tokens: 4096,
  thinking: undefined,
  reasoning_effort: undefined,
})

const providerPresets: Record<string, { label: string; base_url: string; model: string }> = {
  deepseek: {
    label: 'DeepSeek',
    base_url: 'https://api.deepseek.com',
    model: 'deepseek-v4-flash',
  },
  openai: {
    label: 'OpenAI',
    base_url: 'https://api.openai.com/v1',
    model: 'gpt-4o-mini',
  },
  claude: {
    label: 'Claude',
    base_url: 'https://api.anthropic.com/v1',
    model: 'claude-sonnet-4-5',
  },
  gemini: {
    label: 'Gemini',
    base_url: 'https://generativelanguage.googleapis.com/v1beta/openai',
    model: 'gemini-2.5-flash',
  },
  qwen: {
    label: '通义千问',
    base_url: 'https://dashscope.aliyuncs.com/compatible-mode/v1',
    model: 'qwen-plus',
  },
  kimi: {
    label: 'Kimi',
    base_url: 'https://api.moonshot.cn/v1',
    model: 'kimi-latest',
  },
  openai_compatible: {
    label: '自定义 OpenAI-compatible',
    base_url: '',
    model: '',
  },
}

const providerEnabled = computed(() => form.provider !== 'none')

const status = computed(() => {
  if (!config.value?.enabled) return { status: 'default' as const, text: '未启用' }
  if (config.value.configured) return { status: 'success' as const, text: '已接入' }
  return { status: 'warning' as const, text: '未填写 API Key' }
})

const handleProviderChange = (provider: unknown) => {
  if (typeof provider !== 'string') return
  const preset = providerPresets[provider]
  if (!preset) return
  form.base_url = preset.base_url
  form.model = preset.model
}

const loadConfig = async () => {
  loading.value = true
  try {
    const res = await systemApi.llmConfig()
    config.value = res.data
    form.provider = res.data.provider === 'none' ? 'deepseek' : res.data.provider
    form.api_key = ''
    form.base_url = res.data.base_url || 'https://api.deepseek.com'
    form.model = res.data.model || 'deepseek-v4-flash'
    form.temperature = res.data.temperature ?? 0.2
    form.max_tokens = res.data.max_tokens ?? 4096
    form.thinking = res.data.thinking || undefined
    form.reasoning_effort = res.data.reasoning_effort || undefined
  } finally {
    loading.value = false
  }
}

const currentPayload = (): LlmConfigPayload => ({
  provider: form.provider,
  api_key: form.api_key?.trim() || undefined,
  base_url: form.base_url,
  model: form.model,
  temperature: Number(form.temperature ?? 0.2),
  max_tokens: Number(form.max_tokens ?? 4096),
  thinking: form.thinking || undefined,
  reasoning_effort: form.reasoning_effort || undefined,
})

const testConnection = async () => {
  testing.value = true
  testMessage.value = ''
  testOk.value = null
  try {
    const res = await systemApi.testLlmConfig(currentPayload())
    testOk.value = res.data.ok
    testMessage.value = res.data.message
    if (res.data.ok) message.success(res.data.message)
    else message.warning(res.data.message)
  } finally {
    testing.value = false
  }
}

const saveConfig = async () => {
  saving.value = true
  try {
    const res = await systemApi.saveLlmConfig(currentPayload())
    config.value = res.data
    form.api_key = ''
    message.success('模型接入配置已保存')
  } finally {
    saving.value = false
  }
}

onMounted(loadConfig)
</script>

<template>
  <div class="model-page">
    <div class="page-head">
      <div>
        <Typography.Title :level="4" style="margin:0">模型接入</Typography.Title>
        <p>选择外部大模型服务，用于后续增强推荐方案生成和文献知识抽取。</p>
      </div>
      <Button @click="loadConfig" :loading="loading"><ReloadOutlined /> 刷新</Button>
    </div>

    <Spin :spinning="loading">
      <Row :gutter="16">
        <Col :span="9">
          <Card title="当前状态" :bordered="false">
            <Descriptions :column="1" bordered size="small">
              <DescriptionsItem label="接入状态">
                <Badge :status="status.status" :text="status.text" />
              </DescriptionsItem>
              <DescriptionsItem label="Provider">
                <Tag :color="config?.provider === 'deepseek' ? 'blue' : 'default'">
                  {{ config?.provider || 'none' }}
                </Tag>
              </DescriptionsItem>
              <DescriptionsItem label="模型">
                {{ config?.model || '-' }}
              </DescriptionsItem>
              <DescriptionsItem label="API Key">
                {{ config?.masked_api_key || '未保存' }}
              </DescriptionsItem>
              <DescriptionsItem label="Base URL">
                {{ config?.base_url || '-' }}
              </DescriptionsItem>
            </Descriptions>

            <Alert
              style="margin-top:14px"
              type="warning"
              show-icon
              message="安全说明"
              description="API Key 会保存到后端 backend/.env，本页面只显示脱敏结果。不要把 .env 提交到 GitHub。"
            />
          </Card>
        </Col>

        <Col :span="15">
          <Card :bordered="false">
            <template #title>
              <Space><CloudServerOutlined /> 接入配置</Space>
            </template>

            <Form layout="vertical">
              <Row :gutter="14">
                <Col :span="12">
                  <FormItem label="模型服务">
                    <Select v-model:value="form.provider" @change="handleProviderChange">
                      <SelectOption value="deepseek">DeepSeek</SelectOption>
                      <SelectOption value="openai">OpenAI</SelectOption>
                      <SelectOption value="claude">Claude</SelectOption>
                      <SelectOption value="gemini">Gemini</SelectOption>
                      <SelectOption value="qwen">通义千问</SelectOption>
                      <SelectOption value="kimi">Kimi</SelectOption>
                      <SelectOption value="openai_compatible">自定义 OpenAI-compatible</SelectOption>
                      <SelectOption value="none">暂不启用</SelectOption>
                    </Select>
                  </FormItem>
                </Col>
                <Col :span="12">
                  <FormItem label="模型">
                    <Input
                      v-model:value="form.model"
                      :disabled="!providerEnabled"
                      placeholder="例如 deepseek-v4-flash / qwen-plus / kimi-latest"
                    />
                  </FormItem>
                </Col>
              </Row>

              <FormItem label="API Key">
                <Input.Password
                  v-model:value="form.api_key"
                  :disabled="!providerEnabled"
                  placeholder="粘贴所选服务的 API Key；留空保存时会保留已有 key"
                  autocomplete="off"
                />
              </FormItem>

              <FormItem label="Base URL">
                <Input v-model:value="form.base_url" :disabled="!providerEnabled" />
              </FormItem>

              <Row :gutter="14">
                <Col :span="8">
                  <FormItem label="Temperature">
                    <InputNumber
                      v-model:value="form.temperature"
                      :disabled="!providerEnabled"
                      :min="0"
                      :max="2"
                      :step="0.1"
                      style="width:100%"
                    />
                  </FormItem>
                </Col>
                <Col :span="8">
                  <FormItem label="Max Tokens">
                    <InputNumber
                      v-model:value="form.max_tokens"
                      :disabled="!providerEnabled"
                      :min="256"
                      :max="32768"
                      :step="256"
                      style="width:100%"
                    />
                  </FormItem>
                </Col>
                <Col :span="8">
                  <FormItem label="Thinking">
                    <Select v-model:value="form.thinking" :disabled="!providerEnabled" allow-clear>
                      <SelectOption value="enabled">enabled</SelectOption>
                      <SelectOption value="disabled">disabled</SelectOption>
                    </Select>
                  </FormItem>
                </Col>
              </Row>

              <FormItem label="Reasoning Effort">
                <Select v-model:value="form.reasoning_effort" :disabled="!providerEnabled" allow-clear>
                  <SelectOption value="low">low</SelectOption>
                  <SelectOption value="medium">medium</SelectOption>
                  <SelectOption value="high">high</SelectOption>
                </Select>
              </FormItem>

              <Alert
                v-if="testMessage"
                :type="testOk ? 'success' : 'warning'"
                show-icon
                :message="testMessage"
                :description="testOk ? '连接测试通过后，还需要点击“保存并接入模型”，系统才会把配置写入后端 .env。' : undefined"
                style="margin-bottom:14px"
              />

              <Space>
                <Button @click="testConnection" :loading="testing" :disabled="!providerEnabled">
                  <CheckCircleOutlined /> 测试连接
                </Button>
                <Button type="primary" @click="saveConfig" :loading="saving">
                  <SaveOutlined /> 保存并接入模型
                </Button>
              </Space>
            </Form>
          </Card>
        </Col>
      </Row>
    </Spin>
  </div>
</template>

<style scoped>
.model-page {
  color: #1f2d3d;
}

.page-head {
  align-items: flex-start;
  display: flex;
  justify-content: space-between;
  margin-bottom: 16px;
}

.page-head p {
  color: #607184;
  margin: 6px 0 0;
}
</style>
