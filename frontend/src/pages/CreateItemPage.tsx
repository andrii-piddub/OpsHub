import WorkItemForm from "../components/WorkItemForm";
import { useWorkItem } from "../hooks/useWorkItem";
export type CreationWorkItemPar={
   handleErrors:(error: unknown,
    signal?: AbortSignal) => Promise<void>
}
export function CreateWorkitem({handleErrors}:CreationWorkItemPar){
    const creationManager = useWorkItem(handleErrors)
    return(<section className="page-section">
    <header className="page-heading"><p className="page-eyebrow">Workspace</p><h1>Create work item</h1><p>Add a task to your workspace.</p></header>
    <WorkItemForm creationManager={creationManager}/>
    </section>)
}
