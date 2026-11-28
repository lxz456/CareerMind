import request from './index'

export const searchKnowledge = (data) => request.post('/knowledge/search', data)
export const listFavoriteQuestions = (params) => request.get('/knowledge/favorites', { params })
export const removeFavoriteQuestion = (id) => request.delete(`/knowledge/favorites/${id}`)
export const getFavoriteQuestion = (id) => request.get(`/knowledge/favorites/${encodeURIComponent(id)}`)
export const ensureFavoriteAnswer = (id) => request.post(`/knowledge/favorites/${encodeURIComponent(id)}/answer`)
