import { useEffect, useRef, useState } from 'react'
import * as echarts from 'echarts'
import { feature } from 'topojson-client'
import worldAtlas from 'world-atlas/countries-110m.json'
import { Globe, MapPin } from 'lucide-react'
import type { GeoData } from '../types'

interface Props {
  geo: GeoData
  dark: boolean
}

let worldRegistered = false

function ensureWorldMap() {
  if (worldRegistered) return
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const topo = worldAtlas as any
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const geoJson = feature(topo, topo.objects.countries) as any
  echarts.registerMap('world_mj', geoJson)
  worldRegistered = true
}

export default function GeoMapView({ geo, dark }: Props) {
  const mapRef = useRef<HTMLDivElement>(null)
  const [metricMode, setMetricMode] = useState<'value' | 'profit'>('value')

  const showProfitToggle = geo.has_profit

  useEffect(() => {
    if (!geo.supports_world_map || !mapRef.current) return
    ensureWorldMap()
    const chart = echarts.init(mapRef.current, dark ? 'dark' : undefined)

    const values = geo.items.map((item) => ({
      name: item.name,
      value: metricMode === 'profit' ? (item.profit ?? 0) : item.value,
      records: item.records,
      profit: item.profit,
      baseValue: item.value,
    }))
    const nums = values.map((v) => v.value)
    const min = nums.length ? Math.min(...nums, 0) : 0
    const max = nums.length ? Math.max(...nums, 1) : 1

    chart.setOption({
      backgroundColor: 'transparent',
      tooltip: {
        trigger: 'item',
        confine: true,
        formatter: (p: unknown) => {
          const item = p as { name: string; data?: { baseValue: number; profit?: number; records: number } }
          if (!item.data) return `<strong>${item.name}</strong><br/>No data`
          let html = `<strong>${item.name}</strong><br/>${geo.metric}: ${item.data.baseValue.toLocaleString()}`
          if (item.data.profit !== undefined) {
            html += `<br/>Profit/Loss: ${item.data.profit.toLocaleString()}`
          }
          html += `<br/>Records: ${item.data.records}`
          return html
        },
      },
      visualMap: {
        min,
        max,
        left: 16,
        bottom: 16,
        calculable: true,
        inRange: {
          color:
            metricMode === 'profit'
              ? ['#ef4444', '#f59e0b', '#10b981']
              : dark
                ? ['#1e293b', '#4f46e5', '#22d3ee']
                : ['#e0e7ff', '#6366f1', '#06b6d4'],
        },
        textStyle: { color: dark ? '#cbd5e1' : '#334155', fontSize: 10 },
      },
      series: [
        {
          type: 'map',
          map: 'world_mj',
          roam: true,
          emphasis: {
            label: { show: false },
            itemStyle: { areaColor: '#818cf8' },
          },
          itemStyle: {
            areaColor: dark ? '#1e293b' : '#e2e8f0',
            borderColor: dark ? '#334155' : '#cbd5e1',
            borderWidth: 0.6,
          },
          data: values,
        },
      ],
    })

    const ro = new ResizeObserver(() => chart.resize())
    ro.observe(mapRef.current)
    return () => {
      ro.disconnect()
      chart.dispose()
    }
  }, [geo, dark, metricMode])

  const maxVal = Math.max(...geo.items.map((i) => Math.abs(metricMode === 'profit' ? (i.profit ?? 0) : i.value)), 1)

  return (
    <div className="space-y-4">
      <div className="glass-card rounded-2xl p-4 sm:p-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-indigo-500/10 text-indigo-500 flex items-center justify-center">
              {geo.supports_world_map ? <Globe className="w-5 h-5" /> : <MapPin className="w-5 h-5" />}
            </div>
            <div>
              <h3 className="text-sm sm:text-base font-semibold text-slate-900 dark:text-white">
                Geographical Performance ({geo.column})
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Level: {geo.level} • Metric: {metricMode === 'profit' ? 'Profit / Loss' : geo.metric}
              </p>
            </div>
          </div>

          {showProfitToggle && (
            <div className="inline-flex rounded-xl p-1 bg-slate-100 dark:bg-slate-800 self-start">
              <button
                type="button"
                onClick={() => setMetricMode('value')}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium transition ${
                  metricMode === 'value' ? 'bg-indigo-600 text-white shadow' : 'text-slate-600 dark:text-slate-300'
                }`}
              >
                {geo.metric}
              </button>
              <button
                type="button"
                onClick={() => setMetricMode('profit')}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium transition ${
                  metricMode === 'profit' ? 'bg-indigo-600 text-white shadow' : 'text-slate-600 dark:text-slate-300'
                }`}
              >
                Profit / Loss
              </button>
            </div>
          )}
        </div>

        {geo.supports_world_map ? (
          <div ref={mapRef} className="w-full h-[320px] sm:h-[420px] rounded-xl overflow-hidden bg-slate-50 dark:bg-slate-950/50" />
        ) : (
          <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-950/50 text-xs text-slate-500 dark:text-slate-400">
            Showing regional breakdown for <strong>{geo.column}</strong> ({geo.level}-level data). Upload country-level names for the interactive world map.
          </div>
        )}
      </div>

      {/* Location Ranking */}
      <div className="glass-card rounded-2xl p-4 sm:p-5">
        <h4 className="text-sm font-semibold text-slate-900 dark:text-white mb-3">
          Location Breakdown ({geo.items.length})
        </h4>
        <div className="space-y-2.5 max-h-[340px] overflow-y-auto pr-1">
          {geo.items.map((item) => {
            const val = metricMode === 'profit' ? (item.profit ?? 0) : item.value
            const pct = Math.min(100, (Math.abs(val) / maxVal) * 100)
            const isNeg = val < 0
            return (
              <div key={item.name} className="flex items-center gap-3">
                <div className="w-28 sm:w-40 text-xs sm:text-sm font-medium text-slate-800 dark:text-slate-200 truncate">
                  {item.name}
                </div>
                <div className="flex-1 h-2.5 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                  <div
                    className={`h-full rounded-full ${isNeg ? 'bg-rose-500' : 'bg-gradient-to-r from-indigo-500 to-cyan-400'}`}
                    style={{ width: `${Math.max(4, pct)}%` }}
                  />
                </div>
                <div className={`w-24 text-right text-xs sm:text-sm font-semibold tabular-nums ${isNeg ? 'text-rose-500' : 'text-slate-900 dark:text-white'}`}>
                  {val.toLocaleString(undefined, { maximumFractionDigits: 0 })}
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
