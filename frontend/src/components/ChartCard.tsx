import { useEffect, useRef } from 'react'
import * as echarts from 'echarts'
import { Download } from 'lucide-react'
import type { ChartSpec } from '../types'

interface Props {
  spec: ChartSpec
  dark: boolean
  height?: number
}

const PALETTE = ['#6366f1', '#06b6d4', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#14b8a6']

export default function ChartCard({ spec, dark, height = 300 }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const chartRef = useRef<echarts.ECharts | null>(null)

  useEffect(() => {
    if (!containerRef.current) return
    const chart = echarts.init(containerRef.current, dark ? 'dark' : undefined)
    chartRef.current = chart

    const textColor = dark ? '#cbd5e1' : '#334155'
    const splitLine = dark ? 'rgba(148,163,184,0.12)' : 'rgba(100,116,139,0.16)'
    const bg = 'transparent'

    let option: echarts.EChartsOption = {
      backgroundColor: bg,
      color: PALETTE,
      tooltip: {
        trigger: spec.type === 'donut' || spec.type === 'scatter' || spec.type === 'heatmap' ? 'item' : 'axis',
        confine: true,
      },
    }

    if (spec.type === 'bar' || spec.type === 'histogram') {
      option = {
        ...option,
        legend: spec.series && spec.series.length > 1 ? { bottom: 0, textStyle: { color: textColor, fontSize: 11 } } : undefined,
        grid: { left: 12, right: 16, top: 20, bottom: spec.series && spec.series.length > 1 ? 42 : 24, containLabel: true },
        xAxis: {
          type: 'category',
          data: spec.labels || [],
          axisLabel: { color: textColor, fontSize: 11, rotate: (spec.labels?.length || 0) > 6 ? 25 : 0 },
          axisLine: { lineStyle: { color: splitLine } },
        },
        yAxis: {
          type: 'value',
          axisLabel: { color: textColor, fontSize: 11 },
          splitLine: { lineStyle: { color: splitLine } },
        },
        series: (spec.series || []).map((s) => ({
          name: s.name,
          type: 'bar',
          data: s.data,
          barMaxWidth: 38,
          itemStyle: {
            borderRadius: [6, 6, 0, 0],
            color: spec.id === 'loss_products' ? '#ef4444' : undefined,
          },
        })),
      }
    } else if (spec.type === 'line' || spec.type === 'area') {
      option = {
        ...option,
        legend: spec.series && spec.series.length > 1 ? { bottom: 0, textStyle: { color: textColor, fontSize: 11 } } : undefined,
        grid: { left: 12, right: 16, top: 20, bottom: spec.series && spec.series.length > 1 ? 42 : 24, containLabel: true },
        xAxis: {
          type: 'category',
          data: spec.labels || [],
          boundaryGap: false,
          axisLabel: { color: textColor, fontSize: 11 },
          axisLine: { lineStyle: { color: splitLine } },
        },
        yAxis: {
          type: 'value',
          axisLabel: { color: textColor, fontSize: 11 },
          splitLine: { lineStyle: { color: splitLine } },
        },
        series: (spec.series || []).map((s) => ({
          name: s.name,
          type: 'line',
          smooth: true,
          symbolSize: 6,
          data: s.data,
          areaStyle: spec.type === 'area' ? { opacity: 0.16 } : undefined,
        })),
      }
    } else if (spec.type === 'donut') {
      const labels = spec.labels || []
      const data = (spec.series?.[0]?.data || []).map((val, idx) => ({
        name: labels[idx] || `Item ${idx + 1}`,
        value: val,
      }))
      option = {
        ...option,
        legend: { bottom: 0, type: 'scroll', textStyle: { color: textColor, fontSize: 11 } },
        series: [
          {
            type: 'pie',
            radius: ['44%', '70%'],
            center: ['50%', '44%'],
            avoidLabelOverlap: true,
            itemStyle: { borderRadius: 6, borderColor: dark ? '#0f172a' : '#fff', borderWidth: 2 },
            label: { show: false },
            data,
          },
        ],
      }
    } else if (spec.type === 'scatter') {
      option = {
        ...option,
        grid: { left: 16, right: 20, top: 20, bottom: 32, containLabel: true },
        xAxis: {
          name: spec.x_label || '',
          nameLocation: 'middle',
          nameGap: 22,
          type: 'value',
          axisLabel: { color: textColor, fontSize: 10 },
          splitLine: { lineStyle: { color: splitLine } },
        },
        yAxis: {
          name: spec.y_label || '',
          type: 'value',
          axisLabel: { color: textColor, fontSize: 10 },
          splitLine: { lineStyle: { color: splitLine } },
        },
        tooltip: {
          trigger: 'item',
          formatter: (p: unknown) => {
            const pt = p as { data: [number, number, string] }
            return `<strong>${pt.data[2] || 'Record'}</strong><br/>${spec.x_label}: ${pt.data[0].toLocaleString()}<br/>${spec.y_label}: ${pt.data[1].toLocaleString()}`
          },
        },
        series: [
          {
            type: 'scatter',
            symbolSize: 11,
            itemStyle: { color: '#6366f1', opacity: 0.85 },
            data: (spec.points || []).map((pt) => [pt.x, pt.y, pt.label]),
          },
        ],
      }
    } else if (spec.type === 'heatmap') {
      const cols = spec.columns || []
      option = {
        ...option,
        grid: { left: 10, right: 10, top: 10, bottom: 48, containLabel: true },
        xAxis: { type: 'category', data: cols, axisLabel: { color: textColor, fontSize: 10, rotate: 30 } },
        yAxis: { type: 'category', data: cols, axisLabel: { color: textColor, fontSize: 10 } },
        visualMap: {
          min: -1,
          max: 1,
          calculable: false,
          orient: 'horizontal',
          left: 'center',
          bottom: 0,
          itemHeight: 110,
          itemWidth: 10,
          inRange: { color: ['#ef4444', dark ? '#1e293b' : '#f1f5f9', '#10b981'] },
          textStyle: { color: textColor, fontSize: 10 },
        },
        series: [
          {
            type: 'heatmap',
            data: spec.matrix || [],
            label: { show: cols.length <= 6, fontSize: 10, color: dark ? '#f8fafc' : '#0f172a' },
          },
        ],
      }
    }

    chart.setOption(option)
    const ro = new ResizeObserver(() => chart.resize())
    ro.observe(containerRef.current)
    return () => {
      ro.disconnect()
      chart.dispose()
      chartRef.current = null
    }
  }, [spec, dark])

  const handleDownload = () => {
    if (!chartRef.current) return
    const url = chartRef.current.getDataURL({
      type: 'png',
      pixelRatio: 2,
      backgroundColor: dark ? '#0f172a' : '#ffffff',
    })
    const a = document.createElement('a')
    a.href = url
    a.download = `${spec.title.replace(/\s+/g, '_')}_AnalystMJ.png`
    a.click()
  }

  return (
    <div className="glass-card rounded-2xl p-4 sm:p-5 flex flex-col">
      <div className="flex items-center justify-between gap-2 mb-3">
        <h3 className="text-sm sm:text-base font-semibold text-slate-900 dark:text-white truncate">
          {spec.title}
        </h3>
        <button
          type="button"
          onClick={handleDownload}
          title="Download chart as PNG"
          className="p-1.5 rounded-lg text-slate-400 hover:text-indigo-500 hover:bg-slate-100 dark:hover:bg-slate-800 transition shrink-0"
        >
          <Download className="w-4 h-4" />
        </button>
      </div>
      <div ref={containerRef} style={{ height }} className="w-full" />
    </div>
  )
}
