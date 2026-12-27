import { useEffect, useState } from 'react'
import {
  AlertTriangle,
  BarChart3,
  Bot,
  CheckCircle2,
  Download,
  FileSpreadsheet,
  FileText,
  Globe,
  Info,
  LayoutDashboard,
  Lightbulb,
  Moon,
  Sun,
  Table2,
  TrendingDown,
  TrendingUp,
  Upload,
} from 'lucide-react'
import {
  fetchHistory,
  fetchSample,
  getExportUrl,
  pasteDataset,
  reloadAnalysis,
  uploadDataset,
} from './api'
import ChartCard from './components/ChartCard'
import ChatView from './components/ChatView'
import DataTableView from './components/DataTableView'
import GeoMapView from './components/GeoMapView'
import WelcomeScreen from './components/WelcomeScreen'
import type { AnalysisResponse, HistoryItem, InsightItem } from './types'

type TabKey = 'overview' | 'charts' | 'map' | 'data' | 'chat' | 'report'

const DOMAIN_OPTIONS = [
  { value: 'product_sales', label: 'Product & Sales' },
  { value: 'movie', label: 'Movie & Entertainment' },
  { value: 'employee', label: 'Employee & HR' },
  { value: 'financial', label: 'Financial Analysis' },
  { value: 'customer', label: 'Customer Analytics' },
  { value: 'general_numerical', label: 'General EDA' },
]

