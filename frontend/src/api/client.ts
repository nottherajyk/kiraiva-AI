import type {
  CommitInput, Dashboard, EditInput, Extraction, Mode, Note, NoteInput, PromiseGroup,
  PromiseRecord, Reason, RestockItem, SavedNote, ShelfItem, Timeframe,
} from '../types'

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch('/api/v1' + path, options)
  if (!response.ok) {
    const data = await response.json().catch(() => null)
    const detail = typeof data?.detail === 'string' ? data.detail : ''
    throw new Error(detail || 'HTTP ' + response.status)
  }
  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

function mutate<T>(method: 'POST' | 'PATCH' | 'DELETE', path: string, body?: object) {
  return request<T>(path, {
    method,
    ...(body === undefined ? {} : {
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),
  })
}

type PromiseChanges = Partial<Pick<PromiseRecord, 'status' | 'due_date' | 'reminder_time' | 'quantity' | 'unit'>>
type RestockChanges = Partial<Pick<RestockItem, 'order_quantity' | 'order_unit' | 'selected'>>

export const api = {
  health: (signal?: AbortSignal) => request<{ status: 'ok'; extraction_mode: Mode }>('/health', { signal }),
  dashboard: (signal?: AbortSignal) => request<Dashboard>('/dashboard', { signal }),
  extract: (note: NoteInput) => mutate<Extraction>('POST', '/notes/extract', note),
  commit: (note: CommitInput) => mutate<SavedNote>('POST', '/notes/commit', note),
  notes: (signal?: AbortSignal) => request<Note[]>('/notes', { signal }),
  updateNote: (id: number, note: EditInput) => mutate<SavedNote>('PATCH', '/notes/' + id, note),
  deleteNote: (id: number) => mutate<void>('DELETE', '/notes/' + id),
  shadowShelf: (filters: { search: string; reason: Reason | ''; timeframe: Timeframe }, signal?: AbortSignal) => {
    const query = new URLSearchParams({ search: filters.search, timeframe: filters.timeframe })
    if (filters.reason) query.set('reason', filters.reason)
    return request<ShelfItem[]>('/shadow-shelf?' + query.toString(), { signal })
  },
  toggleRestock: (id: number) => mutate<ShelfItem>('POST', '/shadow-shelf/' + id + '/restock-toggle'),
  markRestocked: (id: number) => mutate<ShelfItem>('POST', '/shadow-shelf/' + id + '/mark-restocked'),
  promises: (group?: PromiseGroup, signal?: AbortSignal) =>
    request<PromiseRecord[]>('/promises' + (group ? '?group=' + group : ''), { signal }),
  updatePromise: (id: number, patch: PromiseChanges) => mutate<PromiseRecord>('PATCH', '/promises/' + id, patch),
  restock: (signal?: AbortSignal) => request<RestockItem[]>('/restock', { signal }),
  updateRestock: (id: number, patch: RestockChanges) => mutate<RestockItem>('PATCH', '/restock/' + id, patch),
  confirmOrder: (itemIds: number[]) =>
    mutate<{ confirmed_count: number; items: RestockItem[] }>('POST', '/restock/confirm-sent', { item_ids: itemIds }),
  resetDemo: () => mutate<{ status: 'ok' }>('POST', '/demo/reset'),
}
