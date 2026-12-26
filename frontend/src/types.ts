export interface PriceTick {
  exchange: string
  symbol: string
  price: number
  change_24h_pct: number
  low_24h: number
  high_24h: number
  timestamp: string
}

export interface PriceComparison {
  symbol: string
  binance_price: number
  bybit_price: number
  spread_abs: number
  spread_pct: number
}

export interface CorrelationResult {
  symbol1: string
  symbol2: string
  correlation: number
  meaning: string
  timestamp: string
}

export interface AnomalyResult {
  symbol: string
  price: number
  baseline_mean: number
  baseline_std: number
  deviation: number
  is_anomaly: boolean
  status: string
  timestamp: string
}

export interface MarketSnapshot {
  binance: PriceTick[]
  bybit: PriceTick[]
  comparisons: PriceComparison[]
  correlations: CorrelationResult[]
  anomalies: AnomalyResult[]
}
