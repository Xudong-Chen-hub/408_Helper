<script setup lang="ts">
import { ref, nextTick, watch, inject, computed, onMounted } from 'vue'
import { marked } from 'marked'
import { useToast } from '@/composables/useToast'
import { conversationsApi, type MsgRecord, type ConvRecord } from '@/api/conversations'

const props = defineProps<{ noteId: string }>()

const workStats = inject<{ sources: number; messages: number; studioFiles: number }>('workStats')
const toast = useToast()

interface Message {
  id: string; role: 'user' | 'assistant'
  content: string; citations?: { id: string; text: string; source: string }[]
  streaming?: boolean; timestamp: number
}
const messages = ref<Message[]>([])
const conversations = ref<ConvRecord[]>([])
const convId = ref<string | null>(null)
const loadingMessages = ref(false)
const showConvList = ref(false)
const renamingConvId = ref<string | null>(null)
const renameText = ref('')

function parseCitations(raw: string | null): { id: string; text: string; source: string }[] | undefined {
  if (!raw) return undefined
  try {
    const arr = JSON.parse(raw)
    if (!Array.isArray(arr)) return undefined
    // Normalize: backend stores "chunk_id", frontend uses "id"
    return arr.map((c: any) => ({
      id: c.chunk_id || c.id || '',
      text: c.text || '',
      source: c.source || '',
    }))
  } catch { return undefined }
}

async function loadConversations() {
  try {
    const list = await conversationsApi.list(props.noteId)
    conversations.value = list.conversations
  } catch { /* ignore */ }
}

async function loadMessages(cid: string) {
  loadingMessages.value = true
  try {
    const msgList = await conversationsApi.getMessages(cid)
    messages.value = msgList.messages.map((m: MsgRecord) => ({
      id: m.id, role: m.role as 'user' | 'assistant',
      content: m.content,
      citations: parseCitations(m.citations),
      timestamp: m.created_at ? new Date(m.created_at).getTime() : Date.now(),
    }))
  } catch {
    messages.value = []
  } finally {
    loadingMessages.value = false
  }
}

async function switchConv(cid: string) {
  convId.value = cid
  showConvList.value = false
  await loadMessages(cid)
  scrollToBottom(true)
}

async function newConv() {
  try {
    const conv = await conversationsApi.create(props.noteId)
    conversations.value.unshift(conv)
    convId.value = conv.id
    messages.value = []
    showConvList.value = false
  } catch {
    toast.error('创建对话失败')
  }
}

async function deleteConv(cid: string) {
  if (conversations.value.length <= 1) {
    toast.info('至少保留一个对话')
    return
  }
  try {
    await conversationsApi.delete(cid)
    conversations.value = conversations.value.filter(c => c.id !== cid)
    if (convId.value === cid) {
      const next = conversations.value[0]
      if (next) await switchConv(next.id)
    }
  } catch {
    toast.error('删除对话失败')
  }
}

function startRename(cid: string, currentTitle: string) {
  renamingConvId.value = cid
  renameText.value = currentTitle || ''
  nextTick(() => {
    const el = document.querySelector('.conv-rename-input') as HTMLInputElement
    el?.focus()
    el?.select()
  })
}

async function confirmRename(cid: string) {
  if (!renameText.value.trim()) return
  try {
    await conversationsApi.rename(cid, renameText.value.trim())
    const c = conversations.value.find(x => x.id === cid)
    if (c) c.title = renameText.value.trim()
  } catch { /* ignore */ }
  renamingConvId.value = null
}

async function initFirstConv() {
  await loadConversations()
  if (conversations.value.length > 0) {
    convId.value = conversations.value[0].id
    await loadMessages(conversations.value[0].id)
    scrollToBottom(true)
  }
  // If no conversations exist yet, leave convId null — send() will auto-create one
}

onMounted(() => { initFirstConv() })
watch(() => props.noteId, () => { initFirstConv() })

// Close conv list on outside click
if (typeof document !== 'undefined') {
  document.addEventListener('click', (e) => {
    const target = e.target as HTMLElement
    if (!target.closest('.cp-conv-selector')) showConvList.value = false
  })
}

// #1: sync stats
watch(() => messages.value.length, () => {
  if (workStats) workStats.messages = Math.floor(messages.value.length / 2)
}, { immediate: true })

