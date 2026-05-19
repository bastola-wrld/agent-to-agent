const STATUS_STYLES = {
  pending:    'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
  processing: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
  shipped:    'bg-purple-500/20 text-purple-400 border-purple-500/30',
  delivered:  'bg-emerald-500/20 text-emerald-400 border-emerald-500/30',
  cancelled:  'bg-slate-500/20 text-slate-400 border-slate-500/30',
  failed:     'bg-red-500/20 text-red-400 border-red-500/30',
}

function Badge({ status }) {
  const style = STATUS_STYLES[status] || STATUS_STYLES.pending
  return (
    <span className={`text-xs px-2 py-0.5 rounded-full border font-medium ${style}`}>
      {status}
    </span>
  )
}

export default function OrderTable({ orders }) {
  if (!orders?.length) {
    return (
      <div className="text-center text-slate-700 text-sm py-8">No orders found.</div>
    )
  }

  return (
    <div className="overflow-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-slate-800">
            {['ID', 'Customer', 'Status', 'Total', 'Date'].map((h) => (
              <th key={h} className="text-left text-xs font-semibold text-slate-500 uppercase tracking-wider pb-2 pr-4">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800/50">
          {orders.map((order) => (
            <tr key={order.id} className="hover:bg-slate-800/20 transition-colors">
              <td className="py-2 pr-4">
                <span className="text-slate-400 font-mono text-xs">#{order.id}</span>
              </td>
              <td className="py-2 pr-4">
                <div>
                  <p className="text-slate-200 font-medium text-xs">{order.customer}</p>
                  <p className="text-slate-600 text-xs">{order.customer_email}</p>
                </div>
              </td>
              <td className="py-2 pr-4">
                <Badge status={order.status} />
              </td>
              <td className="py-2 pr-4">
                <span className="text-slate-200 font-semibold text-xs">
                  £{order.total?.toFixed(2)}
                </span>
              </td>
              <td className="py-2">
                <span className="text-slate-600 text-xs">
                  {order.created_at ? new Date(order.created_at).toLocaleDateString('en-GB') : '—'}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
