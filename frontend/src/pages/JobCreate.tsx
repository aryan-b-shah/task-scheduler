import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { jobsApi } from '../services/api';
import { ArrowLeft } from 'lucide-react';
import type { JobCreate as JobCreateType, JobType } from '../types';

export default function JobCreate() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [formData, setFormData] = useState<JobCreateType>({
    type: 'custom',
    payload: {},
    priority: 5,
    max_retries: 3,
    backoff: 'exponential',
    tags: [],
  });
  const [payloadJson, setPayloadJson] = useState('{}');
  const [tagsInput, setTagsInput] = useState('');
  const [errors, setErrors] = useState<Record<string, string>>({});

  const createMutation = useMutation({
    mutationFn: (data: JobCreateType) => jobsApi.create(data),
    onSuccess: (job) => {
      queryClient.invalidateQueries({ queryKey: ['jobs'] });
      navigate(`/jobs/${job.id}`);
    },
    onError: (error: any) => {
      setErrors({ submit: error.response?.data?.detail || 'Failed to create job' });
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setErrors({});

    try {
      const payload = JSON.parse(payloadJson);
      const tags = tagsInput
        .split(',')
        .map((t) => t.trim())
        .filter((t) => t.length > 0);

      const jobData: JobCreateType = {
        ...formData,
        payload,
        tags: tags.length > 0 ? tags : undefined,
      };

      createMutation.mutate(jobData);
    } catch (error) {
      setErrors({ payload: 'Invalid JSON in payload' });
    }
  };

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
        <h1 className="text-3xl font-bold text-gray-900">Create New Job</h1>
      </div>

      <form onSubmit={handleSubmit} className="bg-white shadow rounded-lg p-6">
        <div className="space-y-6">
          {/* Job Type */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Job Type <span className="text-red-500">*</span>
            </label>
            <select
              value={formData.type}
              onChange={(e) => setFormData({ ...formData, type: e.target.value as JobType })}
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

          {/* Priority */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Priority (0-10, lower is higher)
            </label>
            <input
              type="number"
              min="0"
              max="10"
              value={formData.priority}
              onChange={(e) => setFormData({ ...formData, priority: parseInt(e.target.value) || 5 })}
              className="block w-full rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
            />
          </div>

          {/* Max Retries */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Max Retries
            </label>
            <input
              type="number"
              min="0"
              max="10"
              value={formData.max_retries}
              onChange={(e) => setFormData({ ...formData, max_retries: parseInt(e.target.value) || 3 })}
              className="block w-full rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
            />
          </div>

          {/* Backoff */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Backoff Strategy
            </label>
            <select
              value={formData.backoff}
              onChange={(e) => setFormData({ ...formData, backoff: e.target.value })}
              className="block w-full rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
            >
              <option value="exponential">Exponential</option>
              <option value="linear">Linear</option>
              <option value="fixed">Fixed</option>
            </select>
          </div>

          {/* Tags */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Tags (comma-separated)
            </label>
            <input
              type="text"
              value={tagsInput}
              onChange={(e) => setTagsInput(e.target.value)}
              placeholder="tag1, tag2, tag3"
              className="block w-full rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
            />
          </div>

          {/* Idempotency Key */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Idempotency Key (optional)
            </label>
            <input
              type="text"
              value={formData.idempotency_key || ''}
              onChange={(e) => setFormData({ ...formData, idempotency_key: e.target.value || undefined })}
              className="block w-full rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
            />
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
              onClick={() => navigate('/jobs')}
              className="px-4 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="px-4 py-2 border border-transparent shadow-sm text-sm font-medium rounded-md text-white bg-primary-600 hover:bg-primary-700 disabled:opacity-50"
            >
              {createMutation.isPending ? 'Creating...' : 'Create Job'}
            </button>
          </div>
        </div>
      </form>
    </div>
  );
}

