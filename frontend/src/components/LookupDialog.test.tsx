// @vitest-environment jsdom
import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import LookupDialog from './LookupDialog'

vi.mock('../hooks/useSupportCasesListFromDB', () => ({
  useSupportCasesList: () => ({
    casses: [{ id: 42, case_id: 'C001', subject: 'Login problem' }, { id: 43, case_id: 'C002', subject: 'Billing' }],
    casesLoading: false,
    casesErrors: '',
  }),
}))

test('searches, selects and clears a case using its database id', () => {
  HTMLDialogElement.prototype.showModal = function () { this.setAttribute('open', '') }
  HTMLDialogElement.prototype.close = function () { this.removeAttribute('open') }
  const onChange = vi.fn()
  render(<LookupDialog value={null} fallbackLabel={null} disabled={false} onChange={onChange} handleErrors={vi.fn()} />)
  fireEvent.click(screen.getByRole('button', { name: 'Choose support case' }))
  fireEvent.change(screen.getByLabelText('Search by case number or subject'), { target: { value: 'login' } })
  expect(screen.queryByText('Billing')).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'C001' }))
  expect(onChange).toHaveBeenCalledWith(42)
  fireEvent.click(screen.getByRole('button', { name: 'Choose support case' }))
  fireEvent.click(screen.getByRole('button', { name: 'Clear selection' }))
  expect(onChange).toHaveBeenCalledWith(null)
})
