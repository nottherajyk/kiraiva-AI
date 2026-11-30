export type Language = 'hinglish' | 'hi' | 'bn' | 'en'
export type Page = 'home' | 'shadow' | 'promises' | 'restock' | 'history'
export type Mode = 'live_ai' | 'local_rule_engine'
export type Reason = 'out_of_stock' | 'never_carried'
export type Priority = 'high' | 'medium' | 'low' | 'resolved'
export type Timeframe = 'all' | 'today' | 'week' | 'month'
export type PromiseStatus = 'pending' | 'tentative' | 'reserved' | 'fulfilled' | 'cancelled'
export type PromiseGroup = 'due_today' | 'upcoming' | 'overdue' | 'completed'

export interface DemandIntent {
  type: 'unmet_demand'
  product_name: string
  reason: Reason
  customer_count: number
  requested_quantity: number | null
  requested_unit: string | null
  substitute_accepted: string | null
  missed_count: number | null
  occurred_on: string | null
}

export interface PromiseIntent {
  type: 'customer_promise'
  product_name: string
  customer_name: string
  quantity: number | null
  unit: string | null
  due_date: string | null
  due_time: string | null
  suggested_reminder_time: string
  reminder_time: string | null
  status: PromiseStatus
}

export type Intent = DemandIntent | PromiseIntent

export interface NoteInput {
  client_note_id: string
  transcript: string
  language: Language
}

export interface Clarification {
  code: 'no_action' | 'missing_due_date' | 'missing_quantity'
  intent_index: number | null
}

export interface Extraction extends NoteInput {
  extraction_mode: Mode
  intents: Intent[]
  clarifications: Clarification[]
}

export type CommitInput = NoteInput & { intents: Intent[] }
export type EditInput = Omit<CommitInput, 'client_note_id'>

export interface ShelfItem {
  id: number
  product_name: string
  reason: Reason
  restock_id: number | null
  customer_count: number
  active_customer_count: number
  historical_customer_count: number
  requested_quantities: { quantity: number; unit: string | null }[]
  substitutes: string[]
  missed_count: number | null
  priority: Priority
  last_requested_on: string
}

export interface PromiseRecord extends Omit<PromiseIntent, 'type'> {
  id: number
  note_id: number
  group: PromiseGroup
}

export interface RestockItem {
  id: number
  shelf_id: number
  product_name: string
  priority: Priority
  customer_count: number
  order_quantity: number | null
  order_unit: string | null
  selected: boolean
  order_status: 'draft' | 'sent_confirmed'
  sent_at: string | null
  linked_promises: PromiseRecord[]
}

type DemandAction = DemandIntent & { id: number; shelf_id: number; position: number }
type PromiseAction = Omit<PromiseRecord, 'group'> & { type: 'customer_promise'; position: number }

export interface Note {
  id: number
  client_note_id: string
  transcript: string
  language: Language
  created_at: string
  updated_at: string
  intents: Intent[]
  actions: (DemandAction | PromiseAction)[]
}

export interface SavedNote {
  note: Note
  shadow_shelf: ShelfItem[]
  promises: PromiseRecord[]
}

export interface Dashboard {
  unmet_today: number
  high_priority_restocks: number
  pending_promises: number
  top_insights: { code: 'top_demand' | 'new_opportunity'; product_name: string; count: number }[]
  shadow_shelf_preview: ShelfItem[]
  promises_preview: PromiseRecord[]
}