const inputText = ref('')
const activeCitation = ref<string | null>(null)
const msgContainer = ref<HTMLElement | null>(null)
const userScrolledUp = ref(false)
const streamingMsgId = ref<string | null>(null)

function onScroll() {
  if (!msgContainer.value) return
  const el = msgContainer.value
  userScrolledUp.value = el.scrollTop + el.clientHeight < el.scrollHeight - 80
}

function scrollToBottom(force = false) {
  nextTick(() => {
    if (!msgContainer.value) return
    if (force || !userScrolledUp.value) {
      msgContainer.value.scrollTo({ top: msgContainer.value.scrollHeight, behavior: 'smooth' })
    }
  })
}

// #22: Auto-resize textarea
const textareaRef = ref<HTMLTextAreaElement | null>(null)
const inputFocused = ref(false)
function autoResize() {
  nextTick(() => {
    const el = textareaRef.value
    if (!el) return
    el.style.height = 'auto'
    el.style.height = Math.min(el.scrollHeight, 140) + 'px'
  })
}

async function send() {
  const text = inputText.value.trim()
  if (!text) return
  // Auto-create conversation if none exists
  if (!convId.value) {
    try {
      const conv = await conversationsApi.create(props.noteId)
      conversations.value.unshift(conv)
      convId.value = conv.id
    } catch {
      toast.error('创建对话失败')
      return
    }
  }
  messages.value.push({ id: Date.now().toString(), role: 'user', content: text, timestamp: Date.now() })
  inputText.value = ''
  userScrolledUp.value = false
  autoResize()

  const msgId = (Date.now() + 1).toString()
  streamingMsgId.value = msgId
  messages.value.push({ id: msgId, role: 'assistant', content: '', citations: undefined, streaming: true, timestamp: Date.now() })
  scrollToBottom(true)

  try {
    await conversationsApi.askStream(
      convId.value,
      text,
      (chunk: string) => {
        const msg = messages.value.find(m => m.id === msgId)
        if (!msg) return
        msg.content += chunk
        scrollToBottom()
      },
      (citations: unknown[]) => {
        const msg = messages.value.find(m => m.id === msgId)
        if (!msg) return
        msg.streaming = false
        msg.citations = (citations as Array<{ chunk_id: string; text: string; source: string }>).map(c => ({
          id: c.chunk_id, text: c.text, source: c.source,
        }))
        scrollToBottom()
      },
    )
  } catch {
    const msg = messages.value.find(m => m.id === msgId)
    if (!msg) return
    if (!msg.content) msg.content = '抱歉，后端服务暂时不可用。请确保 backend 已启动 (python run.py)。'
    msg.streaming = false
  } finally {
    // ALWAYS clear streaming state — enables next question
    streamingMsgId.value = null
    const msg = messages.value.find(m => m.id === msgId)
    if (msg && msg.streaming) msg.streaming = false
  }
}

// #17: Copy message
function copyMessage(msg: Message) {
  navigator.clipboard.writeText(msg.content).then(() => {
    toast.success('已复制到剪贴板')
  })
}

// #17: Regenerate
function regenerate() {
  // Remove last assistant message and re-send
  const msgs = messages.value
  if (msgs.length < 2) return
  const last = msgs[msgs.length - 1]
  if (last.role === 'assistant') {
    msgs.pop()
    // Re-send the last user message
    const lastUser = msgs[msgs.length - 1]
    if (lastUser?.role === 'user') {
      inputText.value = lastUser.content
      send()
    }
  }
}

// #23: Format timestamp
function fmtTime(ts: number): string {
  const diff = Date.now() - ts
  if (diff < 60000) return '刚刚'
  if (diff < 3600000) return `${Math.floor(diff / 60000)} 分钟前`
  if (diff < 86400000) return `${Math.floor(diff / 3600000)} 小时前`
  return new Date(ts).toLocaleDateString('zh-CN', { month:'short', day:'numeric', hour:'2-digit', minute:'2-digit' })
}

const isEmpty = computed(() => messages.value.length === 0)

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send() }
}

watch(() => messages.value.length, () => scrollToBottom(true))

function citeKey(msgId: string, citeId: string) {
  return `${msgId}::${citeId}`
}

