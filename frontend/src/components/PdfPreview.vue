<script setup lang="ts">
defineProps<{ url: string }>()
</script>

<template>
  <div class="pdf-preview">
    <iframe
      :src="url"
      width="100%"
      height="100%"
      style="border: none; min-height: 75vh"
      title="PDF 预览"
    />
  </div>
</template>
