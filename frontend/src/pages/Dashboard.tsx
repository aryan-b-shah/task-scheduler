import { useQuery } from '@tanstack/react-query';
import { jobsApi, schedulesApi } from '../services/api';
import { Activity, CheckCircle, XCircle, Clock, Calendar } from 'lucide-react';
import StatusBadge from '../components/StatusBadge';

export default function Dashboard() {
  const { data: jobsData } = useQuery({
    queryKey: ['jobs', { status: undefined, limit: 100 }],
    queryFn: () => jobsApi.list({ limit: 100 }),
    refetchInterval: 5000, // Refetch every 5 seconds
  });

  const { data: schedulesData } = useQuery({
    queryKey: ['schedules'],
    queryFn: () => schedulesApi.list({ limit: 100 }),
  });

  const stats = {
    total: jobsData?.total || 0,
    pending: jobsData?.items.filter((j) => j.status === 'PENDING').length || 0,
    running: jobsData?.items.filter((j) => j.status === 'RUNNING').length || 0,
    succeeded: jobsData?.items.filter((j) => j.status === 'SUCCEEDED').length || 0,
    failed: jobsData?.items.filter((j) => j.status === 'FAILED').length || 0,
    canceled: jobsData?.items.filter((j) => j.status === 'CANCELED').length || 0,
    schedules: schedulesData?.total || 0,
    enabledSchedules: schedulesData?.items.filter((s) => s.enabled).length || 0,
  };

  const recentJobs = jobsData?.items.slice(0, 10) || [];

  return (
    <div className="px-4 sm:px-6 lg:px-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
        <p className="mt-2 text-sm text-gray-600">Overview of jobs and schedules</p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4 mb-8">
        <StatCard
          title="Total Jobs"
          value={stats.total}
          icon={Activity}
          color="blue"
        />
        <StatCard
          title="Pending"
          value={stats.pending}
          icon={Clock}
          color="yellow"
        />
        <StatCard
          title="Succeeded"
          value={stats.succeeded}
          icon={CheckCircle}
          color="green"
        />
        <StatCard
          title="Failed"
          value={stats.failed}
          icon={XCircle}
          color="red"
        />
      </div>

      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 mb-8">
        <StatCard
          title="Total Schedules"
          value={stats.schedules}
          icon={Calendar}
          color="purple"
        />
        <StatCard
          title="Enabled Schedules"
          value={stats.enabledSchedules}
          icon={Calendar}
          color="green"
        />
      </div>

      {/* Recent Jobs */}
      <div className="bg-white shadow rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <h2 className="text-lg font-medium text-gray-900 mb-4">Recent Jobs</h2>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    ID
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Type
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Status
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Priority
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Created
                  </th>
                </tr>
              </thead>
              <tbody className="bg-white divide-y divide-gray-200">
                {recentJobs.map((job) => (
                  <tr key={job.id}>
                    <td className="px-6 py-4 whitespace-nowrap text-sm font-mono text-gray-900">
                      {job.id.slice(0, 8)}...
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {job.type}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <StatusBadge status={job.status} />
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {job.priority}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {new Date(job.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}

function StatCard({
  title,
  value,
  icon: Icon,
  color,
}: {
  title: string;
  value: number;
  icon: any;
  color: string;
}) {
  const colorClasses = {
    blue: 'bg-blue-500',
    yellow: 'bg-yellow-500',
    green: 'bg-green-500',
    red: 'bg-red-500',
    purple: 'bg-purple-500',
  };

  return (
    <div className="bg-white overflow-hidden shadow rounded-lg">
      <div className="p-5">
        <div className="flex items-center">
          <div className={`flex-shrink-0 ${colorClasses[color as keyof typeof colorClasses]} rounded-md p-3`}>
            <Icon className="h-6 w-6 text-white" />
          </div>
          <div className="ml-5 w-0 flex-1">
            <dl>
              <dt className="text-sm font-medium text-gray-500 truncate">{title}</dt>
              <dd className="text-lg font-medium text-gray-900">{value}</dd>
            </dl>
          </div>
        </div>
      </div>
    </div>
  );
}