function handleCiteClick(e: MouseEvent) {
  const citeEl = (e.target as HTMLElement).closest('.cp-inline-cite') as HTMLElement | null
  if (!citeEl) return
  const citeId = citeEl.getAttribute('data-cite-id')
  const msgId = citeEl.getAttribute('data-msg-id')
  if (!citeId || !msgId) return
  const key = citeKey(msgId, citeId)
  activeCitation.value = activeCitation.value === key ? null : key
}

function renderContent(msg: Message): string {
  let html = marked(msg.content) as string
  if (!msg.citations || msg.citations.length === 0) return html
  html = html.replace(/\[(\d+)\]/g, (_, num: string) => {
    const idx = parseInt(num) - 1
    if (idx >= 0 && idx < msg.citations!.length) {
      const c = msg.citations![idx]
      return `<span class="cp-inline-cite" data-msg-id="${msg.id}" data-cite-id="${c.id}">[${num}]</span>`
    }
    return `[${num}]`
  })
  return html
}
</script>

<template>
  <div class="community-panel">
    <!-- #16: Conversation selector -->
    <div class="cp-conv-selector">
      <div class="cp-conv-current" @click.stop="showConvList = !showConvList">
        <span class="cp-conv-current-text">{{ conversations.find(c => c.id === convId)?.title || '新对话' }}</span>
        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="6 9 12 15 18 9"/></svg>
      </div>
      <div v-if="showConvList" class="cp-conv-dropdown" @click.stop>
        <div v-for="c in conversations" :key="c.id" class="cp-conv-item" :class="{ active: c.id === convId }">
          <div v-if="renamingConvId === c.id" class="cp-conv-rename-wrap">
            <input
              v-model="renameText"
              class="conv-rename-input"
              @keydown.enter="confirmRename(c.id)"
              @keydown.escape="renamingConvId = null"
              @blur="confirmRename(c.id)"
              @click.stop
            />
          </div>
          <span v-else class="cp-conv-item-title" @click="switchConv(c.id)">{{ c.title || '新对话' }}</span>
          <div class="cp-conv-item-actions">
            <button title="重命名" @click.stop="startRename(c.id, c.title || '')">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
            </button>
            <button title="删除" @click.stop="deleteConv(c.id)">
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
            </button>
          </div>
        </div>
        <button class="cp-conv-new-btn" @click="newConv">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
          新建对话
        </button>
      </div>
    </div>

    <!-- Empty state -->
    <div v-if="isEmpty" class="cp-empty-wrapper">
      <div class="cp-empty">
        <!-- #20: Minimal sonar-ripple logo -->
        <div class="cp-empty-logo">
          <svg width="72" height="72" viewBox="0 0 72 72" fill="none" xmlns="http://www.w3.org/2000/svg">
            <!-- Ripple 1 — outermost, delayed -->
            <circle cx="36" cy="36" r="4" stroke="var(--brand-accent)" stroke-width="1" opacity="0" class="cp-ripple cp-ripple-1" />
            <!-- Ripple 2 — middle -->
            <circle cx="36" cy="36" r="4" stroke="var(--brand-accent)" stroke-width="1.2" opacity="0" class="cp-ripple cp-ripple-2" />
            <!-- Ripple 3 — innermost, fastest -->
            <circle cx="36" cy="36" r="4" stroke="var(--brand-accent)" stroke-width="1" opacity="0" class="cp-ripple cp-ripple-3" />
            <!-- Core glow -->
            <circle cx="36" cy="36" r="12" fill="var(--brand-accent)" opacity="0.08" class="cp-core-glow" />
            <!-- Core ring -->
            <circle cx="36" cy="36" r="8" stroke="var(--brand-accent)" stroke-width="1.6" opacity="0.35" />
            <!-- Center dot -->
            <circle cx="36" cy="36" r="3" fill="var(--brand-accent)" opacity="0.55" class="cp-core-dot" />
          </svg>
        </div>
        <h3 class="cp-empty-title">让我们开始构建你的知识库</h3>
        <p class="cp-empty-desc">在左侧添加文档来源后，你可以在这里提问。AI 会基于你的文档内容给出有据可查的回答。</p>
        <div class="cp-suggestions">
          <span class="cp-sugg-label">试着这样问：</span>
          <button class="cp-sugg" @click="inputText = '总结这份文档的主要内容'">总结这份文档的主要内容</button>
          <button class="cp-sugg" @click="inputText = '文档中提到了哪些关键数据'">文档中提到了哪些关键数据</button>
          <button class="cp-sugg" @click="inputText = '这份合同有哪些需要注意的条款'">这份合同有哪些需要注意的条款</button>
        </div>
      </div>
    </div>

    <!-- Messages (scrollable) -->
    <div v-else ref="msgContainer" class="cp-messages" @scroll="onScroll">
      <div v-for="msg in messages" :key="msg.id" class="cp-msg-wrap" :class="msg.role">
        <div class="cp-msg" :class="msg.role">
          <div class="cp-msg-bubble" :class="{ streaming: msg.streaming }">
            <!-- Assistant: markdown + inline citations -->
            <div
              v-if="msg.role === 'assistant' && !msg.streaming"
              class="cp-msg-text md-render"
              v-html="renderContent(msg)"
              @click="handleCiteClick"
            ></div>
            <!-- User / streaming: plain text -->
            <div v-else class="cp-msg-text">
              {{ msg.content }}
              <span v-if="msg.streaming" class="cp-cursor" />
            </div>
          </div>
          <!-- #23: Timestamp -->
          <span class="cp-msg-time">{{ fmtTime(msg.timestamp) }}</span>
        </div>
        <!-- Citation popover -->
        <div v-if="msg.citations && msg.citations.length > 0" class="cp-cite-pop">
          <div
            v-for="c in msg.citations"
            v-show="activeCitation === citeKey(msg.id, c.id)"
            :key="c.id"
            class="cp-cite-card"
          >
            <div class="cp-cite-src">{{ c.source }}</div>
            <div class="cp-cite-txt">{{ c.text }}</div>
          </div>
        </div>

        <!-- #17: Action buttons on assistant messages (not streaming) -->
        <div v-if="msg.role === 'assistant' && !msg.streaming" class="cp-msg-actions">
          <button class="cp-msg-act" title="复制" @click="copyMessage(msg)">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
          </button>
          <button class="cp-msg-act" title="重新生成" @click="regenerate">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><polyline points="1 4 1 10 7 10"/><path d="M3.51 15a9 9 0 1 0 2.13-9.36L1 10"/></svg>
          </button>
        </div>
      </div>

      <!-- #18: Scroll-to-bottom floating button -->
      <button v-if="userScrolledUp" class="cp-scroll-bottom" @click="scrollToBottom(true)">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><polyline points="6 9 12 15 18 9"/></svg>
      </button>
    </div>

    <!-- Input -->
    <div class="cp-input-area">
      <div class="cp-input-wrap">
        <textarea
          ref="textareaRef"
          v-model="inputText"
          class="cp-input"
          placeholder="向你的文档提问..."
          rows="1"
          @keydown="onKeydown"
          @input="autoResize"
          @focus="inputFocused = true"
          @blur="inputFocused = false"
        />
        <button class="cp-send" :class="{ active: inputFocused || inputText.trim() }" @click="send" :disabled="!!streamingMsgId">
          <svg v-if="!streamingMsgId" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/></svg>
          <span v-else class="cp-stop-icon" />
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.community-panel {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: var(--brand-bg-surface) !important;
  border-radius: var(--panel-radius);
}

