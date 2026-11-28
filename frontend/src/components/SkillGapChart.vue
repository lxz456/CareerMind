<template>
  <skill-coverage-panel :data="data" />
</template>
<script setup>
import SkillCoveragePanel from './SkillCoveragePanel.vue'
defineProps({ data: { type: Object, default: () => ({}) } })
</script>
