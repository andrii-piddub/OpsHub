import { useRef, useState } from 'react'
import { useSupportCasesList } from '../hooks/useSupportCasesListFromDB'
import type { SupportCasesPar } from '../pages/SupportCasesPage'

type Props = SupportCasesPar & {
  value: number | null
  fallbackLabel: string | null
  disabled: boolean
  onChange: (value: number | null) => void
}

export default function LookupDialog({ value, fallbackLabel, disabled, onChange, handleErrors }: Props) {
  const { casses: cases, casesLoading, casesErrors } = useSupportCasesList({ handleErrors })
  const dialog = useRef<HTMLDialogElement>(null)
  const [query, setQuery] = useState('')
  const search = query.trim().toLowerCase()
  const matches = cases.filter(item => `${item.case_id} ${item.subject}`.toLowerCase().includes(search))
  const selected = cases.find(item => item.id === value)
  const label = selected?.case_id ?? (value !== null ? fallbackLabel : null) ?? 'Choose support case'

  function choose(id: number | null) {
    onChange(id)
    dialog.current?.close()
  }

  return (
    <>
      <button className="btn lookup-trigger" type="button" disabled={disabled} onClick={() => dialog.current?.showModal()}>
        {label}
      </button>
      <dialog className="lookup-dialog" ref={dialog} aria-label="Choose support case">
        <h2>Choose support case</h2>
        <input aria-label="Search by case number or subject" placeholder="Case number or subject"
          value={query} onChange={event => setQuery(event.target.value)} />
        {casesLoading && <p>Loading support cases...</p>}
        {casesErrors && <p role="alert">{casesErrors}</p>}
        {!casesLoading && !casesErrors && matches.length === 0 && <p>No support cases found.</p>}
        <ul>
          {matches.map(item => (
            <li key={item.id}>
              <button className="link-button" type="button" onClick={() => choose(item.id)}>{item.case_id}</button>
              {' '}{item.subject}
            </li>
          ))}
        </ul>
        <div className="lookup-actions">
          <button className="btn" type="button" onClick={() => choose(null)}>Clear selection</button>
          <button className="btn btn-save" type="button" onClick={() => dialog.current?.close()}>Close</button>
        </div>
      </dialog>
    </>
  )
}
