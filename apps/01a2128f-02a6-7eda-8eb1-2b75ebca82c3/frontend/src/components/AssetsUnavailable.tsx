import { CloudOff } from 'lucide-react'

/** The app no longer has a data connection, so no asset records exist to show. */
export default function AssetsUnavailable() {
  return (
    <section
      data-walkthrough="assets"
      className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm"
    >
      <div className="px-5 py-3.5">
        <h2 className="text-base font-semibold text-slate-900">Assets</h2>
      </div>
      <div
        role="status"
        className="mx-5 mb-5 flex items-start gap-3 rounded-lg border border-dashed border-slate-300 bg-slate-50 px-4 py-5 text-sm"
      >
        <CloudOff className="mt-0.5 size-5 shrink-0 text-slate-500" />
        <div>
          <p className="font-medium text-slate-800">Live asset data is not available</p>
          <p className="mt-1 text-slate-600">
            This app is no longer connected to Salesforce, so it does not read or sync asset
            records. No sample or previously synced data is shown.
          </p>
        </div>
      </div>
    </section>
  )
}
