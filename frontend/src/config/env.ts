// 环境配置：按运行模式切换 API 基地址
// 开发（npm run dev）使用本地后端，生产（npm run build）使用线上地址

export const API_BASE_URL = import.meta.env.PROD
  ? 'http://note.37wuxian.com/api/v1'
  : 'http://localhost:8000/api/v1'