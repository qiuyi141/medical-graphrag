import {
	defineStore
} from 'pinia';
import {
	BASE_URL
} from '@/common/config.js';

export const useChatStore = defineStore('chat', {
	state: () => ({
		chatlist: [], // 聊天历史列表
		topicid: 0, // 当前会话ID
		streamingContent: '', // 正在生成的流文本内容
		isStreaming: false, // 是否正在接收流
		historylist: [] // 历史会话主题列表
	}),
	actions: {
		// 核心更改：将流式请求搬入 Action
		async sendMsgAction({
			query,
			file_url,
			web,
			deepthink,
			goal
		}) {
			this.isStreaming = true;
			this.streamingContent = '';

			// 1. 将用户消息推入全局列表
			this.chatlist.push({
				role: 'user',
				content: query,
				file_url: file_url
			});
			// 使用setTimeout 滚动
			this.forceScroll();
			try {
				const response = await fetch(BASE_URL + '/api/ai/', {
					method: 'POST',
					headers: {
						// 修改 A: 设置为 JSON 格式：使用了Pydantic的FastAPI的风格通信
						'content-type': 'application/json',
						'Authorization': 'Bearer ' + uni.getStorageSync('userToken')
					},
					// 修改 B: 将数据转为 JSON 字符串
					// 注意：wed 字段要对应后端的定义（后端写的是 wed 而不是 web）
					// body: new URLSearchParams是表单格式，一条一条的信息
					body: JSON.stringify({
						query: query,
						file_url: file_url || "",
						wed: parseInt(web), // 确保是 int
						deepthink: parseInt(deepthink), // 确保是 int
						topicid: this.topicid,
						user_goal: goal
					})
				});

				if (!response.ok) throw new Error('Network error');

				const reader = response.body.getReader();
				const decoder = new TextDecoder();

				// 流式处理逻辑
				while (true) {
					const {
						done,
						value
					} = await reader.read();
					if (done) break;

					const chunk = decoder.decode(value);
					const lines = chunk.split('\n');
					for (let line of lines) {
						if (line.startsWith('data:')) {
							let data = line.substring(5).trim();
							// 结束标志
							if (data === '[---DONE---]') break;
							// 提取会话 ID（通常只在流的第一段或特定位置出现）
							if (data.includes('<topic_id>')) {
								const match = data.match(/<topic_id>(.*?)<\/topicid>/);
								if (match) this.topicid = match[1];
								continue;
							}

							// 文本清洗：处理换行符和 Markdown 标题格式修正
							let text = data.replace(/\\n/g, '\n').replace(/^(#+)([^#\s])/mg, '$1 $2');
							// 实时更新 Store 中的流文本
							this.streamingContent += text;

							// 通知视图层将 scroll-view 滚到底部
							uni.$emit('on-ai-streaming');
						}
					}
				}

				// 2. 完成后转正
				this.chatlist.push({
					role: 'assistant',
					content: this.streamingContent
				});
				this.forceScroll();
				this.streamingContent = '';
				this.isStreaming = false;

			} catch (error) {
				console.error('Action错误:', error);
				this.isStreaming = false;
				uni.showToast({
					title: '服务异常',
					icon: 'none'
				});
			}
		},

		// 重置对话
		resetChatAction() {
			this.chatlist = [];
			this.topicid = 0;
			this.streamingContent = '';
			this.isStreaming = false;
		},
		forceScroll() {
			// 在 Pinia 中没有 this.$nextTick，可以使用原生 Promise 或 setTimeout
			// 使用 setTimeout 绕开同步任务，确保在 DOM 节点渲染出来后再执行滚动逻辑。
			setTimeout(() => {
				uni.$emit('on-ai-streaming');
			}, 100); // 给 100ms 缓冲让界面渲染图片或长文本
		}
	}
});