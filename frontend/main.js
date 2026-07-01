import App from './App'
import {
	createSSRApp
} from 'vue'
import * as Pinia from 'pinia' // 1. 导入 Pinia

// --- 下面这部分是 Vue2 的兼容，保留不动 ---
// #ifndef VUE3
import Vue from 'vue'
import './uni.promisify.adaptor'
Vue.config.productionTip = false
App.mpType = 'app'
const app = new Vue({
	...App
})
app.$mount()
// #endif

// --- 下面是 Vue3 部分，我们将 Pinia 塞进去 ---
// #ifdef VUE3
export function createApp() {
	const app = createSSRApp(App)

	// 2. 创建并挂载 Pinia
	const pinia = Pinia.createPinia()
	app.use(pinia)

	return {
		app,
		Pinia // 3. 必须返回 Pinia，供 UniApp 内部使用
	}
}
// #endif