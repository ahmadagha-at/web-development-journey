import { afterEach, expect, test, vi } from 'vitest'
import { api, fileUrl } from './api'

afterEach(() => { vi.unstubAllGlobals() })

test('source opens the physical page without injecting path segments', () => {
  expect(fileUrl('a/b', 12)).toBe('/api/documents/a%2Fb/file#page=12')
})

test('multipart upload preserves all files and browser-generated boundary', async () => {
  const fetcher = vi.fn().mockResolvedValue(Response.json([]))
  vi.stubGlobal('fetch', fetcher)
  const files = ['a.pdf', 'b.pdf'].map(name => new File(['%PDF'], name))
  await api.upload(files)
  const [url, options] = fetcher.mock.calls[0]
  expect(url).toBe('/api/documents')
  expect(options.body.getAll('files')).toEqual(files)
  expect(options.headers).toBeUndefined()
})

test('passes the server error on to the chat without inventing an answer', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json({ detail: 'Limit' }, { status: 503 })))
  await expect(api.ask('Wie viel?')).rejects.toThrow('Limit')
})

test('clear supports empty success responses', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 204 })))
  await expect(api.clear()).resolves.toBeUndefined()
})
