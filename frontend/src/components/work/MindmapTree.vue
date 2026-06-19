<script setup lang="ts">
export interface MindmapNode {
  topic: string
  children?: MindmapNode[]
}

const props = withDefaults(defineProps<{ node: MindmapNode; depth?: number }>(), { depth: 0 })

const PALETTE = [
  'var(--brand-accent)',
  '#A48AC7',
  '#7B9EC7',
  '#D4836A',
]

function bgForDepth(d: number): string {
  const c = PALETTE[d % PALETTE.length]
  return `color-mix(in srgb, ${c} 12%, transparent)`
}
</script>

<template>
  <div class="mm-node">
    <div class="mm-topic" :style="{ borderColor: PALETTE[props.depth % PALETTE.length], background: bgForDepth(props.depth) }">
      {{ props.node.topic }}
    </div>
    <div v-if="props.node.children && props.node.children.length > 0" class="mm-children">
      <MindmapTree
        v-for="(child, i) in props.node.children"
        :key="i"
        :node="child"
        :depth="props.depth + 1"
      />
    </div>
  </div>
</template>

<style scoped>
.mm-node {
  position: relative;
  margin: 3px 0 3px 16px;
  border-left: 1.5px solid var(--brand-border);
  padding-left: 12px;
}
.mm-topic {
  display: inline-block;
  padding: 5px 10px;
  border-radius: 6px;
  font-size: 13px;
  font-weight: 500;
  color: var(--brand-ink-primary);
  border: 1px solid;
  line-height: 1.4;
  max-width: 200px;
  word-break: break-word;
}
.mm-children {
  margin-top: 2px;
}
</style>
