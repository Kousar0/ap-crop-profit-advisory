export function ProfitComparisonChart({ crops }) {
  if (!crops || crops.length === 0) return null
  const maxVal = Math.max(...crops.map((c) => Math.max(c.best_profit, 1000)))

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm">
      <div className="flex items-center justify-between mb-3">
        <h3 className="font-bold text-sm text-slate-800">Profit Comparison & Risk Range (₹)</h3>
        <div className="flex gap-3 text-[11px] text-slate-500">
          <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 rounded bg-rose-400 inline-block" /> Worst</span>
          <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 rounded bg-emerald-600 inline-block" /> Expected</span>
          <span className="flex items-center gap-1"><span className="w-2.5 h-2.5 rounded bg-sky-500 inline-block" /> Best</span>
        </div>
      </div>
      <div className="space-y-3">
        {crops.map((c) => {
          const expPct = Math.max(4, Math.min(100, (c.expected_profit / maxVal) * 100))
          const bestPct = Math.max(4, Math.min(100, (c.best_profit / maxVal) * 100))
          const worstPct = Math.max(2, Math.min(100, (Math.max(0, c.worst_profit) / maxVal) * 100))
          return (
            <div key={c.crop} className="space-y-1">
              <div className="flex justify-between text-xs font-semibold">
                <span className="capitalize text-slate-800">{c.crop}</span>
                <span className="text-emerald-700">₹{c.expected_profit.toLocaleString()}</span>
              </div>
              <div className="relative h-4 bg-slate-100 rounded-full overflow-hidden">
                <div className="absolute top-0 left-0 h-full bg-sky-400/50 rounded-full transition-all duration-300" style={{ width: `${bestPct}%` }} />
                <div className="absolute top-0 left-0 h-full bg-emerald-600 rounded-full transition-all duration-300" style={{ width: `${expPct}%` }} />
                <div className="absolute top-0 left-0 h-full bg-rose-400/80 rounded-full transition-all duration-300" style={{ width: `${worstPct}%` }} />
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

export function LivePriceSparkline({ history }) {
  if (!history || history.length < 2) return null
  const crops = Object.keys(history[0] || {})
  return (
    <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 mt-2">
      {crops.map((crop) => {
        const vals = history.map((h) => h[crop]).filter((v) => typeof v === 'number')
        if (vals.length < 2) return null
        const min = Math.min(...vals)
        const max = Math.max(...vals)
        const span = max - min || 1
        const pts = vals
          .map((v, i) => `${(i / (vals.length - 1)) * 100},${28 - ((v - min) / span) * 24}`)
          .join(' ')
        const latest = vals[vals.length - 1]
        const prev = vals[vals.length - 2]
        const up = latest >= prev
        return (
          <div key={crop} className="bg-emerald-900/50 border border-emerald-700/50 rounded-xl px-2.5 py-1.5">
            <div className="flex justify-between items-center text-[11px]">
              <span className="capitalize text-emerald-200 font-medium">{crop}</span>
              <span className={`font-bold ${up ? 'text-emerald-300' : 'text-rose-300'}`}>
                ₹{latest.toLocaleString()}
              </span>
            </div>
            <svg viewBox="0 0 100 30" className="w-full h-6 mt-0.5 overflow-visible">
              <polyline
                fill="none"
                stroke={up ? '#34d399' : '#fb7185'}
                strokeWidth="2.5"
                points={pts}
              />
            </svg>
          </div>
        )
      })}
    </div>
  )
}
