import { useState } from 'react'
import { Link } from 'react-router'
import { createSupportCase } from '../api/supportcases'
import { ApiErrors } from '../api/ApiError'
import { acumaticaConnect } from '../api/acumaticaEmployee'
import type { SupportCasesPar } from '../pages/SupportCasesPage'

export default function CreateSupportCase({ handleErrors }: SupportCasesPar) {
  const [subject, setSubject] = useState('')
  const [contactId, setContactId] = useState('')
  const [description, setDescription] = useState('')
  const [account, setAccount] = useState('')
  const [caseClass, setCaseClass] = useState('')
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const [needsConnection, setNeedsConnection] = useState(false)
  const [created, setCreated] = useState('')

  async function submit(event: React.SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    if (pending || !subject.trim() || !contactId || !Number.isInteger(Number(contactId)) || Number(contactId) < 1 || Number(contactId) > 2147483647) return
    setPending(true)
    setError('')
    setCreated('')
    setNeedsConnection(false)
    try {
      const result = await createSupportCase({ subject: subject.trim(), contact_id: Number(contactId), description, business_account: account.trim(), case_class: caseClass.trim() })
      setCreated(result.case_id)
      setSubject('')
      setContactId('')
      setDescription('')
      setAccount('')
      setCaseClass('')
    } catch (err) {
      await handleErrors(err)
      setNeedsConnection(err instanceof ApiErrors && err.code === 'acumatica_auth_required')
      setError(err instanceof Error ? err.message : 'Could not create the case.')
    } finally {
      setPending(false)
    }
  }

  return <section className="page-section">
    <header className="page-heading">
      <p className="page-eyebrow">Acumatica</p>
      <h1>Create support case</h1>
      <p>Record a customer issue and send it to Acumatica.</p>
    </header>
    <form className="workitem-form" onSubmit={submit}>
      <label htmlFor="case-subject">Subject</label>
      <input id="case-subject" required maxLength={255} value={subject} onChange={e => setSubject(e.target.value)} />
      <label htmlFor="case-contact">Contact ID</label>
      <input id="case-contact" type="number" required min="1" max="2147483647" step="1" aria-describedby="case-contact-help" value={contactId} onChange={e => setContactId(e.target.value)} />
      <p id="case-contact-help" className="field-hint">Enter the ID of an existing contact in Acumatica.</p>
      <label htmlFor="case-description">Description</label>
      <textarea id="case-description" maxLength={20000} value={description} onChange={e => setDescription(e.target.value)} />
      <label htmlFor="case-account">Business account ID (optional)</label>
      <input id="case-account" maxLength={100} value={account} onChange={e => setAccount(e.target.value)} />
      <label htmlFor="case-class">Case class ID (optional)</label>
      <input id="case-class" maxLength={100} value={caseClass} onChange={e => setCaseClass(e.target.value)} />
      <button disabled={pending} type="submit">{pending ? 'Creating...' : 'Create case'}</button>
    </form>
    {error && <p className="form-message form-message--error" role="alert">{error}</p>}
    {needsConnection && <button className="btn form-connect" type="button" onClick={() => acumaticaConnect('createcase')}>Connect to Acumatica</button>}
    {created && <p className="form-message form-message--success" role="status">Case {created} created. <Link to="/supportcases">View support cases</Link></p>}
  </section>
}
