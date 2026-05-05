<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import {
  Layout,
  LayoutSider,
  LayoutHeader,
  LayoutContent,
  Menu,
  MenuItem,
  SubMenu,
  Typography,
} from 'ant-design-vue'
import {
  DashboardOutlined,
  FileTextOutlined,
  UploadOutlined,
  ToolOutlined,
  SettingOutlined,
  DatabaseOutlined,
  ShareAltOutlined,
  BulbOutlined,
  CheckCircleOutlined,
} from '@ant-design/icons-vue'

const router = useRouter()
const route = useRoute()
const collapsed = ref(false)

const selectedKeys = computed(() => {
  const path = route.path
  if (path === '/') return ['dashboard']
  if (path === '/documents/upload') return ['document-upload']
  if (path === '/documents/quality') return ['metadata-quality']
  if (path.startsWith('/documents')) return ['document-list']
  if (path.startsWith('/parsing')) return ['parsing-tasks']
  if (path.startsWith('/knowledge')) return ['knowledge']
  if (path.startsWith('/recommendation')) return ['recommendation']
  if (path.startsWith('/system')) return ['system']
  return []
})

const openKeys = ref<string[]>(['documents-group'])

const menuItems = [
  { key: 'dashboard', icon: DashboardOutlined, label: '平台总览', path: '/' },
  {
    key: 'documents-group',
    icon: DatabaseOutlined,
    label: '文献资源库',
    children: [
      { key: 'document-list', icon: FileTextOutlined, label: '文献列表', path: '/documents' },
      { key: 'document-upload', icon: UploadOutlined, label: '文献上传', path: '/documents/upload' },
      { key: 'metadata-quality', icon: CheckCircleOutlined, label: '元数据质检', path: '/documents/quality' },
    ],
  },
  { key: 'parsing-tasks', icon: ToolOutlined, label: '解析任务', path: '/parsing/tasks' },
  { key: 'knowledge', icon: ShareAltOutlined, label: '知识图谱', path: '/knowledge' },
  { key: 'recommendation', icon: BulbOutlined, label: '工具选型推荐', path: '/recommendation' },
  { key: 'system', icon: SettingOutlined, label: '系统信息', path: '/system' },
]

const navigate = (path: string) => router.push(path)
</script>

<template>
  <Layout style="min-height: 100vh">
    <LayoutSider
      v-model:collapsed="collapsed"
      collapsible
      :width="220"
      style="background: #001529"
    >
      <div class="logo" :class="{ collapsed }">
        <DatabaseOutlined style="font-size: 20px; color: #1890ff" />
        <span v-if="!collapsed" class="logo-text">数字人文知识库</span>
      </div>

      <Menu
        theme="dark"
        mode="inline"
        :selected-keys="selectedKeys"
        v-model:open-keys="openKeys"
      >
        <template v-for="item in menuItems" :key="item.key">
          <SubMenu v-if="item.children" :key="item.key">
            <template #icon><component :is="item.icon" /></template>
            <template #title>{{ item.label }}</template>
            <MenuItem
              v-for="child in item.children"
              :key="child.key"
              @click="navigate(child.path)"
            >
              <template #icon><component :is="child.icon" /></template>
              {{ child.label }}
            </MenuItem>
          </SubMenu>
          <MenuItem v-else :key="item.key" @click="navigate(item.path)">
            <template #icon><component :is="item.icon" /></template>
            {{ item.label }}
          </MenuItem>
        </template>
      </Menu>
    </LayoutSider>

    <Layout>
      <LayoutHeader
        style="
          background: #fff;
          padding: 0 24px;
          display: flex;
          align-items: center;
          box-shadow: 0 1px 4px rgba(0,21,41,.08);
          position: sticky;
          top: 0;
          z-index: 10;
        "
      >
        <Typography.Title :level="4" style="margin: 0; color: #1d1d1f; font-weight: 600">
          数字人文技术与工具知识库
        </Typography.Title>
      </LayoutHeader>

      <LayoutContent style="margin: 24px; min-height: calc(100vh - 112px)">
        <RouterView />
      </LayoutContent>
    </Layout>
  </Layout>
</template>

<style scoped>
.logo {
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  padding: 0 16px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  transition: all 0.3s;
}
.logo.collapsed {
  padding: 0;
}
.logo-text {
  color: #fff;
  font-size: 14px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
}
</style>
