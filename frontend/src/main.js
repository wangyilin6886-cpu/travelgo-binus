// =====================================================================
// main.js —— 前端程序的入口
// 浏览器打开页面时，index.html 会加载这个文件。它做三件事：
//   1. 创建 Vue 应用；2. 给应用装上插件（状态管理、路由、组件库）；3. 把应用挂到页面上显示出来。
// =====================================================================

// createApp：创建一个 Vue 应用实例
import { createApp } from 'vue'
// createPinia：创建 Pinia（全局状态管理）。登录状态、购物车放在 Pinia 里，所有页面都能读写同一份数据
import { createPinia } from 'pinia'
// Element Plus：UI 组件库，提供按钮、表格、表单、日期选择、弹窗等现成组件
import ElementPlus from 'element-plus'
// Element Plus 的样式表；不引入的话组件也能用，但没有样式
import 'element-plus/dist/index.css'
// 字体 Plus Jakarta Sans（可变字重版）：npm 包里自带字体文件，引入后 CSS 里就能用这个字体名，
// 打包时字体文件也会一起打包，不需要联网去 Google Fonts 下载
import '@fontsource-variable/plus-jakarta-sans'
// 我们自己的全局样式（颜色变量、页面宽度、打印样式等），放在 Element Plus 样式之后，需要时可以覆盖它
import './assets/main.css'

// 根组件：整个应用最外层的组件，所有页面都显示在它里面
import App from './App.vue'
// 路由：决定浏览器地址对应显示哪个页面，配置在 src/router/index.js
import router from './router'

// 用根组件创建应用
const app = createApp(App)

// 先装 Pinia 再装路由：路由守卫（跳转前检查是否登录）要读 Pinia 里的登录状态，所以 Pinia 必须先准备好
app.use(createPinia())
app.use(router)
// 全局注册 Element Plus：之后任何组件的模板里都能直接写 <el-button>、<el-table> 等，不用再单独 import
app.use(ElementPlus)

// 把应用挂到 index.html 里 id="app" 的那个 <div> 上，页面内容这时才真正显示出来
app.mount('#app')
