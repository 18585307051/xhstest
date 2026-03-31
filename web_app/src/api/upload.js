import client from './client'

export const uploadApi = {
  // 上传文件创建任务
  uploadFile(file, taskName, searchSessionId) {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('task_name', taskName)
    formData.append('search_session_id', searchSessionId)

    return client.post('/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
  }
}
