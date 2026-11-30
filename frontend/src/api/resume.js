import request from './index'

export const listResumes = (params) => request.get('/resume', { params })
export const getResume = (id) => request.get(`/resume/${encodeURIComponent(id)}`)
export const downloadResume = (id) => request.get(`/resume/${encodeURIComponent(id)}/download`, { responseType: 'blob' })

// 上传简历（FormData）
export const uploadResume = (file) => {
  const formData = new FormData()
  formData.append('file', file)
  return request.post('/resume/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}
