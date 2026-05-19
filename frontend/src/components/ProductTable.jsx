const STOCK_STYLES = {
  in_stock:    'bg-emerald-500/20 text-emerald-400 border-emerald-500/30',
  low_stock:   'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
  out_of_stock:'bg-red-500/20 text-red-400 border-red-500/30',
}

function StockBadge({ status, stock }) {
  const style = STOCK_STYLES[status] || STOCK_STYLES.in_stock
  return (
    <span className={`text-xs px-2 py-0.5 rounded-full border font-medium ${style}`}>
      {stock} {status === 'out_of_stock' ? '— OUT' : status === 'low_stock' ? '— LOW' : ''}
    </span>
  )
}

function StockBar({ stock, reorder }) {
  const max = Math.max(stock, reorder * 3, 10)
  const pct = Math.min((stock / max) * 100, 100)
  const color = stock === 0 ? 'bg-red-500' : stock <= reorder ? 'bg-yellow-500' : 'bg-emerald-500'
  return (
    <div className="w-full bg-slate-800 rounded-full h-1 mt-1">
      <div className={`${color} h-1 rounded-full transition-all`} style={{ width: `${pct}%` }} />
    </div>
  )
}

export default function ProductTable({ products }) {
  if (!products?.length) {
    return (
      <div className="text-center text-slate-700 text-sm py-8">No products found.</div>
    )
  }

  return (
    <div className="overflow-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-slate-800">
            {['SKU', 'Product', 'Price', 'Stock', 'Warehouse'].map((h) => (
              <th key={h} className="text-left text-xs font-semibold text-slate-500 uppercase tracking-wider pb-2 pr-4">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800/50">
          {products.map((p) => (
            <tr key={p.id} className="hover:bg-slate-800/20 transition-colors">
              <td className="py-2 pr-4">
                <span className="text-slate-500 font-mono text-xs">{p.sku}</span>
              </td>
              <td className="py-2 pr-4">
                <div>
                  <p className="text-slate-200 font-medium text-xs">{p.name}</p>
                  <p className="text-slate-600 text-xs">{p.category}</p>
                </div>
              </td>
              <td className="py-2 pr-4">
                <span className="text-slate-200 font-semibold text-xs">£{p.price?.toFixed(2)}</span>
              </td>
              <td className="py-2 pr-4">
                <StockBadge status={p.stock_status} stock={p.stock} />
                <StockBar stock={p.stock} reorder={p.reorder_point} />
              </td>
              <td className="py-2">
                <span className="text-slate-600 text-xs">{p.warehouse}</span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
