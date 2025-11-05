import { useParams, useNavigate } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { schedulesApi } from '../services/api';
import { ArrowLeft, Trash2, Save } from 'lucide-react';
import { format } from 'date-fns';
import type { ScheduleUpdate, JobType } from '../types';
import { useState } from 'react';

export default function ScheduleDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [isEditing, setIsEditing] = useState(false);
  const [formData, setFormData] = useState<ScheduleUpdate>({});
  const [payloadJson, setPayloadJson] = useState('');

  const { data: schedule, isLoading, error } = useQuery({
    queryKey: ['schedule', id],
    queryFn: () => schedulesApi.get(id!),
    enabled: !!id,
  });

  const updateMutation = useMutation({
    mutationFn: (data: ScheduleUpdate) => schedulesApi.update(id!, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['schedule', id] });
      queryClient.invalidateQueries({ queryKey: ['schedules'] });
      setIsEditing(false);
    },
  });

  const deleteMutation = useMutation({
    mutationFn: () => schedulesApi.delete(id!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['schedules'] });
      navigate('/schedules');
    },
  });

  const handleEdit = () => {
    if (schedule) {
      setFormData({
        name: schedule.name,
        cron: schedule.cron,
        task_type: schedule.task_type,
        timezone: schedule.timezone,
        enabled: schedule.enabled,
      });
      setPayloadJson(JSON.stringify(schedule.payload, null, 2));
      setIsEditing(true);
    }
  };

  const handleSave = () => {
    try {
      const payload = JSON.parse(payloadJson);
      updateMutation.mutate({ ...formData, payload });
    } catch (error) {
      alert('Invalid JSON in payload');
    }
  };

  const handleDelete = () => {
    if (confirm('Are you sure you want to delete this schedule?')) {
      deleteMutation.mutate();
    }
  };

  if (isLoading) {
    return (
      <div className="text-center py-12">
        <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
        <p className="mt-4 text-sm text-gray-500">Loading schedule...</p>
      </div>
    );
  }

  if (error || !schedule) {
    return (
      <div className="text-center py-12">
        <p className="text-sm text-red-600">Error loading schedule. Please try again.</p>
        <button
          onClick={() => navigate('/schedules')}
          className="mt-4 text-primary-600 hover:text-primary-900"
        >
          Back to Schedules
        </button>
      </div>
    );
  }

  return (
    <div className="px-4 sm:px-6 lg:px-8">
      <div className="mb-6">
        <button
          onClick={() => navigate('/schedules')}
          className="inline-flex items-center text-sm text-gray-500 hover:text-gray-700 mb-4"
        >
          <ArrowLeft className="h-4 w-4 mr-2" />
          Back to Schedules
        </button>
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Schedule Details</h1>
            <p className="mt-2 text-sm text-gray-600 font-mono">{schedule.id}</p>
          </div>
          <div className="flex space-x-3">
            {!isEditing ? (
              <>
                <button
                  onClick={handleEdit}
                  className="inline-flex items-center px-4 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50"
                >
                  Edit
                </button>
                <button
                  onClick={handleDelete}
                  disabled={deleteMutation.isPending}
                  className="inline-flex items-center px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-red-600 hover:bg-red-700 disabled:opacity-50"
                >
                  <Trash2 className="h-4 w-4 mr-2" />
                  Delete
                </button>
              </>
            ) : (
              <>
                <button
                  onClick={() => setIsEditing(false)}
                  className="inline-flex items-center px-4 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  onClick={handleSave}
                  disabled={updateMutation.isPending}
                  className="inline-flex items-center px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-primary-600 hover:bg-primary-700 disabled:opacity-50"
                >
                  <Save className="h-4 w-4 mr-2" />
                  {updateMutation.isPending ? 'Saving...' : 'Save'}
                </button>
              </>
            )}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Basic Information */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-lg font-medium text-gray-900 mb-4">Basic Information</h2>
          {isEditing ? (
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Name</label>
                <input
                  type="text"
                  value={formData.name || ''}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  className="block w-full rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Cron Expression</label>
                <input
                  type="text"
                  value={formData.cron || ''}
                  onChange={(e) => setFormData({ ...formData, cron: e.target.value })}
                  className="block w-full rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm font-mono"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Task Type</label>
                <select
                  value={formData.task_type || ''}
                  onChange={(e) => setFormData({ ...formData, task_type: e.target.value as JobType })}
                  className="block w-full rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
                >
                  <option value="data_fetch">Data Fetch</option>
                  <option value="report_gen">Report Generation</option>
                  <option value="custom">Custom</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Timezone</label>
                <input
                  type="text"
                  value={formData.timezone || ''}
                  onChange={(e) => setFormData({ ...formData, timezone: e.target.value })}
                  className="block w-full rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
                />
              </div>
              <div>
                <label className="flex items-center">
                  <input
                    type="checkbox"
                    checked={formData.enabled ?? true}
                    onChange={(e) => setFormData({ ...formData, enabled: e.target.checked })}
                    className="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                  />
                  <span className="ml-2 text-sm text-gray-700">Enabled</span>
                </label>
              </div>
            </div>
          ) : (
            <dl className="space-y-4">
              <div>
                <dt className="text-sm font-medium text-gray-500">Name</dt>
                <dd className="mt-1 text-sm text-gray-900">{schedule.name}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Cron Expression</dt>
                <dd className="mt-1 text-sm text-gray-900 font-mono">{schedule.cron}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Task Type</dt>
                <dd className="mt-1 text-sm text-gray-900">{schedule.task_type}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Timezone</dt>
                <dd className="mt-1 text-sm text-gray-900">{schedule.timezone}</dd>
              </div>
              <div>
                <dt className="text-sm font-medium text-gray-500">Status</dt>
                <dd className="mt-1">
                  <span
                    className={`inline-flex px-2 py-1 text-xs font-semibold rounded-full ${
                      schedule.enabled
                        ? 'bg-green-100 text-green-800'
                        : 'bg-gray-100 text-gray-800'
                    }`}
                  >
                    {schedule.enabled ? 'Enabled' : 'Disabled'}
                  </span>
                </dd>
              </div>
            </dl>
          )}
        </div>

        {/* Timestamps */}
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-lg font-medium text-gray-900 mb-4">Timestamps</h2>
          <dl className="space-y-4">
            <div>
              <dt className="text-sm font-medium text-gray-500">Created At</dt>
              <dd className="mt-1 text-sm text-gray-900">
                {format(new Date(schedule.created_at), 'PPpp')}
              </dd>
            </div>
            <div>
              <dt className="text-sm font-medium text-gray-500">Updated At</dt>
              <dd className="mt-1 text-sm text-gray-900">
                {format(new Date(schedule.updated_at), 'PPpp')}
              </dd>
            </div>
            {schedule.last_enqueued_at && (
              <div>
                <dt className="text-sm font-medium text-gray-500">Last Enqueued At</dt>
                <dd className="mt-1 text-sm text-gray-900">
                  {format(new Date(schedule.last_enqueued_at), 'PPpp')}
                </dd>
              </div>
            )}
          </dl>
        </div>

        {/* Payload */}
        <div className="bg-white shadow rounded-lg p-6 lg:col-span-2">
          <h2 className="text-lg font-medium text-gray-900 mb-4">Payload</h2>
          {isEditing ? (
            <textarea
              value={payloadJson}
              onChange={(e) => setPayloadJson(e.target.value)}
              rows={10}
              className="block w-full rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm font-mono"
            />
          ) : (
            <pre className="bg-gray-50 rounded-lg p-4 overflow-x-auto text-sm">
              {JSON.stringify(schedule.payload, null, 2)}
            </pre>
          )}
        </div>
      </div>
    </div>
  );
}

