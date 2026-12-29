export type ChatEvent =
  | { name: 'tool_start'; message: string }
  | { name: 'text_delta'; text: string }
  | { name: 'done'; photoUrl: string | null }

async function* readLines(response: ReadableStream<Uint8Array>) {
  const reader = response.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let finished = false

  try {
    while (!finished) {
      const chunk = await reader.read()
      finished = chunk.done
      buffer += finished ? decoder.decode() : decoder.decode(chunk.value, { stream: true })

      let lineEnd = buffer.search(/[\r\n]/)
      while (lineEnd >= 0) {
        // A carriage return at the chunk boundary may be the start of CRLF.
        if (!finished && buffer[lineEnd] === '\r' && lineEnd === buffer.length - 1) break
        const line = buffer.slice(0, lineEnd)
        const newlineLength = buffer.slice(lineEnd, lineEnd + 2) === '\r\n' ? 2 : 1
        buffer = buffer.slice(lineEnd + newlineLength)
        yield line
        lineEnd = buffer.search(/[\r\n]/)
      }
    }
  } finally {
    try {
      if (!finished) await reader.cancel()
    } catch {
      // The connection may already be closed.
    } finally {
      reader.releaseLock()
    }
  }
}

function parseEvent(name: string, data: string): ChatEvent | null {
  if (name !== 'tool_start' && name !== 'text_delta' && name !== 'done') return null
  const payload: unknown = JSON.parse(data)
  if (payload && typeof payload === 'object') {
    if (name === 'tool_start' && 'message' in payload && typeof payload.message === 'string') {
      return { name, message: payload.message }
    }
    if (name === 'text_delta' && 'text' in payload && typeof payload.text === 'string') {
      return { name, text: payload.text }
    }
    if (name === 'done' && 'photo_url' in payload && (payload.photo_url === null || typeof payload.photo_url === 'string')) {
      return { name, photoUrl: payload.photo_url }
    }
  }
  throw new Error('실시간 대화 응답을 읽지 못했어요.')
}

export async function* readChatEvents(body: ReadableStream<Uint8Array>): AsyncGenerator<ChatEvent> {
  let name = ''
  let lines: string[] = []

  for await (const line of readLines(body)) {
    if (!line) {
      const event = lines.length ? parseEvent(name, lines.join('\n')) : null
      name = ''
      lines = []
      if (event) {
        yield event
        if (event.name === 'done') return
      }
      continue
    }
    if (line.startsWith(':')) continue
    const separator = line.indexOf(':')
    const field = separator < 0 ? line : line.slice(0, separator)
    const value = separator < 0 ? '' : line.slice(separator + 1).replace(/^ /, '')
    if (field === 'event') name = value
    if (field === 'data') lines.push(value)
  }
  throw new Error('응답이 중간에 끊겼어요. 대화 기록을 다시 확인해 주세요.')
}