/* #16: Conversation selector */
.cp-conv-selector {
  position: relative;
  padding: 14px 28px 0;
  flex-shrink: 0;
  z-index: 5;
}
.cp-conv-current {
  display: flex; align-items: center; gap: 8px;
  padding: 8px 14px;
  border: 1px solid var(--brand-border);
  border-radius: 8px;
  cursor: pointer;
  transition: border-color 200ms;
  user-select: none;
}
.cp-conv-current:hover { border-color: var(--brand-accent); }
.cp-conv-current-text {
  flex: 1;
  font-size: 14px; font-weight: 500;
  color: var(--brand-ink-primary);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.cp-conv-dropdown {
  position: absolute; top: calc(100% - 6px); left: 28px; right: 28px;
  background: var(--brand-bg-surface);
  border: 1px solid var(--brand-border);
  border-radius: 10px;
  box-shadow: 0 8px 32px rgba(27,29,26,0.08);
  padding: 4px;
  max-height: 280px; overflow-y: auto;
}
.cp-conv-item {
  display: flex; align-items: center; gap: 8px;
  padding: 9px 12px;
  border-radius: 6px;
  transition: background 150ms;
}
.cp-conv-item:hover { background: var(--brand-bg-hover); }
.cp-conv-item.active { background: var(--brand-bg-hover); }
.cp-conv-item-title {
  flex: 1;
  font-size: 13px; color: var(--brand-ink-primary);
  cursor: pointer;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.cp-conv-item-actions {
  display: flex; gap: 2px;
  opacity: 0;
  transition: opacity 150ms;
}
.cp-conv-item:hover .cp-conv-item-actions { opacity: 1; }
.cp-conv-item-actions button {
  display: flex; align-items: center; justify-content: center;
  width: 26px; height: 26px;
  border: none; border-radius: 5px;
  background: none;
  color: var(--brand-ink-secondary);
  cursor: pointer;
  transition: background 150ms, color 150ms;
}
.cp-conv-item-actions button:hover { background: var(--brand-bg-hover); color: var(--brand-danger); }
.cp-conv-rename-wrap { flex: 1; }
.conv-rename-input {
  width: 100%;
  font-size: 13px; font-family: var(--brand-font-body);
  border: 1px solid var(--brand-accent);
  border-radius: 4px; padding: 4px 6px;
  outline: none;
  background: var(--brand-bg-root);
  color: var(--brand-ink-primary);
}
.cp-conv-new-btn {
  display: flex; align-items: center; justify-content: center; gap: 6px;
  width: 100%; padding: 8px;
  margin-top: 4px;
  font-size: 13px; font-weight: 500;
  font-family: var(--brand-font-body);
  border: 1px dashed var(--brand-border);
  border-radius: 6px;
  background: none;
  color: var(--brand-accent);
  cursor: pointer;
  transition: background 150ms, border-color 150ms;
}
.cp-conv-new-btn:hover { background: var(--brand-bg-hover); border-color: var(--brand-accent); }

/* Messages container */
.cp-messages {
  flex: 1;
  overflow-y: auto;
  padding: 20px 32px;
  scroll-behavior: smooth;
  background: var(--brand-bg-surface);
  position: relative;
}

/* #25: Message entrance animation */
.cp-msg-wrap {
  margin-bottom: 14px;
  animation: msgSlideUp 350ms ease-out both;
}
.cp-msg-wrap.user { display: flex; flex-direction: column; align-items: flex-end; }
.cp-msg-wrap.assistant { display: flex; flex-direction: column; align-items: flex-start; }
.cp-msg { display: flex; flex-direction: column; }
.cp-msg.user { align-items: flex-end; }
.cp-msg.assistant { align-items: flex-start; }
.cp-msg-bubble {
  max-width: 82%;
  padding: 12px 18px;
  border-radius: 14px;
  line-height: 1.7;
}
.cp-msg.user .cp-msg-bubble {
  background: var(--brand-bubble-user);
  border-top-right-radius: 4px;
}
.cp-msg.assistant .cp-msg-bubble {
  background: var(--brand-bubble-ai);
  border: 1px solid var(--brand-border);
  border-top-left-radius: 4px;
}
.cp-msg-text { font-size: 15px; color: var(--brand-ink-primary); }
.cp-cursor {
  display: inline-block;
  width: 2px; height: 1em;
  background: var(--brand-accent);
  vertical-align: text-bottom;
  margin-left: 1px;
  animation: cursorBlink 0.8s ease-in-out infinite;
}
@keyframes cursorBlink { 0%,100%{opacity:1} 50%{opacity:0} }
.cp-msg-bubble.streaming {
  position: relative;
  overflow: hidden;
}
.cp-msg-bubble.streaming::after {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(90deg,
    transparent 60%,
    rgba(107,155,94,0.03) 80%,
    transparent 100%
  );
  animation: streamShimmer 1.5s ease-in-out infinite;
}
@keyframes streamShimmer {
  0% { transform: translateX(-100%); }
  100% { transform: translateX(100%); }
}

/* #23: Timestamp */
.cp-msg-time {
  font-size: 10px; color: var(--brand-ink-secondary);
  opacity: 0.5; margin-top: 3px;
  padding: 0 4px;
}

/* #17: Message actions */
.cp-msg-actions {
  display: flex; gap: 4px;
  margin-top: 4px;
  opacity: 0;
  transition: opacity 200ms;
}
.cp-msg-wrap:hover .cp-msg-actions { opacity: 1; }
.cp-msg-act {
  display: flex; align-items: center; justify-content: center;
  width: 28px; height: 28px;
  border: 1px solid var(--brand-border);
  border-radius: 6px;
  background: var(--brand-bg-surface);
  color: var(--brand-ink-secondary);
  cursor: pointer;
  transition: background 150ms, color 150ms, border-color 150ms;
}
.cp-msg-act:hover { background: var(--brand-bg-hover); color: var(--brand-accent); border-color: var(--brand-accent); }

/* Markdown content styles */
.md-render { line-height: 1.75; color: var(--brand-ink-primary); }
.md-render p { margin: 0 0 8px; }
.md-render p:last-child { margin-bottom: 0; }
.md-render strong { font-weight: 600; }
.md-render ul, .md-render ol { margin: 6px 0; padding-left: 20px; }
.md-render li { margin-bottom: 4px; }
.md-render code { font-family: var(--brand-font-mono); font-size: 0.88em; padding: 2px 6px; border-radius: 4px; background: var(--brand-bg-hover); }
.md-render pre { margin: 10px 0; padding: 14px 16px; border-radius: 8px; background: var(--brand-bg-hover); overflow-x: auto; }
.md-render pre code { padding: 0; background: none; }
.md-render blockquote { margin: 10px 0; padding: 6px 14px; border-left: 3px solid var(--brand-accent); background: var(--brand-bg-hover); border-radius: 0 6px 6px 0; color: var(--brand-ink-secondary); }
.md-render table { border-collapse: collapse; margin: 10px 0; font-size: 0.92em; }
.md-render th, .md-render td { padding: 8px 12px; border: 1px solid var(--brand-border); text-align: left; }
.md-render th { background: var(--brand-bg-hover); font-weight: 600; }
.md-render h1, .md-render h2, .md-render h3 { font-family: var(--brand-font-display); margin: 12px 0 6px; font-weight: 600; }
.md-render h1 { font-size: 1.24em; } .md-render h2 { font-size: 1.12em; } .md-render h3 { font-size: 1.04em; }
.md-render a { color: var(--brand-accent); text-decoration: underline; }

/* Inline citation badges — embedded in markdown text */
:deep(.cp-inline-cite) {
  display: inline-block;
  padding: 1px 6px;
  font-size: 11px; font-weight: 600;
  font-family: var(--brand-font-body);
  font-style: normal;
  border: 1px solid var(--brand-accent);
  border-radius: 3px;
  color: var(--brand-accent);
  cursor: pointer;
  vertical-align: baseline;
  margin: 0 1px;
  transition: background 150ms, color 150ms;
  animation: citePopIn 350ms ease-out both;
}
:deep(.cp-inline-cite:hover) {
  background: var(--brand-accent);
  color: #fff;
}
.cp-cite-pop { margin-top: 6px; }
.cp-cite-card {
  max-width: 340px;
  padding: 12px 14px;
  background: var(--brand-bg-surface);
  border: 1px solid var(--brand-border);
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(27,29,26,0.04);
}
.cp-cite-src { font-size: 11px; font-weight: 600; color: var(--brand-ink-secondary); margin-bottom: 6px; }
.cp-cite-txt {
  font-size: 14px; color: var(--brand-ink-primary);
  font-family: var(--brand-font-display);
  line-height: 1.7;
  padding: 2px 0;
  border-left: 3px solid var(--brand-accent);
  padding-left: 10px;
}

/* #18: Scroll-to-bottom button */
.cp-scroll-bottom {
  position: sticky; bottom: 8px;
  display: flex; align-items: center; justify-content: center;
  width: 34px; height: 34px; margin: 0 auto;
  border: 1px solid var(--brand-border);
  border-radius: 50%;
  background: var(--brand-bg-surface);
  color: var(--brand-ink-secondary);
  cursor: pointer;
  box-shadow: 0 2px 10px rgba(27,29,26,0.06);
  transition: background 200ms, color 200ms, transform 200ms;
  animation: msgSlideUp 250ms ease-out both;
}
.cp-scroll-bottom:hover { background: var(--brand-bg-hover); color: var(--brand-accent); transform: translateY(-2px); }

/* Empty wrapper */
.cp-empty-wrapper {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow-y: auto;
}
/* #20: Enhanced empty state */
.cp-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 0 24px;
}
.cp-empty-logo {
  margin-bottom: 28px;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
}
/* ── Sonar ripples ── */
.cp-ripple {
  transform-origin: 36px 36px;
}
.cp-ripple-1 { animation: sonarRipple 3s ease-out infinite; }
.cp-ripple-2 { animation: sonarRipple 3s ease-out 0.6s infinite; }
.cp-ripple-3 { animation: sonarRipple 3s ease-out 1.2s infinite; }

@keyframes sonarRipple {
  0%   { r: 4; opacity: 0.5; stroke-width: 1.8; }
  60%  { opacity: 0.15; }
  100% { r: 32; opacity: 0; stroke-width: 0.3; }
}
/* ── Core breathing glow ── */
.cp-core-glow {
  transform-origin: 36px 36px;
  animation: coreBreath 2.6s ease-in-out infinite;
}
@keyframes coreBreath {
  0%, 100% { r: 12; opacity: 0.06; }
  50%      { r: 16; opacity: 0.14; }
}
/* ── Center dot subtle pulse ── */
.cp-core-dot {
  transform-origin: 36px 36px;
  animation: dotPulse 2s ease-in-out infinite;
}
@keyframes dotPulse {
  0%, 100% { r: 3; opacity: 0.45; }
  50%      { r: 3.8; opacity: 0.7; }
}
.cp-empty-title {
  font-family: var(--brand-font-display);
  font-size: 22px; font-weight: 600;
  color: var(--brand-ink-primary);
  margin: 0 0 10px;
}
.cp-empty-desc {
  font-size: 14px; color: var(--brand-ink-secondary);
  margin: 0 0 32px;
  max-width: 380px;
  line-height: 1.6;
}
.cp-suggestions { display: flex; flex-direction: column; gap: 8px; align-items: center; }
.cp-sugg-label { font-size: 12px; color: var(--brand-ink-secondary); opacity: 0.6; margin-bottom: 4px; }
.cp-sugg {
  padding: 10px 20px;
  font-size: 14px; font-family: var(--brand-font-body);
  border: 1px solid var(--brand-border);
  border-radius: 20px; background: var(--brand-bg-surface);
  color: var(--brand-ink-secondary); cursor: pointer;
  transition: border-color 200ms, color 200ms, background 200ms;
  width: 100%; max-width: 360px;
}
.cp-sugg:hover { border-color: var(--brand-accent); color: var(--brand-accent); background: var(--brand-bg-hover); }

/* Input */
.cp-input-area {
  padding: 12px 40px 20px;
  display: flex;
  justify-content: center;
  background: var(--brand-bg-surface);
  flex-shrink: 0;
}
.cp-input-wrap {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 16px;
  width: 100%; max-width: 640px;
  border: 1px solid var(--brand-border);
  border-radius: 14px;
  background: var(--brand-bg-surface);
  transition: border-color 200ms, box-shadow 200ms;
}
.cp-input-wrap:focus-within {
  border-color: var(--brand-accent);
  box-shadow: 0 0 0 3px rgba(107,155,94,0.08);
}
.cp-input {
  flex: 1;
  border: none; outline: none;
  font-size: 15px; font-family: var(--brand-font-body);
  color: var(--brand-ink-primary);
  background: none;
  resize: none;
  max-height: 140px;
  line-height: 1.5;
  padding: 6px 0;
  align-self: center;
}
.cp-input::placeholder { color: var(--brand-ink-secondary); opacity: 0.45; }
.cp-send {
  width: 34px; height: 34px;
  display: flex; align-items: center; justify-content: center;
  border: none; border-radius: 8px;
  background: var(--brand-border);
  color: #fff;
  cursor: pointer;
  flex-shrink: 0;
  transition: background 200ms, transform 200ms;
}
.cp-send.active { background: var(--brand-accent); }
.cp-send.active:hover { background: #7DA86F; transform: scale(1.05); }
.cp-send:disabled { cursor: not-allowed; opacity: 0.6; }
.cp-stop-icon {
  width: 10px; height: 10px;
  background: #fff;
  border-radius: 2px;
}
</style>
