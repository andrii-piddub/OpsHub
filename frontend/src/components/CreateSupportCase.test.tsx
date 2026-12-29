// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, expect, test, vi } from 'vitest'
import CreateSupportCase from './CreateSupportCase'

const create = vi.hoisted(() => vi.fn())
vi.mock('../api/supportcases', () => ({ createSupportCase: create }))
afterEach(() => { cleanup(); vi.clearAllMocks() })

test('creates a case and shows the returned case number', async () => {
  create.mockResolvedValue({ case_id: 'C123' })
  render(<MemoryRouter><CreateSupportCase handleErrors={vi.fn()} /></MemoryRouter>)
  fireEvent.change(screen.getByLabelText('Subject'), { target: { value: 'Printer issue' } })
  fireEvent.change(screen.getByLabelText('Contact ID'), { target: { value: '100211' } })
  fireEvent.change(screen.getByLabelText('Business account ID (optional)'), { target: { value: 'ABC' } })
  fireEvent.click(screen.getByRole('button', { name: 'Create case' }))
  expect((await screen.findByRole('status')).textContent).toContain('Case C123 created')
  expect(create).toHaveBeenCalledWith({ subject: 'Printer issue', contact_id: 100211, description: '', business_account: 'ABC', case_class: '' })
})

test('does not submit without a contact', () => {
  render(<MemoryRouter><CreateSupportCase handleErrors={vi.fn()} /></MemoryRouter>)
  fireEvent.change(screen.getByLabelText('Subject'), { target: { value: 'Printer issue' } })
  fireEvent.click(screen.getByRole('button', { name: 'Create case' }))
  expect(create).not.toHaveBeenCalled()
  expect((screen.getByLabelText('Contact ID') as HTMLInputElement).validity.valueMissing).toBe(true)
})

