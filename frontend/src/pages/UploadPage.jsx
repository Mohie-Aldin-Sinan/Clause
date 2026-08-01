import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useDropzone } from 'react-dropzone';
import { HiOutlineCloudUpload } from 'react-icons/hi';
import { uploadContract } from '../api/contractsApi';
import useContractStore from '../store/contractStore';
import usePolling from '../hooks/usePolling';

export default function UploadPage() {
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const { taskId, taskStatus, setTaskId, resetTaskState } = useContractStore();
  const navigate = useNavigate();

  usePolling(taskId);

  useEffect(() => {
    if (taskStatus !== 'completed') {
      return undefined;
    }

    const timeoutId = window.setTimeout(() => {
      resetTaskState();
      navigate('/dashboard');
    }, 800);

    return () => window.clearTimeout(timeoutId);
  }, [navigate, resetTaskState, taskStatus]);

  const onDrop = useCallback((acceptedFiles) => {
    if (acceptedFiles.length > 0) {
      setFile(acceptedFiles[0]);
      setError('');
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'] },
    maxFiles: 1,
  });

  const handleUpload = async () => {
    if (!file) {
      return;
    }

    setUploading(true);
    setError('');

    try {
      const { data } = await uploadContract(file);
      setTaskId(data.task_id);
    } catch (err) {
      if (err.response?.data?.detail) {
        setError(err.response.data.detail);
      } else if (err.response?.data?.error) {
        setError(err.response.data.error);
      } else if (err.message === 'Network Error') {
        setError('The analysis service is temporarily unavailable. Please retry in a moment.');
      } else {
        setError('We could not process this upload. Please try again with a valid PDF.');
      }
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto px-6 py-16 animate-fade-up">
      <h1 className="mb-2 text-2xl font-bold">Upload Contract</h1>
      <p className="mb-8 text-sm text-gray-400">
        Drop a PDF and the analysis pipeline will classify, score, and explain each clause.
      </p>

      {error && (
        <div className="mb-4 rounded-lg border border-risk-high/30 bg-risk-high/10 px-4 py-2 text-sm text-risk-high">
          {error}
        </div>
      )}

      <div
        {...getRootProps()}
        className={`glass cursor-pointer rounded-2xl border-2 border-dashed p-12 text-center transition-all ${
          isDragActive
            ? 'border-brand-500 bg-brand-600/10'
            : 'border-white/10 hover:border-brand-500/40'
        }`}
      >
        <input {...getInputProps()} id="file-dropzone" />
        <HiOutlineCloudUpload className="mx-auto mb-4 text-5xl text-brand-400" />
        {file ? (
          <p className="font-medium text-brand-300">{file.name}</p>
        ) : (
          <>
            <p className="font-medium text-gray-300">Drag and drop your contract PDF here</p>
            <p className="mt-1 text-xs text-gray-500">or click to browse</p>
          </>
        )}
      </div>

      {taskId && (
        <div className="glass mt-6 flex items-center gap-3 rounded-xl p-5">
          {taskStatus === 'processing' && (
            <>
              <div className="h-5 w-5 rounded-full border-2 border-brand-500 border-t-transparent animate-spin" />
              <span className="text-sm text-gray-300">Analyzing contract and preparing your review workspace.</span>
            </>
          )}
          {taskStatus === 'completed' && (
            <span className="text-sm font-medium text-risk-low">Analysis complete. Opening your report…</span>
          )}
          {taskStatus === 'error' && (
            <span className="text-sm text-risk-high">Analysis could not be completed for this file. Please retry or upload a cleaner PDF.</span>
          )}
        </div>
      )}

      {!taskId && (
        <button
          id="upload-submit"
          onClick={handleUpload}
          disabled={!file || uploading}
          className="mt-6 w-full rounded-xl bg-gradient-to-r from-brand-600 to-brand-500 py-3 font-semibold text-white shadow-lg shadow-brand-600/25 transition-all hover:shadow-brand-500/40 disabled:cursor-not-allowed disabled:opacity-40"
        >
          {uploading ? 'Uploading...' : 'Analyze Contract'}
        </button>
      )}
    </div>
  );
}
