<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  Layout,
  LayoutContent,
  LayoutHeader,
  LayoutSider,
  Menu,
  MenuItem,
  SubMenu,
} from 'ant-design-vue'
import {
  ApiOutlined,
  BulbOutlined,
  CheckCircleOutlined,
  DashboardOutlined,
  DatabaseOutlined,
  FileTextOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  SettingOutlined,
  ShareAltOutlined,
  ToolOutlined,
  UploadOutlined,
} from '@ant-design/icons-vue'

const router = useRouter()
const route = useRoute()
const collapsed = ref(false)

const routeMeta = computed(() => {
  const path = route.path
  if (path === '/') return { key: 'dashboard', title: '平台总览' }
  if (path === '/documents/upload') return { key: 'document-upload', title: '文献上传' }
  if (path === '/documents/quality') return { key: 'metadata-quality', title: '元数据质检' }
  if (path.startsWith('/documents')) return { key: 'document-list', title: '文献资源库' }
  if (path.startsWith('/parsing')) return { key: 'parsing-tasks', title: '解析任务' }
  if (path.startsWith('/knowledge')) return { key: 'knowledge', title: '知识图谱' }
  if (path.startsWith('/recommendation')) return { key: 'recommendation', title: '工具选型推荐' }
  if (path.startsWith('/system/model')) return { key: 'model-integration', title: '模型接入' }
  if (path.startsWith('/system')) return { key: 'system', title: '系统信息' }
  return { key: '', title: '工作台' }
})

const selectedKeys = computed(() => [routeMeta.value.key].filter(Boolean))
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
  { key: 'model-integration', icon: ApiOutlined, label: '模型接入', path: '/system/model' },
  { key: 'system', icon: SettingOutlined, label: '系统信息', path: '/system' },
]

const navigate = (path: string) => router.push(path)
</script>

<template>
  <Layout class="app-shell">
    <LayoutSider
      v-model:collapsed="collapsed"
      collapsible
      :trigger="null"
      :width="264"
      class="app-sidebar"
    >
      <div class="brand" :class="{ collapsed }">
        <div class="brand-mark"><DatabaseOutlined /></div>
        <div v-if="!collapsed" class="brand-copy">
          <div class="brand-title">DHKB</div>
          <div class="brand-subtitle">数字人文知识库</div>
        </div>
      </div>

      <Menu
        mode="inline"
        theme="light"
        :selected-keys="selectedKeys"
        v-model:open-keys="openKeys"
        class="side-menu"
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

      <button class="collapse-button" type="button" @click="collapsed = !collapsed">
        <MenuUnfoldOutlined v-if="collapsed" />
        <MenuFoldOutlined v-else />
      </button>
    </LayoutSider>

    <Layout class="main-shell">
      <LayoutHeader class="topbar">
        <div>
          <div class="workspace-label">DIGITAL HUMANITIES WORKSPACE</div>
          <h1>{{ routeMeta.title }}</h1>
        </div>
      </LayoutHeader>

      <LayoutContent class="content-shell">
        <RouterView />
      </LayoutContent>
    </Layout>
  </Layout>
</template>

<style scoped>
.app-shell {
  background: #f6f9fc;
  min-height: 100vh;
}

.app-sidebar {
  background: #f3f8fc !important;
  border-right: 1px solid #dbe7f0;
  box-shadow: none;
  min-height: 100vh;
  position: sticky;
  top: 0;
}

.brand {
  align-items: center;
  border-bottom: 1px solid #dbe7f0;
  display: flex;
  gap: 12px;
  height: 84px;
  padding: 0 18px;
}

.brand.collapsed {
  justify-content: center;
  padding: 0;
}

.brand-mark {
  align-items: center;
  border: 2px solid #1ec8b4;
  border-radius: 6px;
  color: #078b85;
  display: flex;
  flex: 0 0 auto;
  font-size: 22px;
  height: 40px;
  justify-content: center;
  width: 40px;
}

.brand-title {
  color: #122033;
  font-size: 17px;
  font-weight: 800;
  line-height: 1.2;
}

.brand-subtitle {
  color: #607184;
  font-size: 13px;
  margin-top: 2px;
}

.side-menu {
  background: transparent;
  border-inline-end: 0 !important;
  color: #2d4055;
  padding: 16px 10px;
}

.side-menu :deep(.ant-menu-item),
.side-menu :deep(.ant-menu-submenu-title) {
  border-radius: 6px;
  font-weight: 600;
  height: 44px;
  line-height: 44px;
  margin: 4px 0;
}

.side-menu :deep(.ant-menu-item-selected) {
  background: #e3e8ee;
  color: #1f3448;
}

.side-menu :deep(.ant-menu-item-selected::after) {
  display: none;
}

.side-menu :deep(.ant-menu-sub) {
  background: #eef4f8 !important;
  border-radius: 6px;
  margin: 4px 0 10px;
  padding: 6px 0;
}

.collapse-button {
  align-items: center;
  background: #edf4f8;
  border: 0;
  border-top: 1px solid #dbe7f0;
  bottom: 0;
  color: #6b7b8e;
  cursor: pointer;
  display: flex;
  font-size: 18px;
  height: 52px;
  justify-content: center;
  left: 0;
  position: absolute;
  width: 100%;
}

.main-shell {
  background: #f7fafc;
  min-width: 0;
}

.topbar {
  align-items: center;
  background: #fff;
  border-bottom: 1px solid #dbe7f0;
  box-shadow: none;
  display: flex;
  height: 86px;
  padding: 0 30px;
  position: sticky;
  top: 0;
  z-index: 10;
}

.workspace-label {
  color: #087bb8;
  font-size: 13px;
  font-weight: 800;
  letter-spacing: 0;
  line-height: 1.2;
  text-transform: uppercase;
}

.topbar h1 {
  color: #102033;
  font-size: 22px;
  font-weight: 800;
  line-height: 1.2;
  margin: 8px 0 0;
}

.content-shell {
  margin: 0 auto;
  max-width: 1240px;
  min-height: calc(100vh - 86px);
  padding: 40px 24px;
  width: 100%;
}

@media (max-width: 768px) {
  .app-sidebar {
    position: relative;
  }

  .topbar {
    padding: 0 18px;
  }

  .content-shell {
    padding: 24px 14px;
  }
}
</style>
