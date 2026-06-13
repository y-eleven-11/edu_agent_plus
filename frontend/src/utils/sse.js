/**
 * SSE流式接收工具
 * 使用 fetch + ReadableStream（支持POST + 自定义Header）
 */
export async function fetchSSE(url, { body, token, onMessage, onDone, onError }) {
  try {
    const resp = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(body),
    })

    if (!resp.ok) {
      throw new Error(`HTTP ${resp.status}: ${resp.statusText}`)
    }

    const reader = resp.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const parts = buffer.split('\n\n')
      buffer = parts.pop() || ''

      for (const part of parts) {
        if (part.startsWith('data: ')) {
          try {
            const data = JSON.parse(part.slice(6))
            if (data.type === 'token') {
              onMessage?.(data.content)
            } else if (data.type === 'done') {
              onDone?.(data)
            } else if (data.type === 'error') {
              onError?.(data.message)
            }
          } catch (e) {
            console.warn('SSE parse error:', e)
          }
        }
      }
    }
  } catch (err) {
    onError?.(err.message)
  }
}
