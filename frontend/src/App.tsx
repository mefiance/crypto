import './App.css'
import type { PriceTick } from './types.ts'
import { useMarketSocket } from './useMarketSocket.ts'

function formatUsd(value: number): string {
  return value.toLocaleString('en-US', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })
}

function Sparkline({ points }: { points: number[] }) {
  if (points.length < 2) {
    return <div className="sparkline-empty">Collecting live ticks…</div>
  }
  const width = 220
  const height = 44
  const min = Math.min(...points)
  const max = Math.max(...points)
  const range = max - min || 1

  const coords = points
    .map((p, idx) => {
      const x = (idx / (points.length - 1)) * width
      const y = height - ((p - min) / range) * (height - 8) - 4
      return `${x.toFixed(1)},${y.toFixed(1)}`
    })
    .join(' ')

  const rising = points[points.length - 1] >= points[0]
  const stroke = rising ? '#22c55e' : '#ef4444'

  return (
    <svg className="sparkline" viewBox={`0 0 ${width} ${height}`} aria-label="Live price trend">
      <polyline fill="none" stroke={stroke} strokeWidth="2" points={coords} />
    </svg>
  )
}

function App() {
  const { snapshot, status, history, lastUpdated } = useMarketSocket()

  const binanceBySymbol = new Map<string, PriceTick>(
    (snapshot?.binance ?? []).map((t) => [t.symbol, t]),
  )
  const bybitBySymbol = new Map<string, PriceTick>(
    (snapshot?.bybit ?? []).map((t) => [t.symbol, t]),
  )
  const symbols = Array.from(
    new Set([...binanceBySymbol.keys(), ...bybitBySymbol.keys()]),
  )

  return (
    <div className="dashboard">
      <header className="topbar">
        <div>
          <h1>Crypto Analytics Monitor</h1>
          <p className="subtitle">Live Binance &amp; Bybit stream · Rolling Z-score &amp; Correlation</p>
        </div>
        <div className="status-group">
          <span className={`status-pill status-${status}`}>
            <span className="dot" />
            {status === 'connected' ? 'WS LIVE' : status.toUpperCase()}
          </span>
          {lastUpdated && <span className="timestamp">Updated {lastUpdated}</span>}
        </div>
      </header>

      {!snapshot || symbols.length === 0 ? (
        <div className="empty-state">
          Waiting for first market snapshot from FastAPI backend…
        </div>
      ) : (
        <>
          <section className="cards-grid">
            {symbols.map((symbol) => {
              const binance = binanceBySymbol.get(symbol)
              const bybit = bybitBySymbol.get(symbol)
              const primary = binance ?? bybit
              const change = primary?.change_24h_pct ?? 0
              const isPositive = change >= 0

              return (
                <article key={symbol} className="card">
                  <div className="card-header">
                    <span className="symbol">{symbol}</span>
                    <span className={`change-badge ${isPositive ? 'up' : 'down'}`}>
                      {isPositive ? '+' : ''}
                      {change.toFixed(2)}%
                    </span>
                  </div>

                  <div className="primary-price">
                    ${primary ? formatUsd(primary.price) : '—'}
                  </div>

                  <div className="exchange-rows">
                    <div className="exchange-row">
                      <span>Binance</span>
                      <strong>{binance ? `$${formatUsd(binance.price)}` : '—'}</strong>
                    </div>
                    <div className="exchange-row">
                      <span>Bybit</span>
                      <strong>{bybit ? `$${formatUsd(bybit.price)}` : '—'}</strong>
                    </div>
                    {primary && (
                      <div className="exchange-row muted">
                        <span>24h Range</span>
                        <span>
                          ${formatUsd(primary.low_24h)} – ${formatUsd(primary.high_24h)}
                        </span>
                      </div>
                    )}
                  </div>

                  <Sparkline points={history[symbol] ?? []} />
                </article>
              )
            })}
          </section>

          <section className="panels-grid">
            <div className="panel">
              <h2>Cross-Exchange Spread</h2>
              <table>
                <thead>
                  <tr>
                    <th>Pair</th>
                    <th>Binance</th>
                    <th>Bybit</th>
                    <th>Spread</th>
                  </tr>
                </thead>
                <tbody>
                  {snapshot.comparisons.map((c) => (
                    <tr key={c.symbol}>
                      <td className="mono">{c.symbol}</td>
                      <td>${formatUsd(c.binance_price)}</td>
                      <td>${formatUsd(c.bybit_price)}</td>
                      <td className="mono">
                        ${formatUsd(c.spread_abs)} ({c.spread_pct.toFixed(3)}%)
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="panel">
              <h2>Anomaly Detection (30d Z-Score)</h2>
              <table>
                <thead>
                  <tr>
                    <th>Pair</th>
                    <th>Baseline Mean</th>
                    <th>Z-Score</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {snapshot.anomalies.map((a) => (
                    <tr key={a.symbol}>
                      <td className="mono">{a.symbol}</td>
                      <td>${formatUsd(a.baseline_mean)}</td>
                      <td className="mono">{a.deviation.toFixed(2)}σ</td>
                      <td>
                        <span className={`tag ${a.is_anomaly ? 'tag-alert' : 'tag-ok'}`}>
                          {a.is_anomaly ? 'ANOMALY' : 'NORMAL'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="panel panel-wide">
              <h2>Pairwise Correlation (Daily Close)</h2>
              <div className="corr-list">
                {snapshot.correlations.map((corr) => {
                  const key = `${corr.symbol1}-${corr.symbol2}`
                  const widthPct = Math.min(100, Math.abs(corr.correlation) * 100)
                  return (
                    <div key={key} className="corr-item">
                      <div className="corr-header">
                        <span className="mono">
                          {corr.symbol1} / {corr.symbol2}
                        </span>
                        <span>
                          <strong>{corr.correlation.toFixed(2)}</strong> · {corr.meaning}
                        </span>
                      </div>
                      <div className="bar-track">
                        <div className="bar-fill" style={{ width: `${widthPct}%` }} />
                      </div>
                    </div>
                  )
                })}
              </div>
            </div>
          </section>
        </>
      )}
    </div>
  )
}

export default App
