import { getSupportCasesfromDB } from '../api/supportcases'
import { getSupportCases } from '../api/supportcases'
import { useEffect, useState } from 'react';
import type { SupportCases } from '../api/supportcases'
import type { SupportCasesPar } from '../pages/SupportCasesPage'
import { acumaticaConnect } from '../api/acumaticaEmployee'

export function useSupportCasesList(props: SupportCasesPar) {
    const { handleErrors } = props
    const [casses, setCasses] = useState<SupportCases[]>([])
    const [casesLoading, setCasesLoading] = useState(false)
    const [casesErrors, setCasesErrors] = useState('')
    const [refresh, setRefresh] = useState(0)

    async function checkSupportCasses() {
        const controller = new AbortController()
        setCasesLoading(true);
        setCasesErrors('');

        try {
            const data = await getSupportCases(controller.signal)
            setCasses(data.cases)
            setRefresh(previous => previous + 1)

        } catch (error) {
            if (controller.signal.aborted) return
            await handleErrors(error, controller.signal)
            if (controller.signal.aborted) return
            setCasesErrors(
                error instanceof Error ? error.message : 'Failed to load message',
            )
        } finally {
            if (!controller.signal.aborted) {
                setCasesLoading(false)
            }
        }
    }
    useEffect(() => {
        const controller = new AbortController()
        async function checkSupportCasesfromDB() {
            setCasesLoading(true);
            setCasesErrors('');
            setCasses([]);
            try {
                const data = await getSupportCasesfromDB(controller.signal)
                setCasses(data.cases)

            } catch (error) {
                if (controller.signal.aborted) return
                await handleErrors(error, controller.signal)
                if (controller.signal.aborted) return
                setCasesErrors(
                    error instanceof Error ? error.message : 'Failed to load message',
                )
            } finally {
                if (!controller.signal.aborted) {
                    setCasesLoading(false)
                }
            }
        }
        checkSupportCasesfromDB()
        return (() => {
            controller.abort()
        })
    }, [refresh, handleErrors])

    return { setRefresh, casses, casesLoading, casesErrors, acumaticaConnect, checkSupportCasses }
}

