import { useMemo, useState } from 'react'
import { ArrowUpDown, Columns3, Search } from 'lucide-react'

interface Props {
  columns: string[]
  rows: Record<string, unknown>[]
  totalRows: number
  truncated: boolean
}

export default function DataTableView({ columns, rows, totalRows, truncated }: Props) {
  const [search, setSearch] = useState('')
  const [sortCol, setSortCol] = useState<string | null>(null)
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('asc')
  const [page, setPage] = useState(0)
  const [hiddenCols, setHiddenCols] = useState<Set<string>>(new Set())
  const [showColMenu, setShowColMenu] = useState(false)
  const pageSize = 20

  const visibleColumns = useMemo(
    () => columns.filter((c) => !hiddenCols.has(c)),
    [columns, hiddenCols],
  )

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase()
    let data = rows
    if (q) {
      data = data.filter((r) =>
        visibleColumns.some((c) => String(r[c] ?? '').toLowerCase().includes(q)),
      )
    }
    if (sortCol) {
      data = [...data].sort((a, b) => {
        const av = a[sortCol]
        const bv = b[sortCol]
        const an = Number(av)
        const bn = Number(bv)
        let cmp = 0
        if (!Number.isNaN(an) && !Number.isNaN(bn) && av !== '' && bv !== '' && av !== null && bv !== null) {
          cmp = an - bn
        } else {
          cmp = String(av ?? '').localeCompare(String(bv ?? ''))
        }
        return sortDir === 'asc' ? cmp : -cmp
      })
    }
    return data
  }, [rows, search, sortCol, sortDir, visibleColumns])

  const pageCount = Math.max(1, Math.ceil(filtered.length / pageSize))
  const safePage = Math.min(page, pageCount - 1)
  const slice = filtered.slice(safePage * pageSize, (safePage + 1) * pageSize)

  const toggleSort = (col: string) => {
    if (sortCol === col) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortCol(col)
      setSortDir('asc')
    }
  }

  const toggleCol = (col: string) => {
    setHiddenCols((prev) => {
      const next = new Set(prev)
      if (next.has(col)) next.delete(col)
      else if (next.size < columns.length - 1) next.add(col)
      return next
    })
  }

  return (
    <div className="glass-card rounded-2xl overflow-hidden">
      {/* Toolbar */}
      <div className="p-3.5 sm:p-4 border-b border-slate-200 dark:border-slate-800 flex flex-col sm:flex-row gap-3 sm:items-center justify-between">
        <div className="relative flex-1 max-w-md">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value)
              setPage(0)
            }}
            placeholder="Search rows..."
            className="w-full pl-9 pr-3 py-2 text-sm rounded-xl bg-slate-100 dark:bg-slate-800/80 border border-transparent focus:border-indigo-500 outline-none text-slate-900 dark:text-white"
          />
        </div>

        <div className="flex items-center gap-2 relative">
          <span className="text-xs text-slate-500 dark:text-slate-400">
            {filtered.length.toLocaleString()} rows{truncated ? ` (preview of ${totalRows.toLocaleString()})` : ''}
          </span>
          <button
            type="button"
            onClick={() => setShowColMenu((v) => !v)}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-medium bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200"
          >
            <Columns3 className="w-3.5 h-3.5" />
            Columns
          </button>
          {showColMenu && (
            <div className="absolute right-0 top-11 z-20 w-52 max-h-64 overflow-y-auto glass-card rounded-xl p-2 shadow-xl">
              {columns.map((c) => (
                <label key={c} className="flex items-center gap-2 px-2 py-1.5 text-xs rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={!hiddenCols.has(c)}
                    onChange={() => toggleCol(c)}
                    className="rounded text-indigo-600"
                  />
                  <span className="truncate text-slate-800 dark:text-slate-200">{c}</span>
                </label>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Table */}
      <div className="overflow-x-auto">
        <table className="w-full text-xs sm:text-sm text-left">
          <thead className="bg-slate-50 dark:bg-slate-900/90 text-slate-600 dark:text-slate-300 border-b border-slate-200 dark:border-slate-800">
            <tr>
              {visibleColumns.map((col) => (
                <th
                  key={col}
                  onClick={() => toggleSort(col)}
                  className="px-3.5 py-3 font-semibold whitespace-nowrap cursor-pointer hover:text-indigo-500 select-none"
                >
                  <span className="inline-flex items-center gap-1">
                    {col === '_Calculated_Profit' ? 'Profit / Loss' : col}
                    <ArrowUpDown className="w-3 h-3 opacity-50" />
                  </span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800/70">
            {slice.map((row, idx) => (
              <tr key={idx} className="hover:bg-indigo-500/5 transition-colors">
                {visibleColumns.map((col) => {
                  const val = row[col]
                  const isProfitCol = col === '_Calculated_Profit' || col.toLowerCase().includes('profit')
                  const numVal = typeof val === 'number' ? val : Number(val)
                  let colorClass = 'text-slate-700 dark:text-slate-200'
                  if (isProfitCol && !Number.isNaN(numVal) && val !== null && val !== '') {
                    colorClass = numVal < 0 ? 'text-rose-500 font-semibold' : 'text-emerald-500 font-semibold'
                  }
                  return (
                    <td key={col} className={`px-3.5 py-2.5 whitespace-nowrap max-w-[240px] truncate ${colorClass}`}>
                      {val === null || val === undefined || val === '' ? (
                        <span className="text-slate-400 italic">—</span>
                      ) : typeof val === 'number' ? (
                        val.toLocaleString()
                      ) : (
                        String(val)
                      )}
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      <div className="px-4 py-3 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
        <span>
          Page {safePage + 1} of {pageCount}
        </span>
        <div className="flex gap-2">
          <button
            type="button"
            disabled={safePage === 0}
            onClick={() => setPage((p) => Math.max(0, p - 1))}
            className="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 disabled:opacity-40"
          >
            Prev
          </button>
          <button
            type="button"
            disabled={safePage >= pageCount - 1}
            onClick={() => setPage((p) => Math.min(pageCount - 1, p + 1))}
            className="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 disabled:opacity-40"
          >
            Next
          </button>
        </div>
      </div>
    </div>
  )
}
