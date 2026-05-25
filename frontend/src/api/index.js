import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
})

export const videoApi = {
  parse: (url) => api.post('/video/parse', { url }),
  download: (data) => api.post('/video/download', data),
  batchDownload: (items) => api.post('/video/batch-download', { items }),
  getTask: (taskId) => api.get(`/video/task/${taskId}`),
  getPlatforms: () => api.get('/video/platforms'),
}

export default api
