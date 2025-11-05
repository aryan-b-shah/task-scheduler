import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { schedulesApi } from '../services/api';
import { ArrowLeft } from 'lucide-react';
import type { ScheduleCreate, JobType } from '../types';

export default function ScheduleCreate() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [formData, setFormData] = useState<ScheduleCreate>({
    name: '',
    cron: '',
    task_type: 'custom',
    payload: {},
    timezone: 'UTC',
    enabled: true,
  });
  const [payloadJson, setPayloadJson] = useState('{}');
  const [errors, setErrors] = useState<Record<string, string>>({});

  const createMutation = useMutation({
    mutationFn: (data: ScheduleCreate) => schedulesApi.create(data),
    onSuccess: (schedule) => {
      queryClient.invalidateQueries({ queryKey: ['schedules'] });
      navigate(`/schedules/${schedule.id}`);
    },
    onError: (error: any) => {
      setErrors({ submit: error.response?.data?.detail || 'Failed to create schedule' });
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setErrors({});

    try {
      const payload = JSON.parse(payloadJson);

      const scheduleData: ScheduleCreate = {
        ...formData,
        payload,
      };

      createMutation.mutate(scheduleData);
    } catch (error) {
      setErrors({ payload: 'Invalid JSON in payload' });
    }
  };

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
        <h1 className="text-3xl font-bold text-gray-900">Create New Schedule</h1>
      </div>

      <form onSubmit={handleSubmit} className="bg-white shadow rounded-lg p-6">
        <div className="space-y-6">
          {/* Name */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Name <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              className="block w-full rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
              required
            />
          </div>

          {/* Cron Expression */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Cron Expression <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              value={formData.cron}
              onChange={(e) => setFormData({ ...formData, cron: e.target.value })}
              placeholder="0 0 * * *"
              className="block w-full rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm font-mono"
              required
            />
            <p className="mt-1 text-xs text-gray-500">
              Format: minute hour day month day-of-week (e.g., "0 0 * * *" for daily at midnight)
            </p>
          </div>

          {/* Task Type */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Task Type <span className="text-red-500">*</span>
            </label>
            <select
              value={formData.task_type}
              onChange={(e) => setFormData({ ...formData, task_type: e.target.value as JobType })}
              className="block w-full rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
              required
            >
              <option value="data_fetch">Data Fetch</option>
              <option value="report_gen">Report Generation</option>
              <option value="custom">Custom</option>
            </select>
          </div>

          {/* Payload */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Payload (JSON) <span className="text-red-500">*</span>
            </label>
            <textarea
              value={payloadJson}
              onChange={(e) => setPayloadJson(e.target.value)}
              rows={8}
              className={`block w-full rounded-md shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm font-mono ${
                errors.payload ? 'border-red-300' : 'border-gray-300'
              }`}
              required
            />
            {errors.payload && (
              <p className="mt-1 text-sm text-red-600">{errors.payload}</p>
            )}
          </div>

          {/* Timezone */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Timezone</label>
            <input
              type="text"
              value={formData.timezone}
              onChange={(e) => setFormData({ ...formData, timezone: e.target.value })}
              className="block w-full rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
            />
            <p className="mt-1 text-xs text-gray-500">e.g., UTC, America/New_York, Europe/London</p>
          </div>

          {/* Enabled */}
          <div>
            <label className="flex items-center">
              <input
                type="checkbox"
                checked={formData.enabled}
                onChange={(e) => setFormData({ ...formData, enabled: e.target.checked })}
                className="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
              />
              <span className="ml-2 text-sm text-gray-700">Enabled</span>
            </label>
          </div>

          {/* Error Message */}
          {errors.submit && (
            <div className="bg-red-50 border border-red-200 rounded-md p-4">
              <p className="text-sm text-red-800">{errors.submit}</p>
            </div>
          )}

          {/* Submit Button */}
          <div className="flex justify-end space-x-3">
            <button
              type="button"
              onClick={() => navigate('/schedules')}
              className="px-4 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-primary-600 hover:bg-primary-700 disabled:opacity-50"
            >
              {createMutation.isPending ? 'Creating...' : 'Create Schedule'}
            </button>
          </div>
        </div>
      </form>
    </div>
  );
}

