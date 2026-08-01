import { create } from 'zustand';

const useContractStore = create((set) => ({
  contracts: [],
  currentReport: null,
  taskId: null,
  taskStatus: 'idle', // idle | processing | completed | error

  setContracts: (contracts) => set({ contracts }),
  setCurrentReport: (report) => set({ currentReport: report }),
  setTaskId: (taskId) => set({ taskId, taskStatus: 'processing' }),
  setTaskStatus: (taskStatus) => set({ taskStatus }),
  resetTaskState: () => set({ taskId: null, taskStatus: 'idle' }),
}));

export default useContractStore;
