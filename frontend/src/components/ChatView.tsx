import { useState } from 'react'
import { Bot, Send, Sparkles, User } from 'lucide-react'
import { askAnalyst } from '../api'
import type { ChatMessage } from '../types'

interface Props {
  analysisId: string
  datasetLabel: string
}

const DEFAULT_PROMPTS = [
  'Generate a management summary',
  'What is the total profit?',
  'Which performed poorly?',
  'What are the major problems in this dataset?',
  'Compare the top 5 performers',
]

export default function ChatView({ analysisId, datasetLabel }: Props) {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: 'assistant',
      content: `Hi! I'm **Analyst_MJ**. I've analyzed your **${datasetLabel}** dataset. Ask me anything — totals, profit/loss, top or worst performers, trends, or data quality issues.`,
      engine: 'local_analytics',
    },
  ])
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [suggestions, setSuggestions] = useState<string[]>(DEFAULT_PROMPTS)

  const send = async (text: string) => {
    const q = text.trim()
    if (!q || busy) return
    setInput('')
    setMessages((prev) => [...prev, { role: 'user', content: q }])
    setBusy(true)
    try {
      const res = await askAnalyst(analysisId, q)
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: res.answer, engine: res.engine },
      ])
      if (res.suggestions?.length) setSuggestions(res.suggestions)
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: `Sorry, I couldn't answer that: ${(err as Error).message}` },
      ])
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="glass-card rounded-2xl flex flex-col h-[calc(100vh-14rem)] min-h-[420px] max-h-[680px]">
      <div className="px-4 py-3 border-b border-slate-200 dark:border-slate-800 flex items-center gap-2.5">
        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-500 to-cyan-500 text-white flex items-center justify-center">
          <Sparkles className="w-4 h-4" />
        </div>
        <div>
          <div className="text-sm font-semibold text-slate-900 dark:text-white">
            AI Data Analyst Chat
          </div>
          <div className="text-[11px] text-slate-500 dark:text-slate-400">
            Strictly grounded in your uploaded dataset — zero fabricated numbers
          </div>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.map((m, idx) => (
          <div key={idx} className={`flex gap-2.5 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            {m.role === 'assistant' && (
              <div className="w-7 h-7 rounded-lg bg-indigo-500/15 text-indigo-500 flex items-center justify-center shrink-0 mt-0.5">
                <Bot className="w-4 h-4" />
              </div>
            )}
            <div
              className={`max-w-[85%] sm:max-w-[75%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed whitespace-pre-wrap ${
                m.role === 'user'
                  ? 'bg-indigo-600 text-white rounded-br-md'
                  : 'bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-100 rounded-bl-md'
              }`}
            >
              {m.content.replace(/\*\*(.*?)\*\*/g, '$1').replace(/^###\s+/gm, '')}
            </div>
            {m.role === 'user' && (
              <div className="w-7 h-7 rounded-lg bg-slate-200 dark:bg-slate-700 text-slate-600 dark:text-slate-200 flex items-center justify-center shrink-0 mt-0.5">
                <User className="w-4 h-4" />
              </div>
            )}
          </div>
        ))}
        {busy && (
          <div className="text-xs text-slate-400 italic pl-9">Analyzing dataset...</div>
        )}
      </div>

      {/* Quick chips */}
      <div className="px-4 pb-2 flex gap-2 overflow-x-auto no-scrollbar">
        {suggestions.map((s) => (
          <button
            key={s}
            type="button"
            onClick={() => send(s)}
            className="px-3 py-1.5 rounded-full text-xs whitespace-nowrap bg-indigo-500/10 text-indigo-600 dark:text-indigo-300 hover:bg-indigo-500/20 transition"
          >
            {s}
          </button>
        ))}
      </div>

      {/* Composer */}
      <form
        onSubmit={(e) => {
          e.preventDefault()
          send(input)
        }}
        className="p-3 border-t border-slate-200 dark:border-slate-800 flex gap-2"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about profit, trends, problems, top performers..."
          className="flex-1 px-4 py-2.5 rounded-xl text-sm bg-slate-100 dark:bg-slate-800 text-slate-900 dark:text-white outline-none focus:ring-2 focus:ring-indigo-500/40"
        />
        <button
          type="submit"
          disabled={!input.trim() || busy}
          className="px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white disabled:opacity-50 transition"
        >
          <Send className="w-4 h-4" />
        </button>
      </form>
    </div>
  )
}
