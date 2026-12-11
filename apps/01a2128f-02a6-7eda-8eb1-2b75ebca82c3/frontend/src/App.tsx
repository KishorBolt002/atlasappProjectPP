import { useCallback, useEffect, useState } from 'react'
import client from '@/api/client'
import type { components } from '@/api/schema'
import { errorMessage } from '@/lib/format'
import Header from './components/Header'
import AssetsUnavailable from './components/AssetsUnavailable'
import NotesCard from './components/NotesCard'

type Note = components['schemas']['NoteOut']

export default function App() {
  const [notes, setNotes] = useState<Note[] | null>(null)
  const [notesError, setNotesError] = useState<string | null>(null)

  const loadNotes = useCallback(async () => {
    const n = await client.GET('/api/notes/')
    if (n.data) {
      setNotes(n.data)
      setNotesError(null)
    } else {
      setNotesError(errorMessage(n.error, `Request failed (${n.response.status})`))
    }
  }, [])

  useEffect(() => {
    void loadNotes()
  }, [loadNotes])

  async function saveNote(text: string): Promise<string | null> {
    const r = await client.POST('/api/notes/', { body: { text } })
    if (r.error || !r.data) return errorMessage(r.error, `Request failed (${r.response.status})`)
    await loadNotes()
    return null
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <Header />
      <main className="mx-auto flex max-w-[1280px] flex-col gap-5 px-6 py-6">
        <AssetsUnavailable />
        <NotesCard notes={notes} loadError={notesError} onRetry={loadNotes} onSave={saveNote} />
      </main>
    </div>
  )
}
