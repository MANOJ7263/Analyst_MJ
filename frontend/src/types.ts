export interface KpiCard {
  label: string
  value: number | string | null
  formatted: string
  subtext: string
  tone: 'positive' | 'negative' | 'neutral' | 'accent' | 'warning'
}

export interface InsightItem {
  title: string
  body: string
  kind: 'discovery' | 'positive' | 'negative' | 'warning' | 'opportunity' | 'recommendation'
  impact: 'high' | 'medium' | 'low'
}

export interface ChartSpec {
  id: string
  title: string
  type: 'bar' | 'line' | 'area' | 'donut' | 'scatter' | 'histogram' | 'heatmap'
  labels?: string[]
  series?: { name: string; data: number[] }[]
  x_label?: string
  y_label?: string
  points?: { x: number; y: number; label: string }[]
  columns?: string[]
  matrix?: [number, number, number][]
}

export interface GeoData {
  level: 'country' | 'region' | 'city'
  column: string
  metric: string
  secondary_metric: string | null
  has_profit: boolean
  supports_world_map: boolean
  items: {
    name: string
    value: number
    records: number
    profit?: number
    secondary?: number
  }[]
}

export interface ColumnProfile {
  name: string
  type: 'numeric' | 'categorical' | 'datetime' | 'text' | 'boolean'
  missing: number
  missing_pct: number
  unique: number
  invalid?: number
  is_currency?: boolean
  geo_role?: string
  sample_values: string[]
  stats?: Record<string, number | string | null>
  top_values?: { value: string; count: number }[]
}

export interface AnalysisResponse {
  id: string
  filename: string
  sheets: string[]
  sheet_name: string
  classification: {
    domain: string
    label: string
    active_domain: string
    active_label: string
    confidence: number
    reasons: string[]
    candidates: { domain: string; label: string; score: number }[]
  }
  profile: {
    row_count: number
    col_count: number
    empty_rows_ignored: number
    missing_cells: number
    completeness_pct: number
    duplicate_rows: number
    invalid_values: number
    outlier_count: number
    quality_score: number
    numeric_columns: string[]
    categorical_columns: string[]
    datetime_columns: string[]
    text_columns: string[]
    geo_columns: Record<string, string>
    columns: ColumnProfile[]
    correlations: {
      columns: string[]
      pairs: { col_a: string; col_b: string; r: number; direction: string; strength: string }[]
      matrix: [number, number, number][]
    }
  }
  kpis: KpiCard[]
  insights: InsightItem[]
  charts: ChartSpec[]
  geo: GeoData | null
  assumptions: string[]
  limitations: string[]
  table: {
    columns: string[]
    rows: Record<string, unknown>[]
    total_rows: number
    truncated: boolean
  }
}

export interface HistoryItem {
  id: string
  filename: string
  sheet_name: string
  domain: string
  confidence: number
  row_count: number
  col_count: number
  summary: KpiCard[]
  created_at: string
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  engine?: string
}
