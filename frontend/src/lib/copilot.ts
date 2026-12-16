import { api } from './api';

export async function ask(message: string, conversation_id: string | undefined, update: (text: string) => void) {
  const stream = await api<ReadableStream<Uint8Array>>('/intelligence/copilot/chat/stream', {
    method: 'POST', stream: true, body: { message, conversation_id, stream: true },
  });
  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let buffer = '', answer = '', id = '';
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) throw new Error('Incomplete response');
      const lines = (buffer + decoder.decode(value, { stream: true })).split('\n');
      buffer = lines.pop()!;
      for (const line of lines) {
        if (!line.startsWith('data:')) continue;
        const data = line.slice(5).trim();
        if (data === '[DONE]') {
          if (!id || !answer.trim()) throw new Error('Missing response');
          return { id, answer };
        }
        const event = JSON.parse(data);
        if (typeof event.conversation_id === 'string') id = event.conversation_id;
        if (typeof event.delta === 'string') {
          if (event.delta.startsWith('AI explanation is temporarily unavailable.')) throw new Error('Unavailable');
          answer += event.delta;
          update(answer);
        }
      }
    }
  } finally {
    await reader.cancel().catch(() => undefined);
  }
}