function InsightBadge({ item }: { item: InsightItem }) {
  const styles: Record<InsightItem['kind'], { bg: string; icon: typeof Info }> = {
    positive: { bg: 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20', icon: TrendingUp },
    negative: { bg: 'bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/20', icon: TrendingDown },
    warning: { bg: 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/20', icon: AlertTriangle },
    opportunity: { bg: 'bg-cyan-500/10 text-cyan-600 dark:text-cyan-400 border-cyan-500/20', icon: Lightbulb },
    recommendation: { bg: 'bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border-indigo-500/20', icon: CheckCircle2 },
    discovery: { bg: 'bg-slate-500/10 text-slate-600 dark:text-slate-300 border-slate-500/20', icon: Info },
  }
  const s = styles[item.kind] || styles.discovery
  const Icon = s.icon

  return (
    <div className="glass-card rounded-2xl p-4 flex gap-3.5 items-start">
      <div className={`w-9 h-9 rounded-xl border flex items-center justify-center shrink-0 ${s.bg}`}>
        <Icon className="w-4 h-4" />
      </div>
      <div className="min-w-0">
        <div className="flex items-center gap-2 flex-wrap mb-1">
          <h4 className="text-sm font-semibold text-slate-900 dark:text-white">{item.title}</h4>
          <span className="text-[10px] uppercase tracking-wider font-semibold px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400">
            {item.kind}
          </span>
        </div>
        <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
          {item.body}
        </p>
      </div>
    </div>
  )
}

export default function App() {
  const [dark, setDark] = useState(() => {
    const saved = localStorage.getItem('analyst_mj_theme')
    return saved ? saved === 'dark' : true
  })
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null)
  const [tab, setTab] = useState<TabKey>('overview')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [history, setHistory] = useState<HistoryItem[]>([])

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark)
    localStorage.setItem('analyst_mj_theme', dark ? 'dark' : 'light')
  }, [dark])

  const refreshHistory = () => {
    fetchHistory().then(setHistory).catch(() => {})
  }

  useEffect(() => {
    refreshHistory()
  }, [])

  // Global Ctrl+V paste handler (supports files AND copied Excel cells)
  useEffect(() => {
    const onPaste = (e: ClipboardEvent) => {
      const target = e.target as HTMLElement | null
      if (target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA')) return

      const file = e.clipboardData?.files?.[0]
      if (file) {
        e.preventDefault()
        handleFile(file)
        return
      }
      const text = e.clipboardData?.getData('text/plain')
      if (text && (text.includes('\t') || text.includes(',')) && text.includes('\n')) {
        e.preventDefault()
        handlePaste(text)
      }
    }
    window.addEventListener('paste', onPaste)
    return () => window.removeEventListener('paste', onPaste)
  }, [])

  const handleFile = async (file: File) => {
    setError(null)
    setLoading(true)
    try {
      const data = await uploadDataset(file)
      setAnalysis(data)
      setTab('overview')
      refreshHistory()
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setLoading(false)
    }
  }

  const handlePaste = async (text: string) => {
    setError(null)
    setLoading(true)
    try {
      const data = await pasteDataset(text)
      setAnalysis(data)
      setTab('overview')
      refreshHistory()
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setLoading(false)
    }
  }

  const handleSample = async (kind: 'product' | 'movie') => {
    setError(null)
    setLoading(true)
    try {
      const data = await fetchSample(kind)
      setAnalysis(data)
      setTab('overview')
      refreshHistory()
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setLoading(false)
    }
  }

  const handleSwitchSheet = async (sheet: string) => {
    if (!analysis) return
    setLoading(true)
    try {
      const data = await reloadAnalysis(analysis.id, { sheet_name: sheet })
      setAnalysis(data)
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setLoading(false)
    }
  }

  const handleSwitchDomain = async (domain: string) => {
    if (!analysis) return
    setLoading(true)
    try {
      const data = await reloadAnalysis(analysis.id, { domain })
      setAnalysis(data)
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setLoading(false)
    }
  }

  const tabs: { key: TabKey; label: string; icon: typeof LayoutDashboard; hidden?: boolean }[] = [
    { key: 'overview', label: 'Overview', icon: LayoutDashboard },
    { key: 'charts', label: 'Charts', icon: BarChart3 },
    { key: 'map', label: 'Map', icon: Globe, hidden: !analysis?.geo },
    { key: 'data', label: 'Data', icon: Table2 },
    { key: 'chat', label: 'AI Chat', icon: Bot },
    { key: 'report', label: 'Report', icon: Download },
  ]

  const visibleTabs = tabs.filter((t) => !t.hidden)

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 flex flex-col">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 h-14 sm:h-16 px-3 sm:px-6 flex items-center justify-between gap-2 bg-white/80 dark:bg-slate-950/80 backdrop-blur-md border-b border-slate-200/80 dark:border-slate-800/80">
        <button
          type="button"
          onClick={() => setAnalysis(null)}
          className="flex items-center gap-2.5 shrink-0"
        >
          <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-indigo-500 to-cyan-500 flex items-center justify-center shadow">
            <BarChart3 className="w-4 h-4 text-white" />
          </div>
          <div className="text-left">
            <div className="text-sm sm:text-base font-bold leading-tight">Analyst_MJ</div>
            {analysis && (
              <div className="text-[10px] text-slate-500 dark:text-slate-400 truncate max-w-[140px] sm:max-w-[240px]">
                {analysis.filename}
              </div>
            )}
          </div>
        </button>

        {/* Controls when dashboard is open */}
        {analysis && (
          <div className="hidden md:flex items-center gap-2">
            {analysis.sheets.length > 1 && (
              <select
                value={analysis.sheet_name}
                onChange={(e) => handleSwitchSheet(e.target.value)}
                className="px-2.5 py-1.5 rounded-lg text-xs font-medium bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700"
              >
                {analysis.sheets.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            )}
            <select
              value={analysis.classification.active_domain}
              onChange={(e) => handleSwitchDomain(e.target.value)}
              className="px-2.5 py-1.5 rounded-lg text-xs font-medium bg-indigo-500/10 text-indigo-600 dark:text-indigo-300 border border-indigo-500/20"
            >
              {DOMAIN_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>{opt.label}</option>
              ))}
            </select>
            <span className="text-[11px] text-slate-500 dark:text-slate-400 px-2">
              {analysis.classification.confidence}% match
            </span>
          </div>
        )}

        <div className="flex items-center gap-1.5 sm:gap-2">
          {analysis && (
            <button
              type="button"
              onClick={() => setAnalysis(null)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-medium bg-indigo-600 hover:bg-indigo-500 text-white transition"
            >
              <Upload className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">New File</span>
            </button>
          )}
          <button
            type="button"
            onClick={() => setDark((d) => !d)}
            aria-label="Toggle theme"
            className="p-2 rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-600 dark:text-slate-300 transition"
          >
            {dark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>
        </div>
      </header>

      {/* Main content */}
      {!analysis ? (
        <main className="flex-1">
          <WelcomeScreen
            onFile={handleFile}
            onPaste={handlePaste}
            onSample={handleSample}
            loading={loading}
            error={error}
            history={history}
          />
        </main>
      ) : (
        <main className="flex-1 max-w-7xl w-full mx-auto px-3 sm:px-6 pt-4 pb-24 md:pb-10">
          {/* Desktop Tabs */}
          <div className="hidden md:flex items-center gap-1.5 mb-5 p-1 rounded-2xl bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 w-fit">
            {visibleTabs.map((t) => {
              const Icon = t.icon
              const active = tab === t.key
              return (
                <button
                  key={t.key}
                  type="button"
                  onClick={() => setTab(t.key)}
                  className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-medium transition ${
                    active
                      ? 'bg-white dark:bg-slate-800 text-indigo-600 dark:text-indigo-300 shadow-sm'
                      : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  {t.label}
                </button>
              )
            })}
          </div>

          {/* Mobile dataset meta strip */}
          <div className="md:hidden flex items-center gap-2 mb-3 overflow-x-auto pb-1">
            <span className="px-2.5 py-1 rounded-full text-xs font-medium bg-indigo-500/10 text-indigo-600 dark:text-indigo-300 whitespace-nowrap">
              {analysis.classification.active_label} ({analysis.classification.confidence}%)
            </span>
            <span className="px-2.5 py-1 rounded-full text-xs bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 whitespace-nowrap">
              {analysis.profile.row_count.toLocaleString()} rows × {analysis.profile.col_count} cols
            </span>
            <span className="px-2.5 py-1 rounded-full text-xs bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 whitespace-nowrap">
              Quality {analysis.profile.quality_score}%
            </span>
          </div>

          {/* OVERVIEW TAB */}
          {tab === 'overview' && (
            <div className="space-y-5">
              {/* KPI Strip */}
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 sm:gap-4">
                {analysis.kpis.map((kpi) => {
                  const toneColor =
                    kpi.tone === 'positive'
                      ? 'text-emerald-600 dark:text-emerald-400'
                      : kpi.tone === 'negative'
                        ? 'text-rose-600 dark:text-rose-400'
                        : kpi.tone === 'accent'
                          ? 'text-indigo-600 dark:text-indigo-400'
                          : kpi.tone === 'warning'
                            ? 'text-amber-600 dark:text-amber-400'
                            : 'text-slate-900 dark:text-white'
                  return (
                    <div key={kpi.label} className="glass-card rounded-2xl p-4">
                      <div className="text-[11px] sm:text-xs font-medium text-slate-500 dark:text-slate-400 mb-1 truncate">
                        {kpi.label}
                      </div>
                      <div className={`text-xl sm:text-2xl font-bold tracking-tight tabular-nums ${toneColor}`}>
                        {kpi.formatted}
                      </div>
                      {kpi.subtext && (
                        <div className="text-[11px] text-slate-500 dark:text-slate-400 mt-1 truncate">
                          {kpi.subtext}
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>

              {/* Insights Grid */}
              <div>
                <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-3">
                  AI-Generated Insights ({analysis.insights.length})
                </h2>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {analysis.insights.map((ins, idx) => (
                    <InsightBadge key={idx} item={ins} />
                  ))}
                </div>
              </div>

              {/* Preview Charts */}
              {analysis.charts.length > 0 && (
                <div>
                  <div className="flex items-center justify-between mb-3">
                    <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                      Key Visualizations
                    </h2>
                    <button
                      type="button"
                      onClick={() => setTab('charts')}
                      className="text-xs font-medium text-indigo-600 dark:text-indigo-400 hover:underline"
                    >
                      View all {analysis.charts.length} charts →
                    </button>
                  </div>
                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                    {analysis.charts.slice(0, 2).map((c) => (
                      <ChartCard key={c.id} spec={c} dark={dark} height={280} />
                    ))}
                  </div>
                </div>
              )}

              {/* Data Quality Summary */}
              <div className="glass-card rounded-2xl p-4 sm:p-5">
                <h3 className="text-sm font-semibold text-slate-900 dark:text-white mb-3">
                  Data Profiling & Quality Summary
                </h3>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs sm:text-sm">
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                    <div className="text-slate-500 dark:text-slate-400 text-xs">Completeness</div>
                    <div className="font-bold text-lg text-emerald-500">{analysis.profile.completeness_pct}%</div>
                  </div>
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                    <div className="text-slate-500 dark:text-slate-400 text-xs">Missing Cells</div>
                    <div className="font-bold text-lg">{analysis.profile.missing_cells}</div>
                  </div>
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                    <div className="text-slate-500 dark:text-slate-400 text-xs">Duplicates</div>
                    <div className="font-bold text-lg">{analysis.profile.duplicate_rows}</div>
                  </div>
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                    <div className="text-slate-500 dark:text-slate-400 text-xs">Outliers (IQR)</div>
                    <div className="font-bold text-lg">{analysis.profile.outlier_count}</div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* CHARTS TAB */}
          {tab === 'charts' && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              {analysis.charts.map((c) => (
                <ChartCard key={c.id} spec={c} dark={dark} height={320} />
              ))}
            </div>
          )}

          {/* MAP TAB */}
          {tab === 'map' && analysis.geo && (
            <GeoMapView geo={analysis.geo} dark={dark} />
          )}

          {/* DATA TAB */}
          {tab === 'data' && (
            <DataTableView
              columns={analysis.table.columns}
              rows={analysis.table.rows}
              totalRows={analysis.table.total_rows}
              truncated={analysis.table.truncated}
            />
          )}

          {/* CHAT TAB */}
          {tab === 'chat' && (
            <ChatView
              analysisId={analysis.id}
              datasetLabel={analysis.classification.active_label}
            />
          )}

          {/* REPORT TAB */}
          {tab === 'report' && (
            <div className="space-y-4">
              <div className="glass-card rounded-2xl p-5 sm:p-6">
                <h2 className="text-lg font-bold text-slate-900 dark:text-white mb-1">
                  Download Analytical Reports
                </h2>
                <p className="text-sm text-slate-500 dark:text-slate-400 mb-5">
                  Export your insights, KPIs, data quality summary, and processed table.
                </p>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <a
                    href={getExportUrl(analysis.id, 'pdf')}
                    className="p-4 rounded-2xl border border-rose-500/20 bg-rose-500/5 hover:bg-rose-500/10 transition flex items-center gap-3"
                  >
                    <FileText className="w-6 h-6 text-rose-500 shrink-0" />
                    <div>
                      <div className="text-sm font-semibold text-slate-900 dark:text-white">PDF Report</div>
                      <div className="text-xs text-slate-500 dark:text-slate-400">Executive summary & findings</div>
                    </div>
                  </a>
                  <a
                    href={getExportUrl(analysis.id, 'excel')}
                    className="p-4 rounded-2xl border border-emerald-500/20 bg-emerald-500/5 hover:bg-emerald-500/10 transition flex items-center gap-3"
                  >
                    <FileSpreadsheet className="w-6 h-6 text-emerald-500 shrink-0" />
                    <div>
                      <div className="text-sm font-semibold text-slate-900 dark:text-white">Excel Workbook</div>
                      <div className="text-xs text-slate-500 dark:text-slate-400">Multi-sheet KPIs + Insights + Data</div>
                    </div>
                  </a>
                  <a
                    href={getExportUrl(analysis.id, 'csv')}
                    className="p-4 rounded-2xl border border-indigo-500/20 bg-indigo-500/5 hover:bg-indigo-500/10 transition flex items-center gap-3"
                  >
                    <Table2 className="w-6 h-6 text-indigo-500 shrink-0" />
                    <div>
                      <div className="text-sm font-semibold text-slate-900 dark:text-white">CSV Data</div>
                      <div className="text-xs text-slate-500 dark:text-slate-400">Full dataset with profit column</div>
                    </div>
                  </a>
                </div>
              </div>

              {(analysis.assumptions.length > 0 || analysis.limitations.length > 0) && (
                <div className="glass-card rounded-2xl p-5 space-y-3">
                  <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                    Assumptions & Limitations
                  </h3>
                  <ul className="text-xs sm:text-sm text-slate-600 dark:text-slate-400 space-y-1.5 list-disc pl-5">
                    {analysis.assumptions.map((a, i) => (
                      <li key={`a-${i}`}><strong className="text-slate-800 dark:text-slate-200">Assumption:</strong> {a}</li>
                    ))}
                    {analysis.limitations.map((l, i) => (
                      <li key={`l-${i}`}><strong className="text-amber-600 dark:text-amber-400">Limitation:</strong> {l}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </main>
      )}

      {/* Mobile Bottom Navigation Bar */}
      {analysis && (
        <nav className="md:hidden fixed bottom-0 left-0 right-0 z-30 bg-white/90 dark:bg-slate-950/90 backdrop-blur-lg border-t border-slate-200 dark:border-slate-800 px-1 pt-1.5 safe-pb flex items-center justify-around">
          {visibleTabs.map((t) => {
            const Icon = t.icon
            const active = tab === t.key
            return (
              <button
                key={t.key}
                type="button"
                onClick={() => setTab(t.key)}
                className={`flex flex-col items-center justify-center px-2 py-1 rounded-xl min-w-[52px] transition ${
                  active ? 'text-indigo-600 dark:text-indigo-400' : 'text-slate-500 dark:text-slate-400'
                }`}
              >
                <Icon className={`w-5 h-5 ${active ? 'scale-110' : ''} transition-transform`} />
                <span className="text-[10px] font-medium mt-0.5">{t.label}</span>
              </button>
            )
          })}
        </nav>
      )}
    </div>
  )
}
