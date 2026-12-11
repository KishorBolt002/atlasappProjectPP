import { Boxes } from 'lucide-react'

export default function Header() {
  return (
    <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-white px-6 py-3.5">
      <div className="flex items-center gap-3">
        <span className="grid size-9 place-items-center rounded-xl bg-gradient-to-br from-blue-600 to-fuchsia-500 text-white shadow-sm">
          <Boxes className="size-5" />
        </span>
        <h1 className="text-lg font-semibold tracking-tight text-slate-900">Asset Viewer</h1>
      </div>
    </header>
  )
}
