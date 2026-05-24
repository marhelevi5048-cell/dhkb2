import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      component: () => import('@/layouts/BasicLayout.vue'),
      children: [
        {
          path: '',
          name: 'Dashboard',
          component: () => import('@/views/dashboard/Dashboard.vue'),
        },
        {
          path: 'documents',
          name: 'DocumentList',
          component: () => import('@/views/documents/DocumentList.vue'),
        },
        {
          path: 'documents/upload',
          name: 'DocumentUpload',
          component: () => import('@/views/documents/DocumentUpload.vue'),
        },
        {
          path: 'documents/quality',
          name: 'MetadataQuality',
          component: () => import('@/views/documents/MetadataQuality.vue'),
        },
        {
          path: 'documents/:id',
          name: 'DocumentDetail',
          component: () => import('@/views/documents/DocumentDetail.vue'),
        },
        {
          path: 'parsing/tasks',
          name: 'ParsingTaskList',
          component: () => import('@/views/parsing/ParsingTaskList.vue'),
        },
        {
          path: 'knowledge',
          name: 'KnowledgeGraph',
          component: () => import('@/views/knowledge/KnowledgeGraph.vue'),
        },
        {
          path: 'recommendation',
          name: 'Recommendation',
          component: () => import('@/views/recommendation/Recommendation.vue'),
        },
        {
          path: 'system',
          name: 'SystemInfo',
          component: () => import('@/views/system/SystemInfo.vue'),
        },
        {
          path: 'system/model',
          name: 'ModelIntegration',
          component: () => import('@/views/system/ModelIntegration.vue'),
        },
      ],
    },
  ],
})

export default router
