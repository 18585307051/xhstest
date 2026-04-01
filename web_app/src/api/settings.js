import client from './client'

export const settingsApi = {
  // 获取设置
  get() {
    return client.get('/settings')
  },

  // 创建设置
  create(data) {
    return client.post('/settings', data)
  },

  // 更新设置
  update(data) {
    return client.put('/settings', data)
  },

  // 测试LLM连接
  testLLM(data) {
    return client.post('/settings/test-llm', data)
  }
}
