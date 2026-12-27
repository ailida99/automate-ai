import type { ChatResponse } from './types'

export interface StreamHandlers {
  onEvent: (event: string, data: Record<string, unknown>) => void
  onError: (message: string) => void
}

export async function streamChat(
  payload: { session_id: string; message: string },
  handlers: StreamHandlers,
  signal?: AbortSignal,
): Promise<void> {
  const token = localStorage.getItem('automate_token')
  const response = await fetch('/api/v1/chat/messages', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({ ...payload, stream: true }),
    signal,
  })

  if (!response.ok) {
    let message = `请求失败：${response.status}`
    try {
      const body = (await response.json()) as { message?: string }
      message = body.message || message
    } catch {
      // Keep the HTTP status message.
    }
    throw new Error(message)
  }

  const reader = response.body?.getReader()
  if (!reader) throw new Error('浏览器不支持流式响应')

  const decoder = new TextDecoder('utf-8')
  let buffer = ''
  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, '\n')
    const blocks = buffer.split('\n\n')
    buffer = blocks.pop() || ''
    for (const block of blocks) {
      let event = 'message'
      let dataText = ''
      for (const line of block.split('\n')) {
        if (line.startsWith('event:')) event = line.slice(6).trim()
        if (line.startsWith('data:')) dataText += line.slice(5).trim()
      }
      if (dataText) {
        try {
          handlers.onEvent(event, JSON.parse(dataText) as Record<string, unknown>)
        } catch {
          handlers.onError('流式响应解析失败')
        }
      }
    }
  }
}

export type DonePayload = ChatResponse