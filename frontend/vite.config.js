// =====================================================================
// vite.config.js —— Vite 的配置文件
// Vite 是前端的开发服务器和打包工具：
//   npm run dev    启动开发服务器（http://localhost:5173），改了代码浏览器会自动更新
//   npm run demo   和 dev 一样，但不加载 Vue 开发者工具：页面底部不会出现那个黑色的 V 浮标，答辩演示时用
//   npm run build  把代码打包成 dist/ 目录里的静态文件
// =====================================================================

// Node 自带的工具，用来把下面的 './src' 转成电脑上的绝对路径
import { fileURLToPath, URL } from 'node:url'

import { defineConfig } from 'vite'
// 让 Vite 能处理 .vue 单文件组件（一个文件里同时写模板、脚本、样式）
import vue from '@vitejs/plugin-vue'
// Vue 开发者工具：开发时页面底部会出现一个悬浮按钮，可以查看组件结构、Pinia 里的数据、当前路由
import vueDevTools from 'vite-plugin-vue-devtools'

// https://vite.dev/config/
// defineConfig 可以接收一个函数：Vite 启动时把 { mode } 传进来。
// npm run demo 的命令是 vite --mode demo，所以 mode 是 'demo'；npm run dev 时 mode 是 'development'
export default defineConfig(({ mode }) => ({
  // 插件列表。demo 模式不装开发者工具：mode === 'demo' 时这一项是 false，filter(Boolean) 把它去掉
  plugins: [vue(), mode !== 'demo' && vueDevTools()].filter(Boolean),
  resolve: {
    alias: {
      // 路径别名：import 时 @ 代表 src 目录。例如 '@/stores/auth' 就是 src/stores/auth.js，
      // 不管当前文件在哪一层，都不用写 '../../stores/auth' 这种相对路径
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    // 代理：开发时浏览器只访问 5173 端口，地址以 /api 或 /static 开头的请求，由 Vite 转发给 8000 端口的 FastAPI 后端。
    // 在浏览器看来，页面和接口来自同一个地址，所以不会遇到跨域问题，后端也不用配置 CORS。
    proxy: {
      '/api': 'http://localhost:8000',     // 所有后端接口，例如 /api/flights/search
      '/static': 'http://localhost:8000',  // 后台上传的图片，例如 /static/uploads/xxx.jpg
    },
  },
}))
