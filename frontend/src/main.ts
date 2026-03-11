import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus, { ElInfiniteScroll } from 'element-plus'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import 'element-plus/dist/index.css'
import './style.css'
import './styles/fission.css'
import zhCn from 'element-plus/es/locale/lang/zh-cn'

import App from './App.vue'
import router from './router'

const app = createApp(App)

// 注册 Element Plus 图标
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}
app.use(ElementPlus, {locale: zhCn,})
app.use(createPinia())
app.use(router)
app.use(ElementPlus)
app.use(ElInfiniteScroll)

app.mount('#app')
