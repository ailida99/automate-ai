<template>
  <div class="chat-page">
    <aside class="chat-sidebar">
      <button class="new-chat-button" type="button" @click="newSession">
        <el-icon><Plus /></el-icon>
        新建对话
      </button>

      <div class="sidebar-label history-label">
        <span>历史对话</span>
        <span class="history-count">{{ sessions.length }}</span>
      </div>
      <div v-loading="sessionsLoading" class="history-list">
        <div
          v-for="item in sessions"
          :key="item.session_id"
          class="history-item"
          :class="{ active: item.session_id === sessionId }"
          role="button"
          tabindex="0"
          @click="selectSession(item)"
          @keydown.enter="selectSession(item)"
        >
          <div class="history-item-top">
            <span class="history-item-title">{{ item.title }}</span>
            <span class="history-item-actions">
              <span class="history-item-time">{{ formatSessionTime(item.updated_at || item.created_at) }}</span>
              <button
                type="button"
                class="history-delete"
                title="删除会话"
                @click.stop="removeSession(item)"
              >
                <el-icon><Delete /></el-icon>
              </button>
            </span>
          </div>
          <div class="history-item-preview">{{ item.last_message || '暂无消息' }}</div>
          <div class="history-item-meta">{{ item.message_count ?? 0 }} 条消息</div>
        </div>
        <div v-if="!sessionsLoading && !sessions.length" class="history-empty">
          暂无历史对话
        </div>
      </div>
    </aside>

    <section class="chat-main">
      <div class="chat-topbar">
        <div>
          <span class="eyebrow">AUTOMATE COPILOT</span>
          <h2>你的智能汽车顾问</h2>
        </div>
        <div class="topbar-status">
          <span class="status-dot" :class="{ busy: sending }" />
          {{ sending ? 'Agent 正在处理' : '随时待命' }}
        </div>
      </div>

      <div ref="messagesEl" class="message-scroll">
        <div v-if="!messages.length" class="welcome-block">
          <div class="welcome-icon"><el-icon><Van /></el-icon></div>
          <h3>告诉我你的购车想法</h3>
          <p>预算、能源类型、车型、家庭成员、通勤距离，甚至“想要空间大但别太贵”，都可以直接说。</p>
          <div class="welcome-chips">
            <button v-for="prompt in quickPrompts" :key="prompt" @click="sendPrompt(prompt)">{{ prompt }}</button>
          </div>
        </div>

        <div v-for="message in messages" :key="message.id" class="message-row" :class="message.role">
          <div class="avatar" :class="message.role">
            <el-icon v-if="message.role === 'user'"><User /></el-icon>
            <el-icon v-else><MagicStick /></el-icon>
          </div>
          <div class="bubble-column">
            <div v-if="message.content" class="bubble" :class="message.role">
              <span class="bubble-text">{{ message.content }}</span>
            </div>
            <div v-if="message.pending" class="bubble assistant typing-bubble">
              <span class="typing-dot" />
              <span class="typing-dot" />
              <span class="typing-dot" />
            </div>
            <div v-if="message.meta?.recommendations?.items?.length" class="recommendation-stack">
              <div class="result-heading">
                <span class="result-kicker">TOP MATCHES</span>
                <span>{{ message.meta.recommendations.result_count }} 款车型</span>
              </div>
              <div v-for="item in message.meta.recommendations.items" :key="item.car.id" class="recommend-card">
                <div class="rank-badge">#{{ item.rank }}</div>
                <div class="recommend-body">
                  <div class="recommend-title-row">
                    <div>
                      <strong>{{ item.car.brand_name }} {{ item.car.name }}</strong>
                      <span class="car-sub">{{ item.car.energy_type }} · {{ item.car.car_type }} · {{ item.car.model_year }}款</span>
                    </div>
                    <div class="match-score">{{ Number(item.total_score).toFixed(1) }}<small>分</small></div>
                  </div>
                  <div class="recommend-meta">
                    <span>指导价 {{ formatPrice(item.car.price_min) }} - {{ formatPrice(item.car.price_max) }} 万</span>
                    <span>续航 {{ item.car.range_km || '—' }} km</span>
                    <span>轴距 {{ item.car.wheelbase_mm || '—' }} mm</span>
                  </div>
                  <el-progress :percentage="Math.min(100, Number(item.total_score))" :show-text="false" class="score-progress" />
                  <div class="reason-tags">
                    <el-tag v-for="reason in item.reasons" :key="reason" size="small" effect="plain">{{ reason }}</el-tag>
                  </div>
                </div>
              </div>
            </div>

            <div v-if="message.meta?.comparison?.cars?.length" class="comparison-block">
              <div class="result-heading"><span class="result-kicker">COMPARE</span><span>车型参数对比</span></div>
              <div class="comparison-grid">
                <div v-for="car in message.meta.comparison.cars" :key="car.id" class="compare-card">
                  <strong>{{ car.name }}</strong>
                  <span>{{ formatPrice(car.price_min) }} - {{ formatPrice(car.price_max) }} 万</span>
                  <dl>
                    <dt>能源</dt><dd>{{ car.energy_type }}</dd>
                    <dt>续航</dt><dd>{{ car.range_km || '—' }} km</dd>
                    <dt>轴距</dt><dd>{{ car.wheelbase_mm || '—' }} mm</dd>
                    <dt>动力</dt><dd>{{ car.power_kw || '—' }} kW</dd>
                  </dl>
                </div>
              </div>
            </div>

            <div v-if="message.meta?.citations?.length" class="citation-row">
              <span class="citation-label">知识来源</span>
              <el-tooltip
                v-for="citation in message.meta.citations"
                :key="`${citation.title}-${citation.source}`"
                :content="citation.content"
                placement="top"
              >
                <el-tag size="small" effect="plain">{{ citation.title }} · {{ citation.source }}</el-tag>
              </el-tooltip>
            </div>
            <div v-if="message.meta?.need_followup" class="followup-hint">
              <el-icon><Warning /></el-icon>
              还可以补充预算、能源类型或使用场景，让匹配更准确。
            </div>
          </div>
        </div>
      </div>

      <div class="composer-shell">
        <div v-if="statusText" class="agent-status">
          <span class="status-pulse" />
          {{ statusText }}
        </div>
        <div class="composer">
          <el-input
            v-model="input"
            type="textarea"
            :rows="2"
            resize="none"
            maxlength="4000"
            placeholder="例如：预算 15-20 万，想要一台纯电 SUV，周末带家人出去玩"
            @keydown.enter.exact.prevent="send"
          />
          <button class="send-button" type="button" :disabled="sending || !input.trim()" @click="send">
            <el-icon v-if="!sending"><Promotion /></el-icon>
            <el-icon v-else class="is-loading"><Loading /></el-icon>
          </button>
        </div>
        <div class="composer-footnote">Enter 发送 · Shift + Enter 换行 · 建议结合真实试驾做最终决定</div>
      </div>
    </section>
  </div>
