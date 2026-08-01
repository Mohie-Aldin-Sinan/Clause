import { useEffect, useRef } from 'react';
import { getTaskStatus } from '../api/contractsApi';
import useContractStore from '../store/contractStore';

export default function usePolling(taskId) {
  const intervalRef = useRef(null);
  const setTaskStatus = useContractStore((s) => s.setTaskStatus);

  useEffect(() => {
    if (!taskId) return;

    intervalRef.current = setInterval(async () => {
      try {
        const { data } = await getTaskStatus(taskId);
        if (data.status === 'completed' || data.status === 'error') {
          setTaskStatus(data.status);
          clearInterval(intervalRef.current);
        }
      } catch {
        setTaskStatus('error');
        clearInterval(intervalRef.current);
      }
    }, 3000);

    return () => clearInterval(intervalRef.current);
  }, [taskId, setTaskStatus]);
}
