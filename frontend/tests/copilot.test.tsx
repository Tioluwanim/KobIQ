import { expect, it, vi, afterEach } from 'vitest';
import { ask } from '@/lib/copilot';

afterEach(() => vi.unstubAllGlobals());
function respond(end: string) {
  const bytes = new TextEncoder().encode('data: {"conversation_id":"thread"}\n\ndata: {"delta":"₦50"}\n\n' + end);
  vi.stubGlobal('fetch', vi.fn(async () => new Response(new ReadableStream({
    start(controller) {
      for (const byte of bytes) controller.enqueue(Uint8Array.of(byte));
      controller.close();
    },
  }))));
}
it('decodes fragmented UTF-8 events and requires a complete turn', async () => {
  respond('data: [DONE]\n\n');
  const update = vi.fn();
  expect(await ask('Budget?', undefined, update)).toEqual({ id: 'thread', answer: '₦50' });
  expect(update).toHaveBeenCalledWith('₦50');
});
it('rejects interrupted streams', async () => {
  respond('');
  await expect(ask('Budget?', undefined, vi.fn())).rejects.toThrow('Incomplete');
});