</template>
<script setup lang="ts">
import { nextTick, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { ApiResponse, ChatMessage, ChatResponse, ChatSession } from '../api/types'
import { api, apiErrorMessage } from '../api/client'
import { streamChat } from '../api/chat'

const sessionId = ref(localStorage.getItem('automate_session') || '')
const sessionTitle = ref('新的选车对话')
const messages = ref<ChatMessage[]>([])
const sessions = ref<ChatSession[]>([])
const sessionsLoading = ref(false)
const input = ref('')
const sending = ref(false)
const statusText = ref('')
const messagesEl = ref<HTMLElement>()

const quickPrompts = [
  '预算 15-20 万，纯电轿车，通勤为主',
  '对比一下 1 和 2',
  '纯电汽车续航受什么影响',
  '我想买一辆适合家庭出行的 SUV',
]

onMounted(async () => {
  await loadSessions()
  await initializeSession()
})

async function loadSessions() {
  sessionsLoading.value = true
  try {
    const response = await api.get<ApiResponse<ChatSession[]>>('/chat/sessions')
    sessions.value = response.data.data
  } catch {
    sessions.value = []
  } finally {
    sessionsLoading.value = false
  }
}

async function removeSession(item: ChatSession) {
  if (sending.value) {
    ElMessage.warning('Agent 正在处理，请稍后再删除')
    return
  }
  try {
    await ElMessageBox.confirm(
      `确定删除「${item.title}」这个会话吗？删除后无法恢复。`,
      '删除会话',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  try {
    await api.delete(`/chat/sessions/${item.session_id}`)
    const wasActive = item.session_id === sessionId.value
    localStorage.removeItem('automate_session')
    await loadSessions()
    if (wasActive) {
      sessionId.value = ''
      messages.value = []
      if (sessions.value.length) {
        await selectSession(sessions.value[0])
      } else {
        await newSession()
      }
    }
    ElMessage.success('会话已删除')
  } catch (error) {
    ElMessage.error(apiErrorMessage(error))
  }
}

async function initializeSession() {
  const storedId = localStorage.getItem('automate_session')
  const stored = sessions.value.find((item) => item.session_id === storedId)
  if (stored) {
    await selectSession(stored)
    return
  }
  if (sessions.value.length) {
    await selectSession(sessions.value[0])
    return
  }
  await newSession()
}

async function selectSession(item: ChatSession) {
  if (sending.value) return
  sessionId.value = item.session_id
  sessionTitle.value = item.title
  localStorage.setItem('automate_session', item.session_id)
  messages.value = []
  statusText.value = ''
  await loadHistory()
}

async function ensureSession() {
  if (sessionId.value) return
  await createNewSession()
}

async function createNewSession() {
  const response = await api.post<ApiResponse<ChatSession>>('/chat/sessions', { title: '新会话' })
  sessionId.value = response.data.data.session_id
  sessionTitle.value = response.data.data.title
  localStorage.setItem('automate_session', sessionId.value)
  await loadSessions()
}

async function loadHistory() {
  if (!sessionId.value) return
  try {
    const response = await api.get<ApiResponse<{ session_id: string; messages: ChatMessage[] }>>(
      `/chat/sessions/${sessionId.value}/messages`,
    )
    messages.value = response.data.data.messages.map((message) => ({ ...message, meta: undefined }))
    await scrollToBottom()
  } catch {
    sessionId.value = ''
    localStorage.removeItem('automate_session')
    await createNewSession()
    messages.value = []
  }
}

async function newSession() {
  if (sending.value) return
  await createNewSession()
  messages.value = []
  statusText.value = ''
}

function sendPrompt(prompt: string) {
  input.value = prompt
  send()
}

async function send() {
  const text = input.value.trim()
  if (!text || sending.value) return
  await ensureSession()
  input.value = ''
  sending.value = true
  statusText.value = '正在理解你的需求并选择工具'
  const userMessage: ChatMessage = { id: `user-${Date.now()}`, role: 'user', content: text }
  const assistantMessage = reactive<ChatMessage>({
    id: `assistant-${Date.now()}`,
    role: 'assistant',
    content: '',
    pending: true,
  })
  messages.value.push(userMessage, assistantMessage)
  sessionTitle.value = text.slice(0, 30)
  await scrollToBottom()

  try {
    await streamChat(
      { session_id: sessionId.value, message: text },
      {
        onEvent(event, data) {
          if (event === 'status') statusText.value = String(data.message || 'Agent 正在处理')
          if (event === 'tool_result') statusText.value = `工具执行完成：${String(data.tool || '')}`
          if (event === 'token') {
            assistantMessage.content += String(data.content || '')
            assistantMessage.pending = false
            scrollToBottom()
          }
          if (event === 'done') {
            const done = data as unknown as ChatResponse
            assistantMessage.meta = done
            if (!assistantMessage.content) assistantMessage.content = done.answer
            assistantMessage.pending = false
            statusText.value = ''
            sending.value = false
            scrollToBottom()
          }
          if (event === 'error') {
            assistantMessage.pending = false
            assistantMessage.content = String(data.message || 'Agent 处理失败')
            statusText.value = ''
            sending.value = false
            ElMessage.error(assistantMessage.content)
          }
        },
        onError(message) {
          assistantMessage.pending = false
          assistantMessage.content = message
          sending.value = false
          statusText.value = ''
        },
      },
    )
  } catch (error) {
    assistantMessage.pending = false
    assistantMessage.content = apiErrorMessage(error)
    statusText.value = ''
    sending.value = false
    ElMessage.error(assistantMessage.content)
  } finally {
    await loadSessions()
  }
}

function formatSessionTime(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return date.toLocaleString('zh-CN', {
    month: 'numeric',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function formatPrice(value: string | number) {
  return Number(value).toFixed(2).replace(/\.00$/, '')
}

async function scrollToBottom() {
  await nextTick()
  messagesEl.value?.scrollTo({ top: messagesEl.value.scrollHeight, behavior: 'smooth' })
}
</script>



