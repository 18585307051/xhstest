import client from './client'

export const tasksApi = {
  // 获取任务列表
  getList() {
    return client.get('/tasks')
  },

  // 创建任务
  create(data) {
    return client.post('/tasks', data)
  },

  // 获取任务详情
  getDetail(id) {
    return client.get(`/tasks/${id}`)
  },

  // 获取任务统计
  getStats(id) {
    return client.get(`/tasks/${id}/stats`)
  },

  // 获取关键词
  getKeywords(id, sentiment = null) {
    const params = sentiment ? { sentiment } : {}
    return client.get(`/tasks/${id}/keywords`, { params })
  },

  // 获取评论列表
  getComments(id, page = 1, pageSize = 20, sentiment = null) {
    const params = { page, page_size: pageSize }
    if (sentiment) params.sentiment = sentiment
    return client.get(`/tasks/${id}/comments`, { params })
  },

  // 删除任务
  delete(id) {
    return client.delete(`/tasks/${id}`)
  },

  // 重新分析
  reanalyze(id) {
    return client.post(`/tasks/${id}/analyze`)
  }
}
