import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5175,  // 使用不同端口，避免和 web-merchant 冲突
    proxy: {
      // 开发环境代理到本地 FastAPI，规避跨域
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        ws: true,
      },
    },
  },
})
