import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { jobsApi } from '../services/api';
import { ArrowLeft, X, RefreshCw } from 'lucide-react';
import StatusBadge from '../components/StatusBadge';
import { format } from 'date-fns';

export default function JobDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { data: job, isLoading, error } = useQuery({
    queryKey: ['job', id],
    queryFn: () => jobsApi.get(id!),
    enabled: !!id,
    refetchInterval: (data) => {
      // Only poll if job is not in terminal state
      if (data?.status && ['SUCCEEDED', 'FAILED', 'CANCELED'].includes(data.status)) {
        return false;
      }
      return 3000; // Poll every 3 seconds
    },
  });

  const cancelMutation = useMutation({
    mutationFn: () => jobsApi.cancel(id!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['job', id] });
      queryClient.invalidateQueries({ queryKey: ['jobs'] });
    },
  });

  if (isLoading) {
    return (
      <div className="text-center py-12">
        <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
        <p className="mt-4 text-sm text-gray-500">Loading job...</p>
      </div>
    );
  }

  if (error || !job) {
    return (
      <div className="text-center py-12">
        <p className="text-sm text-red-600">Error loading job. Please try again.</p>
        <button
          onClick={() => navigate('/jobs')}
          className="mt-4 text-primary-600 hover:text-primary-900"
        >
          Back to Jobs
        </button>
      </div>
    );
  }

  const canCancel = !['SUCCEEDED', 'FAILED', 'CANCELED'].includes(job.status);

  return (
    <div className="px-4 sm:px-6 lg:px-8">
      <div className="mb-6">
        <button
          onClick={() => navigate('/jobs')}
          className="inline-flex items-center text-sm text-gray-500 hover:text-gray-700 mb-4"
        >
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back to Jobs
        </button>
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Job Details</h1>
            <p className="mt-2 text-sm text-gray-600 font-mono">{job.id}</p>
          </div>
          {canCancel && (
            <button
              onClick={() => cancelMutation.mutate()}
              disabled={cancelMutation.isPending}
              className="inline-flex items-center px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-red-600 hover:bg-red-700 disabled:opacity-50"
            >
              {cancelMutation.isPending ? (
                <>
                  <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                  Canceling...
                </>
              ) : (
                <>
                  <X className="h-4 w-4 mr-2" />
                  Cancel Job
                </>
              )}
            </button>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Basic Information */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-lg font-medium text-gray-900 mb-4">Basic Information</h2>
          <dl className="space-y-4">
            <div>
              <dt className="text-sm font-medium text-gray-500">Status</dt>
              <dd className="mt-1">
                <StatusBadge status={job.status} />
              </dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-500">Type</dt>
              <dd className="mt-1 text-sm text-gray-900">{job.type}</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-500">Priority</dt>
              <dd className="mt-1 text-sm text-gray-900">{job.priority}</dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-500">Attempts</dt>
              <dd className="mt-1 text-sm text-gray-900">
                {job.attempts} / {job.max_retries}
              </dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-500">Backoff Strategy</dt>
              <dd className="mt-1 text-sm text-gray-900">{job.backoff}</dd>
            </div>
            {job.idempotency_key && (
              <div>
                <dt className="text-sm font-medium text-gray-500">Idempotency Key</dt>
                <dd className="mt-1 text-sm text-gray-900 font-mono">{job.idempotency_key}</dd>
              </div>
            )}
            {job.tags && job.tags.length > 0 && (
              <div>
                <dt className="text-sm font-medium text-gray-500">Tags</dt>
                <dd className="mt-1">
                  <div className="flex flex-wrap gap-2">
                    {job.tags.map((tag, idx) => (
                      <span
                        key={idx}
                        className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-primary-100 text-primary-800"
                      >
                        {tag}
                      </span>
                    ))}
                  </div>
                </dd>
              </div>
            )}
          </dl>
        </div>

        {/* Timestamps */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-lg font-medium text-gray-900 mb-4">Timestamps</h2>
          <dl className="space-y-4">
            <div>
              <dt className="text-sm font-medium text-gray-500">Created At</dt>
              <dd className="mt-1 text-sm text-gray-900">
                {format(new Date(job.created_at), 'PPpp')}
              </dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-500">Updated At</dt>
              <dd className="mt-1 text-sm text-gray-900">
                {format(new Date(job.updated_at), 'PPpp')}
              </dd>
            </div>
            {job.next_run_at && (
              <div>
                <dt className="text-sm font-medium text-gray-500">Next Run At</dt>
                <dd className="mt-1 text-sm text-gray-900">
                  {format(new Date(job.next_run_at), 'PPpp')}
                </dd>
              </div>
            )}
          </dl>
        </div>

        {/* Payload */}
        <div className="bg-white shadow rounded-lg p-6 lg:col-span-2">
          <h2 className="text-lg font-medium text-gray-900 mb-4">Payload</h2>
          <pre className="bg-gray-50 rounded-lg p-4 overflow-x-auto text-sm">
            {JSON.stringify(job.payload, null, 2)}
          </pre>
        </div>

        {/* Result */}
        {job.result && (
          <div className="bg-white shadow rounded-lg p-6 lg:col-span-2">
            <h2 className="text-lg font-medium text-gray-900 mb-4">Result</h2>
            <pre className="bg-green-50 rounded-lg p-4 overflow-x-auto text-sm">
              {JSON.stringify(job.result, null, 2)}
            </pre>
          </div>
        )}

        {/* Error */}
        {job.error && (
          <div className="bg-white shadow rounded-lg p-6 lg:col-span-2">
            <h2 className="text-lg font-medium text-red-900 mb-4">Error</h2>
            <pre className="bg-red-50 rounded-lg p-4 overflow-x-auto text-sm text-red-800">
              {JSON.stringify(job.error, null, 2)}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}

