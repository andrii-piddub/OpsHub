import { getCsrfToken } from './auth'
import {ApiErrors} from './ApiError'
export type SupportCases={
    id:number,
    case_id:string,
    business_account: string,
    subject:string,
    status:string,
    reason:string,
    severity:string,
    priority:string,
    owner_employee_name:string,
    workgroup:string,
    case_class:string,
    reported_on: string | null,
    last_incoming_activity: string | null,
    last_outgoing_activity: string | null,
    contract:string,
    billable: boolean | null,
    active: boolean | null,
    description:string,
    contact_name:string,
    status_code:string,
    closed_at: string | null

}

type SupportCasesResponse = {
  cases: SupportCases[]
}
export type WorkItemOrdering = 'created_at' | '-created_at'
export async function getSupportCases(signal: AbortSignal): Promise<SupportCasesResponse> {
  const url = new URL('/api/v1/acumatica/cases/', window.location.origin)
//   const params = new URLSearchParams(url.search)
 
  const response = await fetch(url, { signal })
  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    throw new ApiErrors(data.error ?? `Request failed: ${response.status}`, response.status, data.code)
  }
  return (await response.json()) as SupportCasesResponse
}

export async function getSupportCasesfromDB (signal: AbortSignal): Promise<SupportCasesResponse> {
  const url = new URL('/api/v1/acumatica/casesdb/', window.location.origin)
//   const params = new URLSearchParams(url.search)
 
  const response = await fetch(url, { signal })
  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    throw new ApiErrors(data.error ?? `Request failed: ${response.status}`, response.status, data.code)
  }
  return (await response.json()) as SupportCasesResponse
}

export type NewSupportCase = {
  subject: string
  contact_id: number
  description: string
  business_account: string
  case_class: string
}

export async function createSupportCase(data: NewSupportCase): Promise<SupportCases> {
  const response = await fetch('/api/v1/acumatica/cases/create/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrfToken() ?? '' },
    body: JSON.stringify(data),
  })
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new ApiErrors(body.error ?? `Request failed: ${response.status}`, response.status, body.code)
  }
  return response.json() as Promise<SupportCases>
}


