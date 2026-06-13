<template>
  <span class="stream-text">
    <MarkdownRenderer :content="text" />
    <span v-if="streaming" class="cursor">|</span>
  </span>
</template>

<script setup>
import MarkdownRenderer from './MarkdownRenderer.vue'

const props = defineProps({
  text: { type: String, default: '' },
  streaming: { type: Boolean, default: false }
})
</script>

<style scoped>
.stream-text {
  display: inline;
}
.cursor {
  display: inline-block;
  animation: blink 1s step-end infinite;
  color: #409eff;
  font-weight: 300;
}
@keyframes blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0; }
}
</style>
