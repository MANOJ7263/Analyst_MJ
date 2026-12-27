import React, { useRef, useState } from 'react'
import {
  BarChart3,
  ClipboardPaste,
  Clock,
  FileSpreadsheet,
  Film,
  Package,
  ShieldCheck,
  Sparkles,
  Upload,
} from 'lucide-react'
import type { HistoryItem } from '../types'

interface Props {
  onFile: (file: File) => void
  onPaste: (text: string) => void
  onSample: (kind: 'product' | 'movie') => void
  loading: boolean
  error: string | null
  history: HistoryItem[]
}

export default function WelcomeScreen({
  onFile,
  onPaste,
  onSample,
  loading,
  error,
  history,
}: Props) {
  const [dragging, setDragging] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setDragging(false)
    const file = e.dataTransfer.files?.[0]
    if (file) onFile(file)
  }

  const handlePasteClick = async () => {
    try {
      const text = await navigator.clipboard.readText()
      if (text.trim()) {
        onPaste(text)
      }
    } catch {
      // Fallback: focus instructions for Ctrl+V
      alert('Press Ctrl+V (or Cmd+V) anywhere on this page to paste your file or copied Excel cells.')
    }
  }

  return (
    <div className="min-h-[calc(100vh-4rem)] flex flex-col items-center justify-center px-4 py-8 sm:py-12">
      <div className="w-full max-w-4xl mx-auto">
        {/* Hero */}
        <div className="text-center mb-8 sm:mb-10">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-medium bg-indigo-500/10 text-indigo-600 dark:text-indigo-300 border border-indigo-500/20 mb-4">
            <Sparkles className="w-3.5 h-3.5" />
            AI-Powered Universal Data Analyst
          </div>

          <div className="flex items-center justify-center gap-3 mb-3">
            <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-indigo-500 via-indigo-600 to-cyan-500 flex items-center justify-center shadow-lg shadow-indigo-500/25">
              <BarChart3 className="w-6 h-6 text-white" />
            </div>
            <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight bg-gradient-to-r from-slate-900 via-indigo-700 to-cyan-600 dark:from-white dark:via-indigo-200 dark:to-cyan-300 bg-clip-text text-transparent">
              Analyst_MJ
            </h1>
          </div>

          <p className="text-base sm:text-lg font-medium text-indigo-600 dark:text-indigo-300 mb-2">
            Your Data. My Intelligence. Powerful Insights.
          </p>
          <p className="text-sm sm:text-base text-slate-600 dark:text-slate-400 max-w-xl mx-auto">
            Upload any Excel or CSV file. Analyst_MJ automatically understands the data, computes KPIs, builds charts & maps, and surfaces actionable insights — on web and mobile.
          </p>
        </div>

        {/* Upload Dropzone */}
        <div
          onDragOver={(e) => {
            e.preventDefault()
            setDragging(true)
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleDrop}
          className={`relative glass-card rounded-3xl p-6 sm:p-10 text-center transition-all duration-200 border-2 border-dashed ${
            dragging
              ? 'border-indigo-500 bg-indigo-500/5 scale-[1.01]'
              : 'border-slate-300 dark:border-slate-700 hover:border-indigo-400 dark:hover:border-indigo-500/60'
          }`}
        >
          <input
            ref={inputRef}
            type="file"
            accept=".xlsx,.xls,.csv,.tsv"
            className="hidden"
            onChange={(e) => {
              const f = e.target.files?.[0]
              if (f) onFile(f)
              e.target.value = ''
            }}
          />

          <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 flex items-center justify-center">
            {loading ? (
              <div className="w-8 h-8 border-4 border-indigo-500/30 border-t-indigo-500 rounded-full animate-spin" />
            ) : (
              <Upload className="w-8 h-8" />
            )}
          </div>

          <h2 className="text-lg sm:text-xl font-semibold text-slate-900 dark:text-white mb-2">
            {loading
              ? 'Analyzing your dataset...'
              : 'Drop your dataset here and let Analyst_MJ discover the insights.'}
          </h2>
          <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 mb-6">
            Supports <span className="font-medium text-slate-700 dark:text-slate-300">.xlsx</span>,{' '}
            <span className="font-medium text-slate-700 dark:text-slate-300">.xls</span>, and{' '}
            <span className="font-medium text-slate-700 dark:text-slate-300">.csv</span> • Or press{' '}
            <kbd className="px-1.5 py-0.5 rounded bg-slate-200 dark:bg-slate-800 text-[11px] font-mono">Ctrl+V</kbd>{' '}
            to paste a file or Excel cells
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-3">
            <button
              type="button"
              disabled={loading}
              onClick={() => inputRef.current?.click()}
              className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-6 py-3 rounded-xl font-semibold text-sm text-white bg-indigo-600 hover:bg-indigo-500 active:scale-[0.98] transition shadow-lg shadow-indigo-600/25 disabled:opacity-60"
            >
              <FileSpreadsheet className="w-4 h-4" />
              Browse Files
            </button>
            <button
              type="button"
              disabled={loading}
              onClick={handlePasteClick}
              className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-5 py-3 rounded-xl font-medium text-sm text-slate-700 dark:text-slate-200 bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 transition disabled:opacity-60"
            >
              <ClipboardPaste className="w-4 h-4" />
              Paste Data
            </button>
          </div>

          {error && (
            <div className="mt-5 p-3 rounded-xl bg-rose-500/10 border border-rose-500/25 text-rose-600 dark:text-rose-300 text-sm">
              {error}
            </div>
          )}
        </div>

        {/* Try Sample Datasets */}
        <div className="mt-6 grid grid-cols-1 sm:grid-cols-2 gap-3">
          <button
            type="button"
            disabled={loading}
            onClick={() => onSample('product')}
            className="glass-card rounded-2xl p-4 flex items-center gap-3.5 text-left hover:border-indigo-400/60 dark:hover:border-indigo-500/50 transition group disabled:opacity-60"
          >
            <div className="w-11 h-11 rounded-xl bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 flex items-center justify-center shrink-0 group-hover:scale-105 transition">
              <Package className="w-5 h-5" />
            </div>
            <div>
              <div className="text-sm font-semibold text-slate-900 dark:text-white">
                Try Product & Sales Sample
              </div>
              <div className="text-xs text-slate-500 dark:text-slate-400">
                Profit, loss %, margins, trends & global map
              </div>
            </div>
          </button>

          <button
            type="button"
            disabled={loading}
            onClick={() => onSample('movie')}
            className="glass-card rounded-2xl p-4 flex items-center gap-3.5 text-left hover:border-indigo-400/60 dark:hover:border-indigo-500/50 transition group disabled:opacity-60"
          >
            <div className="w-11 h-11 rounded-xl bg-amber-500/10 text-amber-600 dark:text-amber-400 flex items-center justify-center shrink-0 group-hover:scale-105 transition">
              <Film className="w-5 h-5" />
            </div>
            <div>
              <div className="text-sm font-semibold text-slate-900 dark:text-white">
                Try Movie Box Office Sample
              </div>
              <div className="text-xs text-slate-500 dark:text-slate-400">
                Budget, collections, ROI %, ratings & reviews
              </div>
            </div>
          </button>
        </div>

        {/* Privacy pill */}
        <div className="mt-5 flex items-center justify-center gap-2 text-xs text-slate-500 dark:text-slate-400">
          <ShieldCheck className="w-4 h-4 text-emerald-500" />
          Original data preserved • Missing values never fabricated • Macros never executed
        </div>

        {/* Recent History */}
        {history.length > 0 && (
          <div className="mt-8">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-3 px-1">
              <Clock className="w-3.5 h-3.5" />
              Recent Analyses
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {history.slice(0, 6).map((h) => (
                <div key={h.id} className="glass-card rounded-xl p-3.5">
                  <div className="text-sm font-semibold text-slate-900 dark:text-white truncate">
                    {h.filename}
                  </div>
                  <div className="mt-1 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                    <span className="px-2 py-0.5 rounded-full bg-indigo-500/10 text-indigo-600 dark:text-indigo-300 font-medium">
                      {h.domain}
                    </span>
                    <span>{h.row_count.toLocaleString()} rows</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
