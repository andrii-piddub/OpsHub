import type { WorkItemStatsParams } from '../hooks/useWorkItemStats'
import {useWorkItemStats} from '../hooks/useWorkItemStats'

function WorkItemDashboard(props:WorkItemStatsParams) {
    const dashboardManager = useWorkItemStats(props)
    return (<section className="page-section">
        <header className="page-heading"><p className="page-eyebrow">Workspace</p><h1>Dashboard</h1><p>An overview of your work items.</p></header>
        <div className="wrapper">
            <div className="rectangle1">
                <label className="label">Total</label>
                <span className="value">{dashboardManager.dashboardStats?.dashboard_total ?? ''}</span>
            </div>
            <div className="rectangle2">
                <label className="label">Open</label>
                <span className="value">{dashboardManager.dashboardStats?.dashboard_open ?? ''}</span>

            </div>
            <div className="rectangle3">
                <label className="label">In Progress</label>
                <span className="value">{dashboardManager.dashboardStats?.dashboard_in_progress ?? ''}</span>
            </div>
            <div className="rectangle4">
                <label className="label">Done</label>
                <span className="value">{dashboardManager.dashboardStats?.dashboard_done ?? ''}</span>
            </div>
            <div className="rectangle5">
                <label className="label">High Priority</label>
                <span className="value">{dashboardManager.dashboardStats?.dashboard_high_priority ?? ''}</span>
            </div>
            <div className="rectangle6">
                <label className="label">Overdue</label>
                <span className='value'>{dashboardManager.dashboardStats?.dashboard_overdue ?? ''}</span>
            </div>
        </div>
        {dashboardManager.dashboardErrors && <p role="alert">Error: {dashboardManager.dashboardErrors}</p>}
              {dashboardManager.dashboardLoading && <p>Loading dashboard stats</p>}
    </section>)
}

export default WorkItemDashboard
